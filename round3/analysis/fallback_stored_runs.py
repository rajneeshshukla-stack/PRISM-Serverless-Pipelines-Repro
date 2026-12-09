#!/usr/bin/env python3
"""Fallback frequency in every stored PRISM run of the submitted Configuration B development study (R2-Min-11, R3-Maj-03),
and in the C1-C3 test weeks (Configuration A). From stored week files only; no simulation.
Cause: if the warm miss probability of every size the epoch may use exceeds eps, no capacity can satisfy the budget
(latency-limited); otherwise the capacity grid ends too low (concurrency-limited). The stored files hold the share of
fallback epochs, not their list, so the cause is stated only where one cause is possible for the whole run.
  python fallback_stored_runs.py <out dir>"""
import glob
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import REPO, runs  # noqa: E402
from prism_repro.latency import miss_table  # noqa: E402

REV = os.path.join(REPO, "prism-repro", "docs", "revision")
rows = []
for st, D in (("CAL145C", 14.5), ("CAL12C", 12.0)):
    vw = {m: v[0] for m, v in miss_table(runs.make_cfg(dict(runs.CONFIG_B, deadline=D))).items()}
    for p in glob.glob(os.path.join(REV, "calibrated_build_20261125/weeks/calbuild_p3_20261125/weeks", st, "*", "PRISM", "*.json")):
        r = json.load(open(p))
        rows.append(dict(configuration="B", deadline_s=D, trace=r["seed"], week=r["week"], eps=r["param"], fallback_epochs=round(2016 * r["infeasible_share"]),
                         epochs=2016, mem_2048_or_more_pct=100 * r["share_mem_ge_2048"], violating_pct=100 * r["violating_window_rate"], cost_usd=r["cost"],
                         sizes_with_warm_miss_below_eps=" ".join(str(m) for m in sorted(vw) if vw[m] <= r["param"])))
T = pd.DataFrame(rows)
g = T.groupby(["deadline_s", "week", "eps"]).agg(runs=("trace", "size"), fallback_epochs=("fallback_epochs", "sum"), epochs=("epochs", "sum"),
                                                  mem_2048_or_more_pct=("mem_2048_or_more_pct", "mean"), violating_pct=("violating_pct", "mean"), mean_cost_usd=("cost_usd", "mean"),
                                                  sizes_with_warm_miss_below_eps=("sizes_with_warm_miss_below_eps", "first")).reset_index()
g["fallback_pct"] = 100 * g.fallback_epochs / g.epochs
g.round(3).to_csv(os.path.join(sys.argv[1], "R3-T07a_fallback_configuration_B_stored.csv"), index=False, lineterminator="\n")
rows = []
for st in ("C1C2", "C3"):
    for p in glob.glob(os.path.join(REV, "confirmatory_20261122/run/weeks", st, "*", "PRISM", "test_*.json")):
        r = json.load(open(p))
        rows.append(dict(set=st, trace=r["seed"], eps=r["param"], scenario=r["scenario"], fallback_pct=100 * r["infeasible_share"], mem_2048_or_more_pct=100 * r["share_mem_ge_2048"]))
A = pd.DataFrame(rows)
a = A.groupby(["set", "eps"]).agg(weeks=("trace", "size"), fallback_pct=("fallback_pct", "mean"), max_fallback_pct=("fallback_pct", "max"),
                                  mem_2048_or_more_pct=("mem_2048_or_more_pct", "mean")).reset_index()
a.round(3).to_csv(os.path.join(sys.argv[1], "R3-T07b_fallback_C1_C3_stored.csv"), index=False, lineterminator="\n")
print(g.round(2).to_string(index=False))
print(a.round(2).to_string(index=False))
print(A.groupby("set")[["fallback_pct", "mem_2048_or_more_pct"]].mean().round(2))
