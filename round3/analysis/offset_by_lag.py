#!/usr/bin/env python3
"""Rule (L9) of reading_rules_cross_round_addendum_1.md: mean online conformal offset `s` of the test weeks, per lag, from the forecast files of
each plan (runs.TraceData), per trace (mean over the 4 x 2016 test epochs), over traces (95% t interval) and paired against the base lag.
  python offset_by_lag.py <out dir> <prefix> <base level>=<run dir> <level>=<run dir> [...]      writes <prefix>o_offset_by_lag.csv"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import runs  # noqa: E402


def per_trace(run):
    out = {}
    for p in sorted(glob.glob(os.path.join(run, "forecasts", "trace_*.npz"))):
        t = runs.TraceData.load(p)
        vals = np.concatenate([np.asarray(t.forecasts[(sc, "test")]["s"], float) for sc in t.scenarios])
        out[int(t.seed)] = float(vals.mean())
    return out


def main(out, prefix, levels):
    base_name, base_run = levels[0]
    B = per_trace(base_run)
    rows = []
    for name, run in levels:
        A = per_trace(run)
        seeds = sorted(set(A) & set(B))
        m, lo, hi = C.t_ci([A[s] for s in seeds])
        r = dict(level=name, traces=len(seeds), offset_mean=m, offset_lo=lo, offset_hi=hi)
        if name != base_name:
            d, dlo, dhi = C.t_ci([A[s] - B[s] for s in seeds])
            r.update(diff_from_base=d, diff_lo=dlo, diff_hi=dhi)
        rows.append(r)
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(out, f"{prefix}o_offset_by_lag.csv"), index=False, lineterminator="\n", float_format="%.6g")
    return D


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], [x.split("=", 1) for x in a[2:]])
