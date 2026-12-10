#!/usr/bin/env python3
"""Second count of the quantile crossings of R3-T11 (R2-Min-08), with counting code of its own (it does not call forecast_checks.py).

  python round3/analysis/verify_crossing.py <tables dir> [--seeds=101,102,103,104,105]
Shared with forecast_checks.py: the trained forecasters and their raw predictions (the same seeded training, TraceBundle with the warm split), which
cannot be recomputed any other way because only the corrected, monotone quantiles are stored. Counted here, in plain loops over epochs: the epochs in
which a lower quantile's raw prediction exceeds the next one (per pair and in any pair), the median and largest size of a crossing relative to the
upper value (floored at 1), and the epochs whose calibrated quantiles are out of order before the cumulative maximum. Also recomputed here (audit of
cycle 2, C2-04), with this script's own quantile function (knots 0.1, 0.5, 0.9, 0.99 and 0.999 = q0.99 + (q0.99 - q0.9), linear lower tail, floor at 0)
and its own offset: the largest change of the constraint's demand level (the 0.895 quantile) and the mean change of expected demand (the mean of the 100
stratified scenarios) when the four raw values are sorted instead of repaired by the cumulative maximum. Compared with R3-T11_quantile_crossing.csv:
counts exactly, the other numbers within a relative 1e-4 of the value (the table keeps five significant digits). Exit 0 only if all agree."""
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


KNOTS = (0.1, 0.5, 0.9, 0.99, 0.999)
LEVELS = (np.arange(100) + 0.5) / 100


def cumulative_max(q):
    out, m = [], -float("inf")
    for x in q:
        m = max(m, float(x))
        out.append(m)
    return out


def offset(q, f):
    """exp(s) on q0.9 and q0.99; f is one offset or a pair (q0.9, q0.99)."""
    a, b = (float(f), float(f)) if np.ndim(f) == 0 else (float(f[0]), float(f[1]))
    return [q[0], q[1], q[2] * np.exp(a), q[3] * np.exp(b)]


def values(q4, p):
    kn = list(q4) + [q4[3] + (q4[3] - q4[2])]
    p = np.atleast_1d(np.asarray(p, float))
    v = np.interp(p, KNOTS, kn)
    lo = p < KNOTS[0]
    v[lo] = kn[0] - (kn[1] - kn[0]) / (KNOTS[1] - KNOTS[0]) * (KNOTS[0] - p[lo])
    return np.maximum.accumulate(np.maximum(v, 0.0))


def level(q4, p):
    return float(values(q4, [p])[0])


def expected(q4):
    return float(values(q4, LEVELS).mean())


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
            s_off = np.asarray(fc["s"], float)
            worst, ratios = 0.0, []
            for k in range(n):
                f = s_off if s_off.ndim == 0 else (s_off[k] if s_off.ndim == 1 else s_off[k, :])
                rep = offset(cumulative_max(raw[k]), f)            # the published path: repair, offset, then order again
                srt = offset(sorted(float(x) for x in raw[k]), f)  # the alternative: sort the four raw values first
                lv_rep, lv_srt = level(cumulative_max(rep), 0.895), level(cumulative_max(srt), 0.895)
                worst = max(worst, abs(lv_srt / lv_rep - 1) if lv_rep > 0 else (0.0 if lv_srt == 0 else float("inf")))
                ratios.append(expected(cumulative_max(srt)) / expected(cumulative_max(rep)) - 1)
            out[(seed, sc, wk)] = dict(epochs=n, epochs_crossing=any_cross, **{p: per_pair[i] for i, p in enumerate(PAIRS)},
                                       median_size_pct=100 * float(np.median(sizes)) if sizes else 0.0, max_size_pct=100 * max(sizes) if sizes else 0.0,
                                       epochs_reordered_after_calibration=reordered, max_change_of_constraint_level_vs_sorting_pct=100 * worst,
                                       mean_change_of_expected_demand_vs_sorting_pct=100 * float(np.mean(ratios)))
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
            if col in ("median_size_pct", "max_size_pct", "max_change_of_constraint_level_vs_sorting_pct", "mean_change_of_expected_demand_vs_sorting_pct"):
                ok = abs(float(r[col]) - w) <= 1e-4 * max(abs(w), 1e-6)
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
