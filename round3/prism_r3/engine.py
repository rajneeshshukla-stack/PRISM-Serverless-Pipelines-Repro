"""Closed-loop event-level simulation on the native engine (round3/native/des_engine.c).

`World` holds one trace-week: the repo's event draws and the quantities no policy can change. `simulate(world, policy,
ctx)` is prism_repro.des._simulate_closed_loop with the routing in C: before epoch k the policy sees the telemetry of
minutes up to k*E - L only (later minutes are NaN), then epoch k runs under its decision. Outputs equal the Python
reference bit for bit (tests/test_engine.py), and add what Round 3 needs: cost components, the number of cold stages and
the latency of every record, so one run can be scored at several deadlines when the policy does not read the deadline.

`MemoForecast` replaces the per-epoch recomputation of the forecast. Arrivals are exogenous, so the online forecast and
conformal offset are the same for every policy and equal the bundle's batch arrays (checked in the tests); each epoch
reveals its own row, and an outcome only once it is observable, so a policy still cannot read ahead."""
from __future__ import annotations

import ctypes as ct
import os
import platform
import time

import numpy as np

from . import REPO
from prism_repro.des import EventDraws, EventTelemetry
from prism_repro.features import min_feedback_delay
from prism_repro.latency import _init_untruncated_mean, init_mean, init_seconds, stage_demand, stage_means
from prism_repro.metrics import severity, weighted_quantile_hist, window_attainment

ABI = 5
_LIB = None


def lib_path() -> str:
    name = "des_engine.dll" if platform.system() == "Windows" else "libdes_engine.so"
    return os.environ.get("PRISM_R3_ENGINE") or os.path.join(REPO, "round3", "native", name)


def _lib():
    global _LIB
    if _LIB is None:
        L = ct.CDLL(lib_path())
        d, i, p = ct.c_double, ct.c_int64, ct.c_void_p
        L.r3_abi.restype = i
        if L.r3_abi() != ABI:
            raise RuntimeError("native engine has another interface version: rebuild it (round3/native/build.py)")
        L.r3_new.restype, L.r3_new.argtypes = p, [i, i, i, d, p, p, p, p, i, p, p, p, d, d, p, p, p, p, p, p]
        L.r3_set_z.restype, L.r3_set_z.argtypes = None, [p, i, p]
        L.r3_want_k.restype, L.r3_want_k.argtypes = None, [p, i]
        L.r3_advance.restype, L.r3_advance.argtypes = i, [p, i, i, p, p, p]
        L.r3_drain.restype, L.r3_drain.argtypes = i, [p, p, i, i]
        L.r3_results.restype, L.r3_results.argtypes = None, [p, p]
        L.r3_free.restype, L.r3_free.argtypes = None, [p]
        L.r3_pairwise_sum.restype, L.r3_pairwise_sum.argtypes = d, [p, i]
        _LIB = L
    return _LIB


def _ptr(a):
    return a.ctypes.data_as(ct.c_void_p)


