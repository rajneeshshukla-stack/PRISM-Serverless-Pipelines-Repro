"""Round-3 policies: PRISM with per-epoch diagnostic records, the flagged variant PRISM+screen, and the comparators at a
configured memory size.

PrismR3(screen=False) takes exactly the decisions of policies.PRISM (tests/test_policies.py): it evaluates the published
candidate set once, applies the published rule, and then only records. With screen=True it is the separate variant
"PRISM+screen" (R2-Maj-07, R2-Maj-12), never the published controller:
  1. Warm-feasibility screen. A memory size stays in the search only if its warm miss probability v_w(m) is below both
     the record-level allowance eps_s (1%) and the risk budget eps: above either, no capacity can help.
  2. Two-branch fallback. If no size passes, the epoch is latency-limited: take the size with the lowest v_w and, at that
     size, the level of lowest expected cost; capacity is not raised. If sizes pass but no level is feasible, the epoch is
     concurrency-limited: the published fallback (lowest risk quantile, ties by cost) applies among the sizes that pass.

Comparators at memory m are the published classes run with cfg.default_mem = m (see runs.comparator_context)."""
from __future__ import annotations

import numpy as np

from prism_repro import optimizer as _optimizer
from prism_repro.forecast import scenarios as make_scenarios
from prism_repro.policies import PRISM
from prism_repro.latency import gb
from prism_repro.risk import overflow_prob

FEASIBLE, LATENCY, CONCURRENCY = 0, 1, 2          # cause codes


class OverflowCache:
    """Eq. (4) on the optimiser's candidate grid, computed once per epoch and memory size of a trace-week.

    The grid follows from the epoch's demand scenarios and the stage times at that size. Neither depends on the risk budget, the
    deadline, kappa or anything a policy did, so every PRISM run on the same trace-week evaluates the same numbers. They are taken
    from the published function and handed back unchanged (tests/test_policies.py); beyond `limit` entries nothing more is kept."""

    def __init__(self, limit: int = 5000):
        self.store, self.limit = {}, limit

    def evaluate(self, opt, scen, mems, kappa, key):
        real, store = _optimizer.overflow_prob, self.store

        def cached(P, c, model, use_ceff):
            out = []
            for i, m in enumerate(mems):
                f = store.get((key, m))
                if f is None:
                    f = real(P[i:i + 1], c[i:i + 1], model, use_ceff)
                    if len(store) < self.limit:
                        store[(key, m)] = f
                out.append(f)
            return out[0] if len(out) == 1 else np.concatenate(out)
        _optimizer.overflow_prob = cached
        try:
            return opt.evaluate(scen, mems, kappa)
        finally:
            _optimizer.overflow_prob = real


