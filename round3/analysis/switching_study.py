#!/usr/bin/env python3
"""Sensitivity to the overhead of changing memory size (R2-Maj-13). Development evidence; the overheads are assumptions, not measurements.

PRISM changes memory only where two sizes are close in estimated cost, so the study uses the settings in which it does so: Configuration A,
14.5 s, at each trace's validation-selected eps and at fixed eps. For t_sw = 0, 2, 5, 10 minutes and both transition models of
prism_r3/switching.py (overlap, gap), every week is compared with the same controller holding one size all week (memory not
optimised: 1024 MB, and 2048 MB), which never pays the overhead. Cost: extended model (central) plus the capacity billed during transitions.
  python switching_study.py <run dir of dev_A> <out dir> [--workers=4] [--forecasts=<dir>]
--forecasts: where the run's forecasts are, if not in <run dir>/forecasts (a sweep that reused another run's forecasts keeps only their hashes in
forecast_manifest.json); every file must have the SHA-256 the run's manifest records, or the study stops."""
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import confirmatory as C  # noqa: E402
from prism_r3 import driver, runs  # noqa: E402
from prism_r3.switching import Switching  # noqa: E402


def one(job):
    run, sd, sc, eps_list, fdir = job
    plan = json.load(open(os.path.join(run, "plan.json")))
    cfg = driver.plan_cfg(plan).with_(deadline=14.5)
    t = runs.TraceData.load(os.path.join(fdir, f"trace_{sd}.npz"))
    w, out = t.world(cfg, "test", sc), []

    def add(eps, arm, t_sw, mode, r, sw=0, extra=0.0):
        out.append(dict(seed=sd, scenario=sc, eps=eps, arm=arm, t_sw_min=t_sw, transition=mode, cost=r["cost_ext"]["central"] + extra, transition_capacity_usd=extra, switches=sw,
                        violating_pct=100 * r["outcome"]["14.5"]["violating_window_rate"], mem_2048_or_more_pct=100 * sum(v for m, v in r["mem_share"].items() if int(m) >= 2048)))
    for eps in eps_list:
        for mode in ("overlap", "gap"):
            for t_sw in (0, 2, 5, 10):
                if t_sw == 0 and mode == "gap":
                    continue
                a = Switching(t_sw, mode, w.g[0])
                r, _ = runs.execute(t, cfg, w, "test", sc, dict(family="PRISM", param=eps, deadline=14.5), actuation=a)
                add(eps, "memory chosen hourly", t_sw, mode if t_sw else "none", r, a.switches, a.extra_gbs * cfg.prices.pc)
        for m in (1024, 2048):
            c = cfg.with_(default_mem=m)
            r, _ = runs.execute(t, c, runs._with_cfg(w, c), "test", sc, dict(family="PRISM", param=eps, deadline=14.5, prism=dict(optimise_memory=False)))
            add(eps, f"{m} MB all week", 0, "none", r)
    return out


if __name__ == "__main__":
    run, out = sys.argv[1:3]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--"))
    fdir = opt.get("forecasts", os.path.join(run, "forecasts"))
    plan = json.load(open(os.path.join(run, "plan.json")))
    manifest = json.load(open(os.path.join(run, "forecast_manifest.json")))
    jobs, chosen = [], {}
    for sd in sorted(int(x) for x in os.listdir(run) if x.isdigit()):
        h = hashlib.sha256(open(os.path.join(fdir, f"trace_{sd}.npz"), "rb").read()).hexdigest()
        if h != manifest[str(sd)]:
            sys.exit(f"forecasts of trace {sd} in {fdir} are not the ones the run used (SHA-256 {h[:12]} against {manifest[str(sd)][:12]})")
        s = next(x for x in json.load(open(os.path.join(run, str(sd), "selection.json")))["selections"] if x["family"] == "PRISM" and x["deadline"] == 14.5)
        chosen[sd] = s["param"]
        jobs += [(run, sd, sc, sorted({0.005, 0.01, 0.02, s["param"]}), fdir) for sc in plan["scenarios"]]
    print(f"forecasts: {fdir} (SHA-256 of every trace equals the run's forecast_manifest.json)")
    with ProcessPoolExecutor(int(opt.get("workers", 4))) as ex:
        R = pd.DataFrame([r for x in ex.map(one, jobs) for r in x])
    R["selected"] = R.eps == R.seed.map(chosen)
    R.to_csv(os.path.join(out, "R3-T14a_memory_switching_runs.csv"), index=False, lineterminator="\n", float_format="%.6g")
    rows = []
    for label, g in [("validation-selected", R[R.selected])] + [(f"{e:g}", R[R.eps == e]) for e in (0.005, 0.01, 0.02)]:
        P = g.groupby(["arm", "t_sw_min", "transition", "seed"])[["cost", "violating_pct", "switches", "transition_capacity_usd", "mem_2048_or_more_pct"]].mean().reset_index()
        ref = P[(P.arm == "1024 MB all week")].set_index("seed").sort_index()
        for (arm, t, m), q in P.groupby(["arm", "t_sw_min", "transition"]):
            q = q.set_index("seed").sort_index()
            (c, cl, ch), (v, vl, vh) = C.t_ci(100 * (q.cost / ref.cost - 1)), C.t_ci(q.violating_pct - ref.violating_pct)
            rows.append(dict(eps=label, arm=arm, t_sw_min=t, transition=m, traces=len(q), cost=q.cost.mean(), violating_pct=q.violating_pct.mean(), switches_per_week=q.switches.mean(),
                             transition_capacity_usd=q.transition_capacity_usd.mean(), mem_2048_or_more_pct=q.mem_2048_or_more_pct.mean(), cost_vs_1024_pct=c, cost_lo=cl, cost_hi=ch, points_vs_1024=v, points_lo=vl, points_hi=vh))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out, "R3-T14b_memory_switching_summary.csv"), index=False, lineterminator="\n", float_format="%.5g")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(S.round(2).to_string(index=False))