class World:
    """One trace-week under one execution configuration; shared by every policy run on it."""

    def __init__(self, cfg, counts, seed: int, key: int, draws: EventDraws | None = None):
        if np.any(stage_demand(cfg) != 1.0):
            raise NotImplementedError("stage-specific demand is not modelled at event level")
        self.cfg = cfg
        self.dr = draws if draws is not None else EventDraws(cfg, np.asarray(counts), seed, key)
        for f in ("ex", "ov", "init"):
            a = getattr(self.dr, f)
            if a.dtype != np.float32 or not a.flags.c_contiguous:
                setattr(self.dr, f, np.ascontiguousarray(a, np.float32))
        self.dr.arrival = np.ascontiguousarray(self.dr.arrival, np.float64)
        self.mems = list(cfg.mem_options)
        S = cfg.n_stages
        self.d = np.ascontiguousarray(np.stack([stage_means(cfg, int(m)) for m in self.mems], 1), np.float64)  # (S, M)
        self.ini = np.array([init_mean(cfg, int(m)) for m in self.mems], np.float64)
        self.g = np.tile(np.array([m / 1024.0 for m in self.mems], np.float64), (S, 1))                              # (S, M) GB
        assert self.d.shape == self.g.shape == (S, len(self.mems))
        self._z = {}
        self.shared = {}                                     # values that PRISM runs on this trace-week share (policies.OverflowCache)

    def z(self, mi: int):
        """Truncated initialisation times (S, n) at memory index mi, or None when the engine can form them itself."""
        cfg = self.cfg
        if cfg.init_max_s is None:
            return None
        key = float(_init_untruncated_mean(cfg, self.mems[mi]))
        if key not in self._z:
            self._z[key] = np.ascontiguousarray(
                np.stack([init_seconds(cfg, self.dr.init[s], self.mems[mi]) for s in range(cfg.n_stages)]), np.float64)
        return self._z[key]

    def drop_init(self):
        """Free the raw start-up draws once the truncated times of every size exist (they are one array if the start-up does not
        depend on memory). About 100 MB per trace-week; the engine does not read the raw draws then."""
        if self.cfg.init_max_s is not None and len({float(_init_untruncated_mean(self.cfg, m)) for m in self.mems}) == 1:
            self.z(0)
            self.dr.init = np.zeros((1, 1), np.float32)

    def bounds(self, mem: int, deadlines) -> dict:
        """What no capacity can beat at one fixed memory size.
        viol[D]: the violating-window rate if every record were fully warm. Overflow goes to on-demand environments, never to
        a queue, so a record's latency is its warm latency plus its cold starts, and the real rate is at least this.
        cost: requests plus every execution at the cheapest possible rate per GB-s, provisioned duration plus the capacity it
        occupies (or on demand, if cheaper). Idle capacity, cold starts and the extended charges only add to it."""
        cfg, dr, pr, i = self.cfg, self.dr, self.cfg.prices, self.mems.index(mem)
        warm, gbs = np.zeros(dr.n), 0.0
        for s in range(cfg.n_stages):
            x = dr.ex[s] * self.d[s, i]
            gbs += float(x.sum()) * self.g[s, i]
            warm += x
            warm += dr.ov[s]
        return dict(viol={float(D): score(cfg, dr, warm, float(D))[0]["violating_window_rate"] for D in deadlines},
                    cost=dr.n * cfg.n_stages * pr.req + gbs * min(pr.od, pr.pc + pr.pcd))


class MemoForecast:
    """A policy's view of the bundle's forecast arrays: row k appears at decision k, outcomes once observable."""

    def __init__(self, batch: dict, cfg, delay: int = 2):
        self.src = batch
        self.delay = max(delay, min_feedback_delay(cfg))
        self.arrays = {k: np.full_like(np.asarray(batch[k], float), np.nan) for k in ("q_raw", "q_cal", "s", "y")}

    def step(self, k: int) -> None:
        for f in ("q_raw", "q_cal", "s"):
            self.arrays[f][k] = self.src[f][k]
        j = k - self.delay
        if j >= 0:
            self.arrays["y"][j] = self.src["y"][j]


class Context:
    """What a policy's prepare(ctx) may read (closed_loop.ClosedLoopContext, with the memoised forecasts)."""

    def __init__(self, cfg, week_start: int, K_hist, forecasts: dict, r_mean_peak: float, n_epochs: int):
        self.cfg, self.week_start, self.K_hist_default = cfg, week_start, K_hist
        self.memo = {n: MemoForecast(f, cfg) for n, f in forecasts.items()}
        self.forecasts = {n: m.arrays for n, m in self.memo.items()}
        self.r_mean_peak, self.n_epochs, self.bill_init = r_mean_peak, n_epochs, True


