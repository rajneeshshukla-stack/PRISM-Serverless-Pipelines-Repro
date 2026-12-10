#!/usr/bin/env python3
"""Independent recomputation of R3-T03f (s31_smoothing_pairs.py), written separately: the selected setting is read from the stored group files (not
re-derived), the test weeks are found by file name, and the statistics use the standard library with a tabulated t quantile. It also checks the
per-trace values against R3-T03d, which rounds cost to 0.1 USD and violating windows to 0.01%.
Every scenario must appear once in the table; counts must match exactly, other numbers within 1e-5 relative to max(1, |value|). Exit 0 only if all agree.
  python verify_s31_smoothing_pairs.py <R3-T03f csv> <R3-T03d csv>"""
import csv
import json
import math
import os
import statistics
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prism-repro", "docs", "revision", "closed_loop_families_20261124")
T975_4 = 2.7764451051977987                                          # Student t, 0.975 quantile, 4 degrees of freedom
TOL = 1e-5


def test_week(st, name, seed, sc):
    g = json.load(open(os.path.join(ROOT, "groups", st, f"group_{seed}_{name}.json"), encoding="utf-8"))
    p = os.path.join(ROOT, "weeks", st, str(seed), name, f"test_{sc}_{g['selected']}.json")
    w = json.load(open(p, encoding="utf-8"))
    assert w["week"] == "test" and w["scenario"] == sc and w["param"] == g["selected"], p
    return w


def mean_ci(x):
    assert len(x) == 5
    m = statistics.fmean(x)
    h = T975_4 * statistics.stdev(x) / math.sqrt(len(x))
    return m, m - h, m + h


def main(tab, t03d):
    d = {}
    for r in csv.DictReader(open(t03d, encoding="utf-8")):
        if r["family"] in ("PredHead", "PredHead+S"):
            for sc in ("stationary", "growth", "bursty", "new_spike"):
                c, v = r[sc].split("/")
                d[(r["family"], int(r["trace"]), sc)] = (float(c.replace(",", "")), float(v))
    want, bad, n, worst = {}, 0, 0, 0.0
    for sc in ("stationary", "growth", "bursty", "new_spike"):
        dv, dc, fewer = [], [], 0
        for seed in range(101, 106):
            s, u = test_week("CMPe", "PredHead+hyst", seed, sc), test_week("CMPb", "PredHead", seed, sc)
            for fam, w in (("PredHead+S", s), ("PredHead", u)):           # against the rounded per-trace table
                c, v = d[(fam, seed, sc)]
                if abs(round(w["cost"], 1) - c) > 0.051 or abs(round(100 * w["violating_window_rate"], 2) - v) > 0.0051:
                    bad += 1
                    print("R3-T03d DISAGREES", fam, seed, sc, w["cost"], 100 * w["violating_window_rate"], c, v)
            dv.append(100 * s["violating_window_rate"] - 100 * u["violating_window_rate"])
            dc.append(100 * (s["cost"] / u["cost"] - 1))
            fewer += dv[-1] < -1e-9
        (v, vl, vh), (c, cl, ch) = mean_ci(dv), mean_ci(dc)
        want[sc] = dict(traces=5, viol_points=v, viol_lo=vl, viol_hi=vh, cost_pct=c, cost_lo=cl, cost_hi=ch, traces_fewer=fewer)
    seen = set()
    for r in csv.DictReader(open(tab, encoding="utf-8")):
        sc = r["scenario"]
        if sc in seen:
            bad += 1
            print("DUPLICATE row", sc)
        seen.add(sc)
        if sc not in want or r["comparison"] != "PredHead+S minus PredHead":
            bad += 1
            print("NOT IN RECOMPUTATION", sc, r["comparison"])
            continue
        for k, x in want[sc].items():
            n += 1
            if k in ("traces", "traces_fewer"):
                if int(r[k]) != x:
                    bad += 1
                    print("DIFFERENCE", sc, k, r[k], x)
                continue
            dd = abs(float(r[k]) - x) / max(1.0, abs(x))
            worst = max(worst, dd)
            if dd > TOL:
                bad += 1
                print("DIFFERENCE", sc, k, r[k], x)
    for sc in sorted(set(want) - seen):
        bad += 1
        print("MISSING in table", sc)
    print(f"{n} numbers compared with {os.path.basename(tab)} ({len(want)} scenarios recomputed from the stored week files); largest relative difference "
          f"{worst:.2e}; {bad} above tolerance or missing")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
