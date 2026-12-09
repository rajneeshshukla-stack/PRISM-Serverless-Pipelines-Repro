#!/usr/bin/env python3
"""Recalibration on and off, each tuned by the same rule (R2-Maj-09). Development traces; exploratory.
  python recalibration_study.py <run dir of dev_<A|B>_recalibration> <out dir> <label>
Writes <label>a (test frontiers by variant and eps), <label>b (cost at matched violating-window rates, recalibrated minus not), <label>c (the two tuned
selections compared). A comparison at a rate is made only where both variants reach it on at least 4 of 5 traces."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402

NAMES = {None: "PRISM", "norecal": "PRISM, no recalibration"}
RATES = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0]


def frontier(T):
    rows = []
    for (seed, sc), t in T.items():
        for r in t["runs"]:
            if "frontier" in r["roles"] and r.get("tag") in NAMES and r["family"] == "PRISM":
                d = f"{float(r['deadline']):g}"
                rows.append(dict(variant=NAMES[r.get("tag")], seed=seed, scenario=sc, deadline=float(d), eps=r["param"], cost=r["cost_ext"]["central"],
                                 viol=100 * r["outcome"][d]["violating_window_rate"]))
    return pd.DataFrame(rows).groupby(["variant", "deadline", "eps", "seed"], as_index=False)[["cost", "viol"]].mean()


if __name__ == "__main__":
    run, out, lab = sys.argv[1:4]
    plan, S, T = C.load(run)
    F = frontier(T)
    A = F.groupby(["variant", "deadline", "eps"], as_index=False).agg(traces=("seed", "size"), cost=("cost", "mean"), viol=("viol", "mean"), viol_sd=("viol", "std"))
    A.to_csv(os.path.join(out, f"{lab}a_recalibration_frontiers.csv"), index=False, lineterminator="\n", float_format="%.6g")
    rows = []
    for d, g in F.groupby("deadline"):
        env = {(v, s): C.envelope(list(zip(h.viol, h.cost))) for (v, s), h in g.groupby(["variant", "seed"])}
        seeds = sorted(g.seed.unique())
        for v in RATES:
            q = [(C.cost_at(env[("PRISM", s)], v), C.cost_at(env[("PRISM, no recalibration", s)], v)) for s in seeds]
            ok = [(a, b) for a, b in q if a is not None and b is not None]
            row = dict(deadline_s=d, target_viol_pct=v, traces=len(seeds), both_reach=len(ok))
            if len(ok) >= 4:
                m, lo, hi = C.t_ci([100 * (a / b - 1) for a, b in ok])
                row.update(recalibrated_minus_not_pct=m, lo=lo, hi=hi, recalibrated_cost=np.mean([a for a, _ in ok]), not_recalibrated_cost=np.mean([b for _, b in ok]))
            rows.append(row)
    B = pd.DataFrame(rows)
    B.to_csv(os.path.join(out, f"{lab}b_recalibration_matched.csv"), index=False, lineterminator="\n", float_format="%.6g")
    P = C.per_trace(C.long_table(plan, S, T))
    Q, _ = C.paired(P, [float(x) for x in plan["deadlines"]], [("R", "PRISM, no recalibration")], "central")
    Q.to_csv(os.path.join(out, f"{lab}c_recalibration_selected.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 220, "display.max_columns", 30)
    print(A.round(3).to_string(index=False), "\n", B.round(2).to_string(index=False), "\n",
          Q[["deadline_s", "prism_cost", "comparator_cost", "cost_pct", "cost_lo", "cost_hi", "prism_viol", "comparator_viol", "viol_points", "viol_lo", "viol_hi"]].round(2).to_string(index=False))
