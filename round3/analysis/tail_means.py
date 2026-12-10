#!/usr/bin/env python3
"""Means over traces of the forecast-tail study (R3-T12; R2-Min-07; audit of cycle 2, C2-04): one row per deadline, scenario and alternative tail, with
the mean over the five traces of every numeric column of R3-T12 and the smallest and largest single week of the closed-loop changes. These are the
values quoted in the text (Section IV-C and S19a). Each row of R3-T12 is one trace's test week of one scenario at one deadline, re-solved with one tail.
  python tail_means.py <tables dir> [--tag=B]"""
import os
import sys

import pandas as pd

COLS = ["capacity_changed_pct", "memory_changed_pct", "capacity_change_mean_pct", "capacity_change_p95_abs_pct", "estimated_cost_change_pct",
        "closed_loop_cost_change_pct", "closed_loop_violating_change_points"]


def main(tables, tag):
    D = pd.read_csv(os.path.join(tables, f"R3-T12_tail_extrapolation_{tag}.csv"))
    G = D.groupby(["deadline_s", "scenario", "tail"])
    M = G[COLS].mean().add_suffix("_mean")
    M["traces"] = G.size()
    for c in ("closed_loop_cost_change_pct", "closed_loop_violating_change_points"):
        M[c + "_min_week"] = G[c].min()
        M[c + "_max_week"] = G[c].max()
    M = M.reset_index()
    out = os.path.join(tables, f"R3-T12b_tail_means_{tag}.csv")
    M.to_csv(out, index=False, lineterminator="\n", float_format="%.6g")
    print(f"{len(M)} rows written to {out}")
    for c in COLS:
        print(f"  {c}: cell means {M[c + '_mean'].min():.4g} to {M[c + '_mean'].max():.4g}")
    print(f"  single weeks: closed-loop cost {D.closed_loop_cost_change_pct.min():.4g} to {D.closed_loop_cost_change_pct.max():.4g}; "
          f"violating windows {D.closed_loop_violating_change_points.min():.4g} to {D.closed_loop_violating_change_points.max():.4g}")
    return 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
    sys.exit(main(sys.argv[1], o.get("tag", "B")))
