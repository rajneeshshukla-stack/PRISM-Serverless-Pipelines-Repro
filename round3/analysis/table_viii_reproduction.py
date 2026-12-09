#!/usr/bin/env python3
"""Every test week behind Tables VIII and S19, run again and compared with the stored files (baseline reproduction; R2-Maj-22, R3-Maj-03).
The stored weeks come from Linux; on Linux all values and schedules should be identical. On Windows the forecasters train to slightly different trees, so
the script then measures the platform effect instead.    python table_viii_reproduction.py <out dir> [--traces=101,102]"""
import glob
import json
import os
import platform
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import REPO, runs  # noqa: E402

W = os.path.join(REPO, "prism-repro/docs/revision/calibrated_build_20261125/weeks/calbuild_p3_20261125/weeks")
NAMES = {"PRISM": ("PRISM", None), "MemAdapt_q90": ("MemAdapt-q90", None), "QuantProv_q90": ("QuantProv-q90", 1024), "Reactive": ("Reactive", 1024)}

if __name__ == "__main__":
    opts = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
    rows = []
    for seed in map(int, opts.get("traces", "101,102,103,104,105").split(",")):
        t = runs.TraceData.build(seed, runs.COLD_SPLIT, ("stationary",))
        cfg = runs.make_cfg(runs.CONFIG_B)
        w = t.world(cfg, "test", "stationary")
        for st, D in (("CAL145C", 14.5), ("CAL12C", 12.0)):
            for p in sorted(glob.glob(os.path.join(W, st, str(seed), "*", "test_stationary_*.json"))):
                fam, mem = NAMES[os.path.basename(os.path.dirname(p))]
                old, z = json.load(open(p)), np.load(p[:-4] + "npz")
                x = float(os.path.basename(p)[len("test_stationary_"):-5])
                r, a = runs.execute(t, cfg, w, "test", "stationary", dict(family=fam, param=x, mem=mem, deadline=D))
                o = r["outcome"][f"{D:g}"]
                rows.append(dict(platform=platform.system(), trace=seed, deadline_s=D, policy=fam, parameter=x, stored_cost=old["cost"], cost=r["cost"],
                                 stored_violating_pct=100 * old["violating_window_rate"], violating_pct=100 * o["violating_window_rate"],
                                 cost_identical=old["cost"] == r["cost"], violating_identical=old["violating_window_rate"] == o["violating_window_rate"],
                                 schedule_identical=bool(np.array_equal(z["P_epoch"], a["P"]) and np.array_equal(z["mem_epoch"], a["mem"]))))
                print(rows[-1], flush=True)
    d = pd.DataFrame(rows)
    d["cost_difference_pct"] = 100 * (d.cost / d.stored_cost - 1)
    d.to_csv(os.path.join(sys.argv[1], f"R3-T24_table_VIII_reproduction_{platform.system().lower()}.csv"), index=False, lineterminator="\n")
    print(len(d), "weeks;", int((d.cost_identical & d.violating_identical & d.schedule_identical).sum()), "identical in cost, violating windows and schedule")
