#!/usr/bin/env python3
"""Table VIII with uncertainty (R2-Min-19): 95% t intervals over the five development traces, from the reproduced week values.
  python table_viii_intervals.py <R3-T24_table_VIII_reproduction_linux.csv> <out dir>"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats


def ci(x):
    x = np.asarray(x, float)
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return x.mean(), x.mean() - h, x.mean() + h


if __name__ == "__main__":
    d = pd.read_csv(sys.argv[1])
    assert len(d) == 30 and (d.cost_identical & d.violating_identical & d.schedule_identical).all()
    rows = []
    for (D, p), g in d.groupby(["deadline_s", "policy"], sort=False):
        (c, cl, ch), (v, vl, vh) = ci(g.cost), ci(g.violating_pct)
        rows.append(dict(deadline_s=D, policy=p, traces=len(g), mean_cost=c, cost_lo=cl, cost_hi=ch, mean_violating_pct=v, viol_lo=vl, viol_hi=vh, weeks_meeting_target=int((g.violating_pct <= 2).sum())))
    A = pd.DataFrame(rows).sort_values(["deadline_s", "policy"], ascending=[False, True])
    rows = []
    for D, g in d.groupby("deadline_s"):
        a, b = (g[g.policy == p].set_index("trace").sort_index() for p in ("PRISM", "MemAdapt-q90"))
        x, y = 100 * (a.cost / b.cost - 1), a.violating_pct - b.violating_pct
        (c, cl, ch), (v, vl, vh) = ci(x), ci(y)
        rows.append(dict(deadline_s=D, comparison="PRISM against MemAdapt-q90", traces=len(x), cost_pct=c, cost_lo=cl, cost_hi=ch, lowest=x.min(), highest=x.max(), viol_points=v, viol_lo=vl, viol_hi=vh))
    B = pd.DataFrame(rows).sort_values("deadline_s", ascending=False)
    A.to_csv(os.path.join(sys.argv[2], "R3-T28a_table_VIII_with_intervals.csv"), index=False, lineterminator="\n", float_format="%.5g")
    B.to_csv(os.path.join(sys.argv[2], "R3-T28b_table_VIII_paired.csv"), index=False, lineterminator="\n", float_format="%.5g")
    pd.set_option("display.width", 200, "display.max_columns", 30)
    print(A.round(2).to_string(index=False), "\n", B.round(2).to_string(index=False))
