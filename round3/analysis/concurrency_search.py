#!/usr/bin/env python3
"""What the one-parameter capacity family of Eq. (15) gives up against the best per-stage integer vector (R2-Maj-10, S-04).

Offline: decision epochs sampled from stored PRISM runs are solved again, with their demand scenarios, kappa and risk budget.
No simulation and no change to PRISM. For one memory size the problem
    min E[cost(P)]  s.t.  v(P, lambda) <= eps in at least 1 - delta of the scenarios
is solved exactly over all integer vectors P = (P1..P4):
  - expected cost is a sum over stages, one table per stage;
  - v rises with demand, so the constraint is v <= eps at the (1 - delta) scenario, i.e.
    sum_s -log(1 - kappa f_s(P_s)) <= -log(1 - p*),  p* = (eps - v_w) / (rho - v_w): also a sum over stages;
  - stages are combined pairwise, keeping only undominated (cost, risk) pairs, and the two halves are joined by a sweep.
The optimum is global within the model (test: brute force on small instances). Two references separate the sources of the gap:
the published 21 levels, and the same proportional family with every level of demand allowed.
Heterogeneous stages: one stage gets 3x the start-up time, or 3x the cold-hit probability; the miss probability given a cold
start is then specific to the stage, v = v_w + sum_s q_s (rho_s - v_w), which keeps the problem separable.
  python concurrency_search.py <run dir> <out dir> [--n=240]"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import driver, runs  # noqa: E402
from prism_repro.config import PrismConfig  # noqa: E402
from prism_repro.forecast import scenarios  # noqa: E402
from prism_repro.latency import gb, init_seconds, lognormal_mult, exec_mult, stage_means  # noqa: E402
from prism_repro.optimizer import ChanceConstrainedOptimizer  # noqa: E402
from prism_repro.risk import erlang_b  # noqa: E402

SEED = 20261212


def tables(opt, scen, m, kappa, init_mult=(1, 1, 1, 1), kappa_mult=(1, 1, 1, 1), pmax=None):
    """Per stage: expected cost of P = 0..Pmax, and overflow at the (1 - delta) scenario."""
    cfg, pr = opt.cfg, opt.cfg.prices
    d, g, tau = opt.d[m], gb(m), cfg.epoch_min * 60.0
    iq = int(np.ceil((1 - opt.pcfg.delta) * len(scen))) - 1
    cost, fq = [], []
    for s in range(cfg.n_stages):
        c = scen * d[s] / 60.0
        top = pmax or int(np.ceil(c.max() + 8 * np.sqrt(c.max()) + 12))
        P = np.arange(top + 1, dtype=float)
        f = erlang_b(P[:, None], c[None, :])
        n = opt.r * scen * cfg.epoch_min
        k = min(kappa * kappa_mult[s], 1.0)
        e = P[:, None] * g * tau * pr.pc + n * ((1 - f) * pr.pcd + f * pr.od) * d[s] * g + k * n * f * opt.init[m] * init_mult[s] * g * pr.od
        cost.append(e.mean(1))
        fq.append(f[:, iq])
    return cost, fq, float((cfg.n_stages * opt.r * scen * cfg.epoch_min * pr.req).mean())


def pareto(c, r, tag):
    """Undominated points, risk ascending and cost strictly falling."""
    o = np.lexsort((c, r))
    c, r, tag = c[o], r[o], tag[o]
    keep = c < np.concatenate([[np.inf], np.minimum.accumulate(c)[:-1]])
    return c[keep], r[keep], tag[keep]


def best_vector(cost, risk, cap):
    """Global minimum of sum cost_s(P_s) s.t. sum risk_s(P_s) <= cap over integer vectors. Returns (cost, P) or None."""
    st = [pareto(c, r, np.arange(len(c))) for c, r in zip(cost, risk)]

    def join(a, b):
        c, r = (a[0][:, None] + b[0][None, :]).ravel(), (a[1][:, None] + b[1][None, :]).ravel()
        return pareto(c, r, np.arange(len(c)))
    A, B = join(st[0], st[1]), join(st[2], st[3])
    i = np.searchsorted(B[1], cap - A[1], side="right") - 1           # B's cheapest partner within the remaining risk
    ok = i >= 0
    if not ok.any():
        return None
    tot = np.where(ok, A[0] + B[0][np.maximum(i, 0)], np.inf)
    k = int(np.argmin(tot))
    (a0, a1), (b0, b1) = divmod(A[2][k], len(st[1][0])), divmod(B[2][i[k]], len(st[3][0]))
    return float(tot[k]), np.array([st[0][2][a0], st[1][2][a1], st[2][2][b0], st[3][2][b1]])


def solve(opt, scen, m, kappa, eps, init_mult=(1, 1, 1, 1), kappa_mult=(1, 1, 1, 1), rho_s=None):
    vw, rho = opt.mt[m]
    cost, fq, req = tables(opt, scen, m, kappa, init_mult, kappa_mult)
    ks = np.minimum(kappa * np.array(kappa_mult, float), 1.0)
    if rho_s is None:
        if eps <= vw:
            return None
        risk, cap = [-np.log1p(-k * f) for k, f in zip(ks, fq)], -np.log1p(-min((eps - vw) / (rho - vw), 1 - 1e-12))
    else:
        risk, cap = [k * f * (r - vw) for k, f, r in zip(ks, fq, rho_s)], eps - vw
    t = time.perf_counter()
    b = best_vector(cost, risk, cap * (1 + 1e-12))
    t_exact = time.perf_counter() - t
    d = opt.d[m]

    def family(levels):
        out = None
        for y in levels:
            P = np.ceil(y * d / 60.0 - 1e-9).astype(int)
            if any(p >= len(c) for p, c in zip(P, cost)):
                P = np.minimum(P, [len(c) - 1 for c in cost])
            if sum(r[p] for r, p in zip(risk, P)) <= cap * (1 + 1e-12):
                c = sum(x[p] for x, p in zip(cost, P))
                if out is None or c < out[0]:
                    out = (float(c), P)
        return out
    lv = opt.candidates(scen)
    t = time.perf_counter()
    opt.evaluate(scen, (m,), kappa)
    t_pub = time.perf_counter() - t
    fine = np.unique(np.concatenate([[0.0]] + [np.arange(0, len(c)) * 60.0 / d[s] for s, c in enumerate(cost)]))
    return dict(exact=b, published=family(lv), all_levels=family(fine), requests=req, t_exact=t_exact, t_published=t_pub)


def stage_rho(cfg, m, init_mult, n=400_000):
    """Miss probability given a cold start in stage s only, when stage s starts init_mult[s] times as slowly."""
    rng = np.random.default_rng(SEED)
    ex = exec_mult(rng.standard_normal((n, 4)), cfg, np.random.default_rng(SEED + 1)) @ stage_means(cfg, m)
    ov = (cfg.overhead_mean * lognormal_mult(rng.standard_normal((n, 4)), cfg.overhead_shape)).sum(1)
    z = init_seconds(cfg, lognormal_mult(rng.standard_normal(n), cfg.init_shape), m)
    return [float(np.mean(ex + ov + z * k > cfg.deadline)) for k in init_mult]


def sample(run, n):
    """Epochs spread evenly over configuration run, deadline, demand phase and load tercile (fixed seed)."""
    from diagnostics import phases, terciles
    plan = json.load(open(os.path.join(run, "plan.json")))
    rng, pool = np.random.default_rng(SEED), []
    for sd in sorted(x for x in os.listdir(run) if x.isdigit()):
        sel = json.load(open(os.path.join(run, sd, "selection.json")))["selections"]
        tr = np.load(os.path.join(run, "forecasts", f"trace_{sd}.npz"))
        for sc in plan["scenarios"]:
            Z = np.load(os.path.join(run, sd, f"test_{sc}.npz"))
            N = tr[f"counts|{sc}"][21 * 1440:28 * 1440].astype(float)
            for s in (x for x in sel if x["family"] == "PRISM"):
                rid = runs.run_id(dict(family="PRISM", param=s["param"], deadline=float(s["deadline"])))
                P, mem, kap = Z[f"{rid}|P"], Z[f"{rid}|mem"], Z[f"{rid}|kappa"]
                ph, ld = phases(N, P.astype(float)), terciles(N.reshape(-1, 5).sum(1))
                pool.append(pd.DataFrame(dict(seed=int(sd), scenario=sc, deadline=float(s["deadline"]), eps=s["param"], epoch=np.arange(len(P)), phase=ph, load=ld,
                                              mem=mem, kappa=kap.astype(float), r=float(tr["r_mean_peak"]))))
    D = pd.concat(pool, ignore_index=True)
    D = D[D.epoch > 24]
    g = D.groupby(["deadline", "phase", "load"])
    k = int(np.ceil(n / g.ngroups))
    S = g.sample(n=k, random_state=np.random.RandomState(SEED % 2**32), replace=False) if g.size().min() >= k else D.groupby(["deadline", "phase", "load"], group_keys=False).apply(
        lambda x: x.sample(min(k, len(x)), random_state=SEED % 2**32), include_groups=True)
    return plan, S.reset_index(drop=True)


def main(run, out, n):
    plan, S = sample(run, n)
    base, rows, fc = driver.plan_cfg(plan), [], {}
    CASES = {"as modelled": {}, "one stage starts 3x slower (transform)": dict(init_mult=(1, 3, 1, 1)), "one stage starts 3x slower (load)": dict(init_mult=(1, 1, 1, 3)),
             "one stage 3x the cold-hit probability (transform)": dict(kappa_mult=(1, 3, 1, 1)), "one stage 3x the cold-hit probability (load)": dict(kappa_mult=(1, 1, 1, 3))}
    rho_cache = {}
    for _, e in S.iterrows():
        if e.seed not in fc:
            fc[e.seed] = np.load(os.path.join(run, "forecasts", f"trace_{e.seed}.npz"))
        cfg = base.with_(deadline=e.deadline)
        scen = scenarios(fc[e.seed][f"fc|{e.scenario}|test|q_cal"][e.epoch], 100)
        for eps in sorted({float(e.eps), 0.005, 0.01, 0.03}):
            opt = ChanceConstrainedOptimizer(cfg, PrismConfig().with_(eps=eps), e.r)
            for case, kw in CASES.items():
                if case != "as modelled" and eps != 0.01:
                    continue
                kk = dict(kw)
                if kw:
                    key = (e.deadline, int(e.mem), kw.get("init_mult", (1, 1, 1, 1)))
                    if key not in rho_cache:
                        rho_cache[key] = stage_rho(cfg, int(e.mem), key[2])
                    kk["rho_s"] = rho_cache[key]
                s = solve(opt, scen, int(e.mem), e.kappa, eps, **kk)
                q = dict(case=case, seed=e.seed, scenario=e.scenario, deadline_s=e.deadline, epoch=e.epoch, phase=e.phase, load=e.load, memory_mb=e.mem, eps=eps,
                         at_selected_eps=eps == float(e.eps), exact_feasible=bool(s and s["exact"]), published_feasible=bool(s and s["published"]), all_levels_feasible=bool(s and s["all_levels"]))
                if s and s["exact"] and s["published"]:
                    c = s["exact"][0] + s["requests"]
                    q.update(cost_exact=c, gap_published_pct=100 * ((s["published"][0] + s["requests"]) / c - 1), gap_all_levels_pct=100 * ((s["all_levels"][0] + s["requests"]) / c - 1),
                             P_exact=" ".join(map(str, s["exact"][1])), P_published=" ".join(map(str, s["published"][1])), ms_exact=1e3 * s["t_exact"], ms_published=1e3 * s["t_published"])
                rows.append(q)
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(out, "R3-T09a_concurrency_search_epochs.csv"), index=False, lineterminator="\n", float_format="%.6g")
    q = lambda p: (lambda x: float(np.nanquantile(x, p)))  # noqa: E731
    G = R.groupby(["case", "deadline_s", "eps"]).agg(epochs=("epoch", "size"), only_exact_feasible=("exact_feasible", lambda x: int((x & ~R.loc[x.index, "published_feasible"]).sum())),
                                                    neither_feasible=("exact_feasible", lambda x: int((~x).sum())), gap_median_pct=("gap_published_pct", "median"), gap_p95_pct=("gap_published_pct", q(0.95)),
                                                    gap_max_pct=("gap_published_pct", "max"), gap_all_levels_median_pct=("gap_all_levels_pct", "median"), gap_all_levels_p95_pct=("gap_all_levels_pct", q(0.95)),
                                                    ms_exact=("ms_exact", "median"), ms_published=("ms_published", "median")).reset_index()
    G.to_csv(os.path.join(out, "R3-T09b_concurrency_search_summary.csv"), index=False, lineterminator="\n", float_format="%.4g")
    print(G.to_string(index=False))


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1], sys.argv[2], int(dict(a[2:].split("=") for a in sys.argv[3:]).get("n", 240)))