class PrismR3(PRISM):
    def __init__(self, pcfg, fc_name="gbm", screen: bool = False, record: bool = True, tag: str = ""):
        super().__init__(pcfg, fc_name, oracle=False, tag=tag)
        self.screen, self.record, self.cache = screen, record, None       # cache: OverflowCache of the trace-week, or None

    @property
    def variant(self):
        return ("PRISM+screen" if self.screen else "PRISM") + self.tag

    def prepare(self, ctx):
        super().prepare(ctx)
        K, S = ctx.n_epochs, self.cfg.n_stages
        self.vw = {m: self.opt.mt[m][0] for m in self.cfg.mem_options}
        self.log = {k: np.zeros(K, np.float64) for k in (
            "v_q", "v_mean", "v_q_applied", "v_mean_applied", "cost_opt", "cost_applied", "cost_free", "vw_mem")}
        self.log.update(cause=np.zeros(K, np.int8), free=np.zeros(K, bool), n_feasible=np.zeros(K, np.int16),
                        P_opt=np.zeros((K, S), np.int32), f_mean_applied=np.zeros((K, S)))

    # ---- the decision -------------------------------------------------------------------------------------------
    def _passes(self, mems):
        lim = min(self.cfg.sla_eps, self.pcfg.eps)
        return [m for m in mems if self.vw[m] < lim]

    def _evaluate(self, k, scen, mems):
        if self.cache is None:
            return self.opt.evaluate(scen, mems, self.kappa)
        p = self.pcfg                                              # everything that shapes the candidate grid
        return self.cache.evaluate(self.opt, scen, mems, self.kappa, (k, p.use_conformal, p.n_scenarios, p.n_levels, p.level_lo, p.level_hi,
                                                                      p.cap, p.risk_model, p.use_ceff, p.family_follows_stage_demand, make_scenarios))

    def _choose(self, k, scen, mems):
        """Published rule (ChanceConstrainedOptimizer.decide), or the screened rule. Returns (ev, i, j, cause)."""
        if self.screen:
            ok = self._passes(mems)
            if not ok:                                    # latency-limited: no size can meet the budget when warm
                m = min(mems, key=lambda q: (self.vw[q], q))
                ev = self._evaluate(k, scen, (m,))
                return ev, 0, int(np.argmin(ev["cost"][0])), LATENCY
            mems = tuple(ok)
        ev = self._evaluate(k, scen, mems)
        feas, cost = ev["feas"] >= 1 - self.pcfg.delta - 1e-12, ev["cost"]
        if feas.any():
            i, j = np.unravel_index(np.argmin(np.where(feas, cost, np.inf)), cost.shape)
            return ev, i, j, FEASIBLE
        vq = ev["v_q"]
        i, j = np.unravel_index(np.argmin(np.where(vq <= vq.min() + 1e-12, cost, np.inf)), cost.shape)
        cause = LATENCY if min(self.vw[m] for m in ev["mems"]) > self.pcfg.eps else CONCURRENCY
        return ev, i, j, cause

    def decide(self, k, tel):
        pc = self.pcfg
        self._update_kappa(k, tel)
        scen = make_scenarios(self.q[k], pc.n_scenarios)
        mems = self.cfg.mem_options if pc.optimise_memory and k % pc.memory_every == 0 else (self.mem,)
        ev, i, j, cause = self._choose(k, scen, mems)
        mem, P_opt = int(ev["mems"][i]), ev["P"][i, j].astype(int)
        P = P_opt.astype(float)
        if pc.use_hysteresis and mem == self.mem:
            P = np.maximum(P, np.floor(pc.hysteresis * self.prev))
        if pc.cap is not None:
            P = np.minimum(P, pc.cap)
        self.prev, self.mem = P, mem
        self.rec["feasible"][k] = cause == FEASIBLE
        self.rec["excess"][k] = max(float(ev["v_q"][i, j] - pc.eps), 0.0) if cause != FEASIBLE else 0.0
        self.rec["kappa"][k], self.rec["level"][k] = self.kappa, float(ev["ys"][j])
        row = ev["cost"][i]
        self.log["cause"][k], self.log["P_opt"][k] = cause, P_opt
        self.log["free"][k] = bool(j == int(np.argmin(row)))   # the level is the unconstrained cost minimum at this size
        if self.record:
            self._record(k, scen, ev, i, j, mem, P_opt, P)
        return P, mem

    # ---- records only: nothing below feeds back into a decision ---------------------------------------------------
    def _risk_and_cost(self, scen, mem, P):
        """Eqs. (4)-(9) for one capacity vector: risk per scenario, expected cost, mean overflow per stage."""
        cfg, pr, o = self.cfg, self.cfg.prices, self.opt
        d, (vw, rho), g, tau = o.d[mem], o.mt[mem], gb(mem), cfg.epoch_min * 60.0
        f = overflow_prob(P[None, :], scen[:, None] * d[None, :] / 60.0, self.pcfg.risk_model, o.use_ceff)
        p_c = 1.0 - np.prod(1.0 - self.kappa * f, axis=-1)
        n = (o.r * scen * cfg.epoch_min)[:, None]
        c = (P * g * tau * pr.pc + n * (1 - f) * d * g * pr.pcd + n * f * d * g * pr.od
             + self.kappa * n * f * o.init[mem] * g * pr.od).sum(-1) + cfg.n_stages * n[:, 0] * pr.req
        return (1.0 - p_c) * vw + p_c * rho, float(c.mean()), f.mean(0)

    def _record(self, k, scen, ev, i, j, mem, P_opt, P):
        L = self.log
        iq = min(len(scen) - 1, max(0, int(np.ceil((1 - self.pcfg.delta) * len(scen))) - 1))
        v, c_opt, _ = self._risk_and_cost(scen, mem, P_opt.astype(float))
        va, c_app, fa = self._risk_and_cost(scen, mem, P)
        L["v_q"][k], L["v_mean"][k], L["v_q_applied"][k], L["v_mean_applied"][k] = v[iq], v.mean(), va[iq], va.mean()
        L["cost_opt"][k], L["cost_applied"][k], L["f_mean_applied"][k] = c_opt, c_app, fa
        L["vw_mem"][k], L["cost_free"][k] = self.vw[mem], float(ev["cost"][i].min())
        L["n_feasible"][k] = int(np.sum(ev["feas"][i] >= 1 - self.pcfg.delta - 1e-12))
