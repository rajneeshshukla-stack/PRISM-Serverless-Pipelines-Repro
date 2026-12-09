#!/usr/bin/env python3
"""Expected precision of the held-out evaluation, from the spread of the paired differences on development traces (PROTOCOL_v3, section 3).
  python precision.py <run dir of the development pilot> <out.csv>"""
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402

if __name__ == "__main__":
    plan, S, T = C.load(sys.argv[1])
    P = C.per_trace(C.long_table(plan, S, T))
    _, raw = C.paired(P, [float(d) for d in plan["deadlines"]], C.PRIMARY, "central")
    rows = []
    for (c, d), (dc, dv) in raw.items():
        for what, x, m in (("cost, %", dc, C.COST_MARGIN), ("violating windows, points", dv, C.VIOL_MARGIN)):
            sd = float(np.std(x, ddof=1))
            rows.append(dict(comparison=c, deadline_s=d, endpoint=what, development_traces=len(x), sd=sd, margin=m,
                             **{f"expected_half_width_{n}_traces": float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)) for n in (25, 30, 40, 50)}))
    R = pd.DataFrame(rows)
    R.to_csv(sys.argv[2], index=False, lineterminator="\n", float_format="%.4g")
    print(R.round(3).to_string(index=False))
