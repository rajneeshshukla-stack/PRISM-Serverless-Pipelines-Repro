#!/usr/bin/env python3
"""Two questions about the predictive distribution, answered on development traces.

crossing (R2-Min-08): the four quantile models are fitted separately and can cross. How often do the raw predictions cross, by how much,
         and what does the cumulative maximum change? Compared with sorting the four values (monotone rearrangement).
tail     (R2-Min-07): above q0.99 the distribution is extrapolated (knot at 0.999: q0.99 + (q0.99 - q0.9)). Stored decision epochs are
         solved again with the tail cut at q0.99 and with a three times longer tail; then the same weeks are run in closed loop.
         Two self-checks per row: the share of epochs whose re-solve with the published tail equals the stored decision (capacity per stage
         and memory), and whether the closed-loop rerun with the published tail reproduces the stored test result (cost and violating windows).
  python forecast_checks.py crossing <out dir> [--workers=2]
  python forecast_checks.py tail <run dir> <out dir> [--workers=3] [--tag=B]"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import driver, engine, policies, runs  # noqa: E402
from prism_repro import forecast as F  # noqa: E402
from prism_repro.config import PrismConfig  # noqa: E402
from prism_repro.experiment import WEEK_START, TraceBundle  # noqa: E402
from prism_repro.optimizer import ChanceConstrainedOptimizer  # noqa: E402

PAIRS = ["q0.1 > q0.5", "q0.5 > q0.9", "q0.9 > q0.99"]
TAILS = {"published": 1.0, "cut at q0.99": 0.0, "three times longer": 3.0}


def crossing(seed):
    b = TraceBundle(seed, runs.make_cfg(), conformal=runs.WARM_SPLIT)
    m, out, rows = b.models["gbm"], [], []
    for sc in b.scenarios:
        fb = b._builder(b.traces[sc]["counts"], {})
        for wk in (("val", "test") if sc == "stationary" else ("test",)):
            ts = b.forecasts[(sc, wk, "gbm")]["ts"]
            X, lev = fb.matrix(ts)
            raw = np.maximum(np.column_stack([m.models[t].predict(X) for t in F.TAUS]) * lev[:, None], 0.0)
            fixed, s = F.cummax_rows(raw), b.forecasts[(sc, wk, "gbm")]["s"]
            assert np.array_equal(fixed, b.forecasts[(sc, wk, "gbm")]["q_raw"])
            d = raw[:, :-1] - raw[:, 1:]
            cr = d > 0
            off = F.apply_offset(fixed, s)
            again = np.diff(off, axis=1) < 0
            lv = np.array([0.895])
            base = np.array([F.quantile_function(q, lv)[0] for q in F.cummax_rows(off)])
            srt = np.array([F.quantile_function(q, lv)[0] for q in F.calibrate(np.sort(raw, 1), s)])
            mean_b, mean_s = (np.array([F.scenarios(q, 100).mean() for q in x]) for x in (F.cummax_rows(off), F.calibrate(np.sort(raw, 1), s)))
            rows.append(dict(trace=seed, scenario=sc, week=wk, epochs=len(raw), epochs_crossing=int(cr.any(1).sum()), **{p: int(cr[:, i].sum()) for i, p in enumerate(PAIRS)},
                             median_size_pct=float(100 * np.median((d / np.maximum(raw[:, 1:], 1))[cr])) if cr.any() else 0.0,
                             max_size_pct=float(100 * np.max((d / np.maximum(raw[:, 1:], 1))[cr])) if cr.any() else 0.0,
                             epochs_reordered_after_calibration=int(again.any(1).sum()),
                             max_change_of_constraint_level_vs_sorting_pct=float(100 * np.max(np.abs(srt / base - 1))), mean_change_of_expected_demand_vs_sorting_pct=float(100 * np.mean(mean_s / mean_b - 1))))
    return rows


def with_tail(k):
    """Scenario builder whose 0.999 knot lies k times (q0.99 - q0.9) above q0.99."""
    lv = F.stratified_levels(100)

    def f(q4, n=100):
        q = np.maximum.accumulate(np.asarray(q4, float))
        kn = np.append(q, q[3] + k * (q[3] - q[2]))
        out = np.interp(lv, F.PROB_KNOTS, kn)
        lo = lv < 0.1
        out[lo] = kn[0] - (kn[1] - kn[0]) / 0.4 * (0.1 - lv[lo])
        return np.maximum.accumulate(np.maximum(out, 0.0))
    return f


def tail(job):
    run, sd, sc, D, eps = job
    plan = json.load(open(os.path.join(run, "plan.json")))
    cfg = driver.plan_cfg(plan).with_(deadline=D)
    t = runs.TraceData.load(os.path.join(run, "forecasts", f"trace_{sd}.npz"))
    Z = np.load(os.path.join(run, str(sd), f"test_{sc}.npz"))
    rid = runs.run_id(dict(family="PRISM", param=eps, deadline=D))
    mem, kap, q = Z[f"{rid}|mem"], Z[f"{rid}|kappa"].astype(float), t.forecasts[(sc, "test")]["q_cal"]
    opt = ChanceConstrainedOptimizer(cfg, PrismConfig().with_(eps=eps), t.r_mean_peak)
    scen = {n: with_tail(k) for n, k in TAILS.items()}
    assert np.array_equal(scen["published"](q[5]), F.scenarios(q[5], 100))
    dec = {n: [] for n in TAILS}
    for k in range(1, len(mem)):
        ms = cfg.mem_options if k % 12 == 0 else (int(mem[k - 1]),)
        for n, f in scen.items():
            d = opt.decide(f(q[k]), ms, kap[k])
            dec[n].append((d.P.sum(), d.mem, d.exp_cost, *d.P))
    A = {n: np.array(x, float) for n, x in dec.items()}
    rows, b = [], A["published"]
    # self-checks: with the published tail the re-solve must give the stored decisions, and the closed-loop rerun the stored test result
    same = np.all(b[:, 3:] == Z[f"{rid}|P_opt"][1:len(mem)].astype(float), 1) & (b[:, 1] == mem[1:].astype(float))
    stored = next(r for r in json.load(open(os.path.join(run, str(sd), f"test_{sc}.json")))["runs"] if r["run"] == rid)
    world, orig = t.world(cfg, "test", sc), policies.make_scenarios
    closed = {}
    for n, f in scen.items():
        policies.make_scenarios = f
        r, _ = runs.execute(t, cfg, world, "test", sc, dict(family="PRISM", param=eps, deadline=D))
        closed[n] = r
    policies.make_scenarios = orig
    for n, a in A.items():
        if n == "published":
            continue
        rel = np.abs(a[:, 0] - b[:, 0]) / np.maximum(b[:, 0], 1)
        c0, c1 = closed["published"], closed[n]
        rows.append(dict(trace=sd, scenario=sc, deadline_s=D, eps=eps, tail=n, epochs=len(a), capacity_changed_pct=100 * float(np.mean(np.any(a[:, 3:] != b[:, 3:], 1))),
                         memory_changed_pct=100 * float(np.mean(a[:, 1] != b[:, 1])), capacity_change_mean_pct=100 * float(a[:, 0].sum() / b[:, 0].sum() - 1), capacity_change_p95_abs_pct=100 * float(np.quantile(rel, 0.95)),
                         estimated_cost_change_pct=100 * float(a[:, 2].sum() / b[:, 2].sum() - 1), closed_loop_cost_change_pct=100 * (c1["cost"] / c0["cost"] - 1),
                         closed_loop_violating_change_points=100 * (c1["outcome"][f"{D:g}"]["violating_window_rate"] - c0["outcome"][f"{D:g}"]["violating_window_rate"]),
                         published_resolve_matches_stored_pct=100 * float(np.mean(same)),
                         published_closed_loop_matches_stored=bool(abs(c0["cost"] - stored["cost"]) <= 1e-9 * max(1.0, abs(stored["cost"]))
                                                                   and c0["outcome"][f"{D:g}"]["violating_window_rate"] == stored["outcome"][f"{D:g}"]["violating_window_rate"])))
    return rows


if __name__ == "__main__":
    o = dict(a[2:].split("=") for a in sys.argv if a.startswith("--"))
    pd.set_option("display.width", 250, "display.max_columns", 40)
    if sys.argv[1] == "crossing":
        with ProcessPoolExecutor(int(o.get("workers", 2))) as ex:
            R = pd.DataFrame([r for x in ex.map(crossing, range(101, 106)) for r in x])
        R.to_csv(os.path.join(sys.argv[2], "R3-T11_quantile_crossing.csv"), index=False, lineterminator="\n", float_format="%.5g")
        g = R.groupby(["week", "scenario"])[["epochs", "epochs_crossing", *PAIRS, "epochs_reordered_after_calibration"]].sum()
        print(g.assign(crossing_pct=100 * g.epochs_crossing / g.epochs).to_string())
        print(R[["median_size_pct", "max_size_pct", "max_change_of_constraint_level_vs_sorting_pct", "mean_change_of_expected_demand_vs_sorting_pct"]].describe().to_string())
    else:
        run, out = sys.argv[2:4]
        plan = json.load(open(os.path.join(run, "plan.json")))
        jobs = [(run, int(sd), sc, float(s["deadline"]), s["param"]) for sd in sorted(x for x in os.listdir(run) if x.isdigit())
                for s in json.load(open(os.path.join(run, sd, "selection.json")))["selections"] if s["family"] == "PRISM" for sc in ("stationary", "new_spike")]
        with ProcessPoolExecutor(int(o.get("workers", 3))) as ex:
            R = pd.DataFrame([r for x in ex.map(tail, jobs) for r in x])
        R.to_csv(os.path.join(out, f"R3-T12_tail_extrapolation_{o.get('tag', 'B')}.csv"), index=False, lineterminator="\n", float_format="%.5g")
        print(R.groupby(["deadline_s", "scenario", "tail"]).mean(numeric_only=True).drop(columns=["trace"]).round(3).to_string())
