#!/usr/bin/env python3
"""Why PRISM costs the same at (14.5 s, eps 0.02) and (12 s, eps 0.08) in Table S19 (R3-Maj-03, R2-Min-11).

1. Reads the stored week files: costs, schedules, fallback share; compares the two settings epoch by epoch.
2. Reproduces each PRISM test week (Configuration B, published cold-started split) and records, per epoch, whether the
   fallback ran and whether the chosen capacity is the unconstrained cost minimum at the chosen memory size.
3. Reruns each week with the risk budget removed (eps = 0.999) among the sizes the budget admits (2048 and 3008 MB). If
   the schedule does not change, the budget never set the capacity.
The stored runs are Linux runs, so step 2 reproduces them exactly only on Linux. Development traces only.
  python table_s19_check.py <out dir> [--workers=4]"""
import json
import os
import platform
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from prism_r3 import REPO, runs  # noqa: E402

W = os.path.join(REPO, "prism-repro/docs/revision/calibrated_build_20261125/weeks/calbuild_p3_20261125/weeks")
EPS12 = {101: 0.08, 102: 0.03, 103: 0.08, 104: 0.08, 105: 0.08}


def one(seed):
    t = runs.TraceData.build(seed, runs.COLD_SPLIT, ("stationary",))
    cfg = runs.make_cfg(runs.CONFIG_B)
    w = t.world(cfg, "test", "stationary")
    free_cfg = runs.make_cfg(dict(runs.CONFIG_B, mem_options=(2048, 3008), default_mem=2048))
    fw = t.world(free_cfg, "test", "stationary")
    rows, sched = [], {}
    _, fa = runs.execute(t, free_cfg, fw, "test", "stationary", dict(family="PRISM", param=0.999, deadline=14.5))
    for D, st, eps in ((14.5, "CAL145C", 0.02), (12.0, "CAL12C", EPS12[seed])):
        p = os.path.join(W, st, str(seed), "PRISM", f"test_stationary_{eps:g}")
        old, z = json.load(open(p + ".json")), np.load(p + ".npz")
        sched[D] = z["P_epoch"]
        r, a = runs.execute(t, cfg, w, "test", "stationary", dict(family="PRISM", param=eps, deadline=D))
        o = r["outcome"][f"{D:g}"]
        rows.append(dict(trace=seed, deadline_s=D, eps=eps, stored_cost=old["cost"], reproduced_cost=r["cost"],
                         reproduces_exactly=bool(old["cost"] == r["cost"] and old["violating_window_rate"] == o["violating_window_rate"]
                                                 and np.array_equal(z["P_epoch"], a["P"]) and np.array_equal(z["mem_epoch"], a["mem"])),
                         stored_violating_pct=100 * old["violating_window_rate"], epochs=len(a["P"]),
                         fallback_epochs_stored=round(old["infeasible_share"] * 2016), fallback_epochs_reproduced=int(np.sum(a["cause"] != 0)),
                         epochs_at_2048_mb=int(np.sum(z["mem_epoch"] == 2048)),
                         epochs_budget_sets_capacity=int(np.sum(~a["free"])),
                         epochs_changed_without_budget=int(np.sum(np.any(a["P"] != fa["P"], axis=1) | (a["mem"] != fa["mem"]))),
                         kappa_mean=r["prism"]["kappa_mean"], kappa_floor_share=r["prism"]["kappa_floor_share"],
                         cold_per_overflow=float(sum(r["components"]["n_cold"]) / sum(r["components"]["n_od"]))))
    same = int(np.sum(np.any(sched[14.5] != sched[12.0], axis=1)))
    for r in rows:
        r["epochs_where_the_two_stored_schedules_differ"] = same
    return rows


if __name__ == "__main__":
    out = sys.argv[1]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
    import pandas as pd
    with ProcessPoolExecutor(int(opts.get("workers", 3))) as ex:
        R = [r for rs in ex.map(one, range(101, 106)) for r in rs]
    df = pd.DataFrame(R).sort_values(["deadline_s", "trace"], ascending=[False, True])
    df.to_csv(os.path.join(out, f"R3-T05_table_s19_check_{platform.system().lower()}.csv"), index=False, lineterminator="\n")
    print(df.T.to_string())
