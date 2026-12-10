#!/usr/bin/env python3
"""Second count of the quantile crossings of R3-T11 (R2-Min-08), with counting code of its own (it does not call forecast_checks.py).

  python round3/analysis/verify_crossing.py <tables dir> [--seeds=101,102,103,104,105]
Shared with forecast_checks.py: the trained forecasters and their raw predictions (the same seeded training, TraceBundle with the warm split), which
cannot be recomputed any other way because only the corrected, monotone quantiles are stored. Counted here, in plain loops over epochs: the epochs in
which a lower quantile's raw prediction exceeds the next one (per pair and in any pair), the median and largest size of a crossing relative to the
upper value (floored at 1), and the epochs whose calibrated quantiles are out of order before the cumulative maximum. Compared with
R3-T11_quantile_crossing.csv: counts exactly, sizes within a relative 1e-4 (the table keeps five significant digits). The two columns that compare
with sorting are not recomputed. Exit 0 only if all agree."""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from prism_r3 import runs  # noqa: E402
from prism_repro import forecast as F  # noqa: E402
from prism_repro.experiment import TraceBundle  # noqa: E402

PAIRS = ["q0.1 > q0.5", "q0.5 > q0.9", "q0.9 > q0.99"]


def count(seed):
    b = TraceBundle(seed, runs.make_cfg(), conformal=runs.WARM_SPLIT)
    m, out = b.models["gbm"], {}
    for sc in b.scenarios:
        fb = b._builder(b.traces[sc]["counts"], {})
        for wk in (("val", "test") if sc == "stationary" else ("test",)):
            fc = b.forecasts[(sc, wk, "gbm")]
            X, lev = fb.matrix(fc["ts"])
            raw = np.maximum(np.column_stack([m.models[t].predict(X) for t in F.TAUS]) * lev[:, None], 0.0)
            n, any_cross, per_pair, sizes, reordered = len(raw), 0, [0, 0, 0], [], 0
            fixed = np.maximum.accumulate(raw, axis=1)
            cal = F.apply_offset(fixed, fc["s"])
            for k in range(n):
                hit = False
                for i in range(3):
                    lo, hi = float(raw[k, i]), float(raw[k, i + 1])
                    if lo > hi:
                        per_pair[i] += 1
                        hit = True
                        sizes.append((lo - hi) / max(hi, 1.0))
                any_cross += hit
                reordered += any(float(cal[k, i + 1]) < float(cal[k, i]) for i in range(3))
            out[(seed, sc, wk)] = dict(epochs=n, epochs_crossing=any_cross, **{p: per_pair[i] for i, p in enumerate(PAIRS)},
                                       median_size_pct=100 * float(np.median(sizes)) if sizes else 0.0, max_size_pct=100 * max(sizes) if sizes else 0.0,
                                       epochs_reordered_after_calibration=reordered)
    return out


def main(tables, seeds):
    want = {}
    for s in seeds:
        want.update(count(s))
    bad = n = 0
    seen = set()
    for r in csv.DictReader(open(os.path.join(tables, "R3-T11_quantile_crossing.csv"), encoding="utf-8")):
        k = (int(r["trace"]), r["scenario"], r["week"])
        if k[0] not in seeds:
            continue
        seen.add(k)
        if k not in want:
            bad += 1
            print("MISSING in recount", k)
            continue
        for col, w in want[k].items():
            n += 1
            if col in ("median_size_pct", "max_size_pct"):
                ok = abs(float(r[col]) - w) <= 1e-4 * max(1.0, abs(w))
            else:
                ok = int(r[col]) == int(w)
            if not ok:
                bad += 1
                print("DIFFERENCE", k, col, r[col], w)
    for k in set(want) - seen:
        bad += 1
        print("MISSING in table", k)
    print(f"{n} numbers compared with R3-T11_quantile_crossing.csv ({len(want)} trace-scenario-weeks recounted); {bad} differences")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
    sys.exit(main(sys.argv[1], [int(x) for x in o.get("seeds", "101,102,103,104,105").split(",")]))
