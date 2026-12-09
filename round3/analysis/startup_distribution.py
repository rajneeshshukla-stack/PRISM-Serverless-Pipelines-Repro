#!/usr/bin/env python3
"""Production start-up times to place the start-up sweep against (R2-Maj-05, S-02).

Source: Huawei Public Cloud Trace 2025, every cold-start event of five regions over 31 days (Joosen et al., EuroSys 2025;
sir-lab/data-release), field totalCost_cold_start. Read from the downloaded archives; nothing is extracted or redistributed:
the output holds quantiles and shares only. Another platform than AWS Lambda, so this says how long production start-ups
are, not how long Lambda's are.
  python startup_distribution.py <cold_starts dir> <out dir>"""
import io
import os
import sys
import zipfile

import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1:3]
LEVELS = [0.5, 1, 2, 3, 4.5, 6, 8, 10]
Q = [0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
rows, allx, fmed_all = [], [], []
for reg in ("R1", "R2", "R3", "R4", "R5"):
    parts = []
    with zipfile.ZipFile(os.path.join(SRC, f"{reg}.zip")) as z:
        for n in sorted(z.namelist()):
            if n.endswith(".csv"):
                parts.append(pd.read_csv(io.BytesIO(z.read(n)), usecols=["funcName", "totalCost_cold_start"]))
    d = pd.concat(parts, ignore_index=True)
    x = d.totalCost_cold_start.to_numpy(float)
    assert np.all(np.isfinite(x)) and np.all(x > 0)
    g = d.groupby("funcName").totalCost_cold_start
    f = g.median()[g.size() >= 20].to_numpy()
    allx.append(x)
    fmed_all.append(f)
    for unit, v in (("cold-start event", x), ("function median (functions with at least 20 cold starts)", f)):
        rows.append(dict(region=reg, unit=unit, n=len(v), **{f"p{int(100 * q)}": round(float(np.quantile(v, q)), 3) for q in Q},
                         **{f"share_ge_{t:g}s_pct": round(100 * float(np.mean(v >= t)), 2) for t in LEVELS}))
    print(reg, len(x), len(f), flush=True)
for unit, parts in (("cold-start event", allx), ("function median (functions with at least 20 cold starts)", fmed_all)):
    v = np.concatenate(parts)
    rows.append(dict(region="all five", unit=unit, n=len(v), **{f"p{int(100 * q)}": round(float(np.quantile(v, q)), 3) for q in Q},
                     **{f"share_ge_{t:g}s_pct": round(100 * float(np.mean(v >= t)), 2) for t in LEVELS}))
R = pd.DataFrame(rows)
R.to_csv(os.path.join(OUT, "R3-T06_production_startup_distribution.csv"), index=False, lineterminator="\n")
print(R.to_string(index=False))
