#!/usr/bin/env python3
"""Independent check of R3-T12b (audit of cycle 2, C2-04), written separately from tail_means.py: plain loops over the rows of R3-T12 (csv module, no
pandas), the mean over traces per deadline, scenario and tail of every numeric column, and the smallest and largest single week of the two closed-loop
columns; every cell of R3-T12b compared within a relative 1e-5 of the value (floor 1e-6; R3-T12b keeps six significant digits), every row present once,
and each cell built from five traces. What this does not check: the per-row values of R3-T12 themselves, which come from re-solving the stored decision
epochs (forecast_checks.py); their anchor is the study's self-check columns (the published tail reproduces every stored decision and test result).
  python verify_tail_means.py <tables dir> [--tag=B]"""
import csv
import os
import sys

NUM = ["capacity_changed_pct", "memory_changed_pct", "capacity_change_mean_pct", "capacity_change_p95_abs_pct", "estimated_cost_change_pct",
       "closed_loop_cost_change_pct", "closed_loop_violating_change_points"]
EXTREME = ["closed_loop_cost_change_pct", "closed_loop_violating_change_points"]


def main(tables, tag):
    cells = {}
    for r in csv.DictReader(open(os.path.join(tables, f"R3-T12_tail_extrapolation_{tag}.csv"), encoding="utf-8")):
        k = (float(r["deadline_s"]), r["scenario"], r["tail"])
        c = cells.setdefault(k, {"n": 0, "traces": set(), **{x: [] for x in NUM}})
        c["n"] += 1
        c["traces"].add(r["trace"])
        for x in NUM:
            c[x].append(float(r[x]))
    want = {}
    for k, c in cells.items():
        w = {f"{x}_mean": sum(c[x]) / len(c[x]) for x in NUM}
        for x in EXTREME:
            w[f"{x}_min_week"], w[f"{x}_max_week"] = min(c[x]), max(c[x])
        w["traces"] = float(len(c["traces"]))
        want[k] = (w, c["n"])
    bad, n, worst, seen = [], 0, 0.0, set()
    for r in csv.DictReader(open(os.path.join(tables, f"R3-T12b_tail_means_{tag}.csv"), encoding="utf-8")):
        k = (float(r["deadline_s"]), r["scenario"], r["tail"])
        if k in seen:
            bad.append(f"repeated row {k}")
            continue
        seen.add(k)
        if k not in want:
            bad.append(f"row {k} not in R3-T12")
            continue
        w, rows = want[k]
        if rows != 5 or w["traces"] != 5:
            bad.append(f"{k}: {rows} rows from {int(w['traces'])} traces, not 5")
        for col, v in w.items():
            n += 1
            d = abs(float(r[col]) - v) / max(abs(v), 1e-6)
            worst = max(worst, d)
            if d > 1e-5:
                bad.append(f"{k} {col}: table {r[col]}, recomputed {v:.8g}")
    for k in set(want) - seen:
        bad.append(f"row {k} missing from R3-T12b")
    for b in bad[:30]:
        print("DIFFERENCE", b)
    print(f"{n} numbers and settings compared with R3-T12b ({len(want)} cells of five traces recomputed from R3-T12); largest relative difference "
          f"{worst:.2e}; {len(bad)} above tolerance or missing")
    return 1 if bad else 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--"))
    sys.exit(main(sys.argv[1], o.get("tag", "B")))
