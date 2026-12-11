#!/usr/bin/env python3
"""Independent recomputation of <prefix>o_offset_by_lag.csv (offset_by_lag.py) without the project's loader: every forecast file is opened as a
zip archive and each array `fc|<scenario>|test|s.npy` is read with numpy.lib.format; plain-Python means and t intervals. Agreement: relative
difference below 1e-5 (relative to max(1, |x|)), trace counts exactly.
  python verify_offset_by_lag.py <tables dir> <prefix> <base level>=<run dir> <level>=<run dir> [...]      exit 0 if equal"""
import csv
import glob
import math
import os
import sys
import zipfile

import numpy as np
from scipy.stats import t as T

TOL = 1e-5


def ci(x):
    n = len(x)
    m = sum(x) / n
    sd = math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1))
    h = T.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h


def traces(run):
    out = {}
    for p in sorted(glob.glob(os.path.join(run, "forecasts", "trace_*.npz"))):
        seed = int(os.path.basename(p)[6:-4])
        tot, n = 0.0, 0
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if name.startswith("fc|") and name.endswith("|test|s.npy"):
                    with z.open(name) as f:
                        a = np.lib.format.read_array(f, allow_pickle=False)
                    tot += float(np.sum(a, dtype=np.float64))
                    n += a.size
        out[seed] = tot / n
    return out


def main(tables, prefix, levels):
    base_name, base_run = levels[0]
    B = traces(base_run)
    want = {}
    for name, run in levels:
        A = traces(run)
        seeds = sorted(set(A) & set(B))
        m = ci([A[s] for s in seeds])
        w = dict(traces=len(seeds), offset_mean=m[0], offset_lo=m[1], offset_hi=m[2])
        if name != base_name:
            d = ci([A[s] - B[s] for s in seeds])
            w.update(diff_from_base=d[0], diff_lo=d[1], diff_hi=d[2])
        want[name] = w
    got = {r["level"]: r for r in csv.DictReader(open(os.path.join(tables, f"{prefix}o_offset_by_lag.csv"), encoding="utf-8"))}
    bad = []
    if set(got) != set(want):
        bad.append(f"levels differ: {sorted(set(got) ^ set(want))}")
    for k, w in want.items():
        g = got.get(k)
        if g is None:
            continue
        for c, v in w.items():
            x = float(g[c]) if g.get(c) not in (None, "") else float("nan")
            if (c == "traces" and int(round(x)) != v) or not (abs(x - v) <= TOL * max(1.0, abs(v))):
                bad.append(f"{k} {c}: table {g.get(c)} recomputed {v}")
    print(f"{len(want)} levels recomputed; {len(bad)} differences")
    for b in bad:
        print("  " + b)
    return 0 if not bad else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], [x.split("=", 1) for x in a[2:]]))