class Direct:
    """Default actuation: the decision holds for every minute of its epoch (the published simulator)."""
    extra_gbs = 0.0

    def start(self, cfg):
        self.prev = None
        self.gen = 0

    def minutes(self, k, P, mi, n_minutes):
        if self.prev is not None and mi != self.prev:
            self.gen += 1
        self.prev = mi
        return np.tile(P, (n_minutes, 1)), np.full(n_minutes, mi, np.int64), np.full(n_minutes, self.gen, np.int64)


def score(cfg, dr, lat, deadline: float) -> dict:
    """The reference's window-level and record-level outcomes of given latencies, at any deadline."""
    ok = lat <= deadline
    ontime = np.bincount(dr.minute, weights=ok.astype(float), minlength=dr.n_min)
    att, late, tot = window_attainment(dr.counts.astype(float), ontime, cfg.window_min)
    sev = severity(att, late, tot, 1 - cfg.sla_eps)
    return dict(record_attainment=float(ok.mean()),
                slo_met=bool(sev["violating_window_rate"] <= cfg.slo_violating_window_target + 1e-12), **sev), att, ok


def simulate(world: World, policy, ctx: Context, deadlines=None, actuation=None, want_records: bool = False,
             want_k: bool = True) -> dict:
    """want_k=False skips the per-minute peak concurrency, for policies that do not read it; nothing else changes."""
    cfg, dr, L = world.cfg, world.dr, _lib()
    S, E, lag, n, n_min = cfg.n_stages, cfg.epoch_min, cfg.lag_min, dr.n, dr.n_min
    n_ep = -(-n_min // E)
    tel = {f: np.zeros((n_min, S)) for f in ("arrivals", "n_od", "cold", "K")}
    done, ncold = np.empty(n), np.zeros(n, np.uint8)
    pr = cfg.prices
    h = L.r3_new(S, n, n_min, cfg.keepalive_min * 60.0, _ptr(dr.arrival), _ptr(dr.ex), _ptr(dr.ov), _ptr(dr.init),
                 len(world.mems), _ptr(world.d), _ptr(world.ini), _ptr(world.g), pr.od, pr.pcd, _ptr(tel["arrivals"]),
                 _ptr(tel["n_od"]), _ptr(tel["cold"]), _ptr(tel["K"]), _ptr(done), _ptr(ncold))
    if not h:
        raise MemoryError("native engine allocation failed")
    L.r3_want_k(h, int(want_k))
    t0, dec_s = time.perf_counter(), 0.0
    try:
        nan = lambda *shape: np.full(shape, np.nan)  # noqa: E731
        view = EventTelemetry(N=nan(n_min), K=nan(n_min, S), P=nan(n_min, S), n_od=nan(n_min, S), cold=nan(n_min, S),
                              filled=0, arrivals=nan(n_min, S), completed=None, inflight_end=None, mem=nan(n_min))
        act = actuation or Direct()
        act.start(cfg)
        policy.prepare(ctx)
        P_min, mem_min, mi_min = np.zeros((n_min, S)), np.zeros(n_min, np.int64), np.zeros(n_min, np.int64)
        P_ep, m_ep = np.zeros((n_ep, S)), np.zeros(n_ep, np.int64)
        shown, have_z = 0, set()
        index = {m: i for i, m in enumerate(world.mems)}
        for k in range(n_ep):
            hi = min(min(k * E - lag, k * E - 1) + 1, n_min)      # minutes [0, hi) are observed at decision k
            if hi > shown:
                for f in ("arrivals", "n_od", "cold", "K"):
                    getattr(view, f)[shown:hi] = tel[f][shown:hi]
                view.N[shown:hi] = tel["arrivals"][shown:hi, 0]
                view.P[shown:hi], view.mem[shown:hi] = P_min[shown:hi], mem_min[shown:hi]
                view.filled = shown = hi
            t1 = time.perf_counter()
            for m in ctx.memo.values():
                m.step(k)
            P, m = policy.decide(k, view)
            dec_s += time.perf_counter() - t1
            P = np.asarray(P, float)
            if P.shape != (S,) or np.any(P < 0) or not np.all(np.isfinite(P)):
                raise ValueError(f"controller returned invalid P {P} at epoch {k}")
            a, b = k * E, min((k + 1) * E, n_min)
            Pm, mi, gen = act.minutes(k, P, index[int(m)], b - a)
            for j in set(mi.tolist()) - have_z:
                z = world.z(j)
                if z is not None:
                    L.r3_set_z(h, j, _ptr(z))
                have_z.add(j)
            Pm = np.ascontiguousarray(Pm, np.float64)
            P_min[a:b], mem_min[a:b], mi_min[a:b] = Pm, [world.mems[j] for j in mi], mi
            P_ep[k], m_ep[k] = P, int(m)
            if L.r3_advance(h, a, b, _ptr(Pm), _ptr(mi), _ptr(gen)) != 0:
                raise MemoryError("native engine")
        last = np.ascontiguousarray(P_min[-1])
        if L.r3_drain(h, _ptr(last), int(mi[-1]), int(gen[-1])) != 0:
            raise MemoryError("native engine")
        st = np.zeros((S, 9))
        L.r3_results(h, _ptr(st))
    finally:
        L.r3_free(h)
    if not np.all(st[:, 8] == n):
        raise RuntimeError("requests lost in the engine")
    # cost, summed in the reference's order (its per-minute capacity array is column-ordered, which sets NumPy's order)
    g_min = np.asfortranarray(world.g[:, mi_min].T)                # column-ordered, like the capacity array
    c_cap = (np.asfortranarray(P_min) * g_min * 60.0 * pr.pc).sum()
    c_req = n * S * pr.req
    cost = c_cap + c_req
    for s in range(S):
        cost += st[s, 0]
        cost += st[s, 1]
    lat = done - dr.arrival
    main, att, ok = score(cfg, dr, lat, cfg.deadline)
    od_share = [1 - st[s, 5] / n for s in range(S)]
    out = dict(cost=float(cost), record_attainment=main["record_attainment"],
               p99_latency=weighted_quantile_hist(lat[None, :], np.ones((1, 1)), 0.99),
               overflow_share=float(np.mean([1 - np.float64(st[s, 5] / n) for s in range(S)])),
               cold_start_ratio=float(np.mean([st[s, 7] / n for s in range(S)])),
               **{k: v for k, v in main.items() if k != "record_attainment"})
    comp = dict(cost_capacity=float(c_cap), cost_requests=float(c_req),
                cost_exec_pc=float(st[:, 2].sum() * pr.pcd), cost_exec_od=float(st[:, 3].sum() * pr.od),
                cost_init=float(st[:, 4].sum() * pr.od), gbs_exec_pc=float(st[:, 2].sum()),
                gbs_exec_od=float(st[:, 3].sum()), gbs_init=float(st[:, 4].sum()),
                gbs_provisioned=float((P_min * g_min * 60.0).sum()), extra_capacity_gbs=float(act.extra_gbs),
                n_pc=st[:, 5].astype(int).tolist(), n_od=st[:, 6].astype(int).tolist(),
                n_cold=st[:, 7].astype(int).tolist(), n_records=int(n), latency_sum_s=float(lat.sum()))
    res = dict(summary=out, components=comp, window_attainment=att, P_epoch=P_ep, mem_epoch=m_ep, P_min=P_min,
               mem_min=mem_min, telemetry=tel, overflow_share_stage=np.array(od_share), view=view,
               seconds=dict(total=time.perf_counter() - t0, decide=dec_s))
    if deadlines:
        sc = {float(D): (main, att) if float(D) == cfg.deadline else score(cfg, dr, lat, float(D))[:2] for D in deadlines}
        res["by_deadline"] = {D: v[0] for D, v in sc.items()}
        res["window_attainment_by_deadline"] = {D: v[1] for D, v in sc.items()}
    if want_records:
        res["latency"], res["ncold"] = lat, ncold
    return res
