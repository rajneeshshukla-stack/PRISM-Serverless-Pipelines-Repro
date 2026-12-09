#!/usr/bin/env python3
"""Independent aggregation of the restricted-search study (R3-T09; R2-Maj-10, R2-Min-09): recomputes R3-T09b, the summary, from R3-T09a, the
per-epoch results, without importing concurrency_search.py. Per case, deadline and risk budget: the number of epochs, epochs where only the exact
per-stage search found a feasible capacity, epochs where neither did, the median, 95th percentile and maximum of the published family's cost gap,
the median and 95th percentile of the gap of the family searched over all levels, and the median run times. R3-T09b prints four significant digits,
so agreement means a relative difference below 5e-4.
  python verify_concurrency_search.py <tables dir>"""
import csv
import os
import sys

import numpy as np


def vals(rows, k):
    return np.array([float(r[k]) for r in rows if r[k] != ""])


if __name__ == "__main__":
    t = sys.argv[1]
    with open(os.path.join(t, "R3-T09a_concurrency_search_epochs.csv"), encoding="utf-8") as f:
        E = list(csv.DictReader(f))
    with open(os.path.join(t, "R3-T09b_concurrency_search_summary.csv"), encoding="utf-8") as f:
        S = list(csv.DictReader(f))
    yes = lambda x: x == "True"  # noqa: E731
    worst, n, bad = 0.0, 0, 0
    for s in S:
        g = [e for e in E if e["case"] == s["case"] and float(e["deadline_s"]) == float(s["deadline_s"]) and float(e["eps"]) == float(s["eps"])]
        gap, gall = vals(g, "gap_published_pct"), vals(g, "gap_all_levels_pct")
        mine = dict(epochs=len(g), only_exact_feasible=sum(yes(e["exact_feasible"]) and not yes(e["published_feasible"]) for e in g),
                    neither_feasible=sum(not yes(e["exact_feasible"]) and not yes(e["published_feasible"]) for e in g),
                    ms_exact=float(np.median(vals(g, "ms_exact"))), ms_published=float(np.median(vals(g, "ms_published"))))
        if len(gap):
            mine.update(gap_median_pct=float(np.median(gap)), gap_p95_pct=float(np.quantile(gap, 0.95)), gap_max_pct=float(gap.max()))
        if len(gall):
            mine.update(gap_all_levels_median_pct=float(np.median(gall)), gap_all_levels_p95_pct=float(np.quantile(gall, 0.95)))
        for k, v in mine.items():
            e = abs(float(s[k]) - v) / max(1.0, abs(v))
            worst, n = max(worst, e), n + 1
            if e > 5e-4:
                bad += 1
                print("DIFF", s["case"], s["deadline_s"], s["eps"], k, s[k], v)
    print(f"{len(S)} summary rows from {len(E)} epochs; {n} numbers compared with R3-T09b; largest relative difference {worst:.2e}; {bad} above 5e-4")
    sys.exit(0 if bad == 0 else 1)
