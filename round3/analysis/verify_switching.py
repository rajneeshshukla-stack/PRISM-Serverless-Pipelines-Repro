#!/usr/bin/env python3
"""Independent recomputation of R3-T14b from R3-T14a, and an anchor of the zero-overhead arm to the stored runs (imports neither
switching_study.py nor confirmatory.py).

  python round3/analysis/verify_switching.py <run dir of dev_A> <tables dir>
1. R3-T14b_memory_switching_summary.csv from R3-T14a_memory_switching_runs.csv: per budget label (each trace's validation-selected budget, or
   0.005, 0.01, 0.02), arm, overhead and transition model: per-trace means over the test weeks, their means, and the mean of per-trace differences
   against holding 1024 MB all week (cost in %, violating windows in points) with 95% t intervals. R3-T14a keeps six significant digits and R3-T14b
   five, so numbers must agree within a relative 1e-4, and percentage cost differences within 2e-3 percentage points.
2. Anchor: with no overhead, "memory chosen hourly" at a trace's validation-selected budget is PRISM's selected run of the stored test weeks; its
   cost (central billing) and violating windows must equal those in test_<scenario>.json of the run (relative 1e-5).
Exit 0 only if both hold."""
import csv
# Differences are divided by max(1, |value|): the values are USD, percent and percentage points, and differences of percentages carry the
# absolute rounding of their six-digit inputs, so near zero a relative test would fail on rounding alone (a trial at the end of cycle 2 flagged a
# bound of -0.019976 against -0.019974 points). The largest absolute difference of the columns with an absolute tolerance is reported too.
import json
import math
import os
import sys

from scipy.stats import t as student


def tci(x):
    n = len(x)
    m = sum(x) / n
    if n < 2:
        return m, float("nan"), float("nan")
    h = student.ppf(0.975, n - 1) * math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) / math.sqrt(n)
    return m, m - h, m + h


def main(run, tables):
    A = list(csv.DictReader(open(os.path.join(tables, "R3-T14a_memory_switching_runs.csv"), encoding="utf-8")))
    S = list(csv.DictReader(open(os.path.join(tables, "R3-T14b_memory_switching_summary.csv"), encoding="utf-8")))
    bad, n, worst, worst_abs = 0, 0, 0.0, 0.0

    def cmp(where, col, got, want, abs_tol=None):
        nonlocal bad, n, worst, worst_abs
        n += 1
        g, w = float(got), float(want)
        if math.isnan(g) and math.isnan(w):
            return
        d = abs(g - w)
        ok = d <= abs_tol if abs_tol is not None else d <= 1e-4 * max(1.0, abs(w))   # percent, points, USD: see the module note
        if abs_tol is None:
            worst = max(worst, d / max(1.0, abs(w)))
        else:
            worst_abs = max(worst_abs, d)
        if not ok:
            bad += 1
            print("DIFFERENCE", where, col, got, want)

    # 1. summary from the runs
    cols = ("cost", "violating_pct", "switches", "transition_capacity_usd", "mem_2048_or_more_pct")
    for r in A:
        for c in cols:
            r[c] = float(r[c])
    labels = [("validation-selected", [r for r in A if r["selected"] == "True"])] + [(f"{e:g}", [r for r in A if float(r["eps"]) == e]) for e in (0.005, 0.01, 0.02)]
    want = {}
    for lab, rows in labels:
        per = {}
        for r in rows:
            per.setdefault((r["arm"], r["t_sw_min"], r["transition"], int(r["seed"])), []).append(r)
        mean = {k: {c: sum(x[c] for x in v) / len(v) for c in cols} for k, v in per.items()}
        ref = {k[3]: v for k, v in mean.items() if k[0] == "1024 MB all week"}
        groups = {}
        for (arm, t, m, s), v in mean.items():
            groups.setdefault((arm, t, m), {})[s] = v
        for (arm, t, m), g in groups.items():
            seeds = sorted(g)
            dc = [100 * (g[s]["cost"] / ref[s]["cost"] - 1) for s in seeds]
            dv = [g[s]["violating_pct"] - ref[s]["violating_pct"] for s in seeds]
            (c, cl, ch), (v, vl, vh) = tci(dc), tci(dv)
            want[(lab, arm, f"{float(t):g}", m)] = dict(traces=len(seeds), cost=sum(g[s]["cost"] for s in seeds) / len(seeds),
                                                         violating_pct=sum(g[s]["violating_pct"] for s in seeds) / len(seeds),
                                                         switches_per_week=sum(g[s]["switches"] for s in seeds) / len(seeds),
                                                         transition_capacity_usd=sum(g[s]["transition_capacity_usd"] for s in seeds) / len(seeds),
                                                         mem_2048_or_more_pct=sum(g[s]["mem_2048_or_more_pct"] for s in seeds) / len(seeds),
                                                         cost_vs_1024_pct=c, cost_lo=cl, cost_hi=ch, points_vs_1024=v, points_lo=vl, points_hi=vh)
    seen = set()
    for r in S:
        k = (r["eps"], r["arm"], f"{float(r['t_sw_min']):g}", r["transition"])
        seen.add(k)
        if k not in want:
            bad += 1
            print("MISSING in recomputation", k)
            continue
        for col, w in want[k].items():
            if col == "traces":
                n += 1
                if str(r[col]) != str(w):
                    bad += 1
                    print("DIFFERENCE", k, col, r[col], w)
            else:
                cmp(k, col, r[col], w, 2e-3 if col in ("cost_vs_1024_pct", "cost_lo", "cost_hi") else None)
    for k in set(want) - seen:
        bad += 1
        print("MISSING in table", k)
    # 2. anchor to the stored test weeks
    anchors = 0
    for r in A:
        if r["selected"] == "True" and r["arm"] == "memory chosen hourly" and float(r["t_sw_min"]) == 0:
            rid = f"PRISM|auto|{float(r['eps']):g}|D14.5"
            J = json.load(open(os.path.join(run, r["seed"], f"test_{r['scenario']}.json"), encoding="utf-8"))
            st = next(x for x in J["runs"] if x["run"] == rid)
            anchors += 1
            for col, w in (("cost", st["cost_ext"]["central"]), ("violating_pct", 100 * st["outcome"]["14.5"]["violating_window_rate"])):
                n += 1
                if abs(r[col] - w) > 1e-5 * max(1.0, abs(w)):
                    bad += 1
                    print("ANCHOR DIFFERS", r["seed"], r["scenario"], rid, col, r[col], w)
    print(f"{n} numbers compared ({len(S)} summary rows recomputed from {len(A)} runs; {anchors} zero-overhead runs anchored to the stored test weeks); "
          f"largest absolute difference {worst_abs:.2e} points over the cost percentages (tolerance 2e-3); largest relative difference {worst:.2e}; "
          f"{bad} above tolerance or missing")
    return 0 if bad == 0 and anchors > 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
