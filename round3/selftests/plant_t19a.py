"""Plant four errors in a copy of the R3-T19A tables (self-test of verify_bursts.py), printing where and what kind of change, never the values:
(a) one method's violating windows +0.05 points and one method's cost +1 USD; (b) one comparison's traces with fewer violating windows changed by 1, and a
0.1% relative error on the paired violating-window difference with the smallest magnitude in [0.1, 1) points (chosen by the code)."""
import csv
import os
import sys

d, lab = sys.argv[1], sys.argv[2]


def rows_of(name):
    with open(os.path.join(d, name), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return rows, list(rows[0].keys())


def edit(name, pick, col, fn, what):
    rows, cols = rows_of(name)
    hit = pick(rows)
    old = hit[col]
    hit[col] = fn(old)
    assert hit[col] != old
    print("planted", name, {k: hit[k] for k in cols[:4]}, col, what)
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


A, B = f"{lab}a_bursts_means.csv", f"{lab}b_bursts_paired.csv"
edit(A, lambda R: [r for r in R if r["method"] == "QuantProv-q90" and r["scenario"] == "after_60"][0], "violating_pct",
     lambda x: f"{float(x) + 0.05:.6g}", "+0.05 points")
edit(A, lambda R: [r for r in R if r["method"] == "Reactive" and r["scenario"] == "irregular"][0], "cost", lambda x: f"{float(x) + 1:.6g}", "+1 USD")
edit(B, lambda R: [r for r in R if r["comparison"] == "PRISM vs PredHead" and r["scenario"] == "after_120"][0], "traces_fewer",
     lambda x: str(int(x) + 1) if int(x) < 5 else str(int(x) - 1), "changed by 1")
edit(B, lambda R: min((r for r in R if 0.1 <= abs(float(r["viol_points"])) < 1), key=lambda r: abs(float(r["viol_points"]))), "viol_points",
     lambda x: f"{float(x) * 1.001:.6g}", "x 1.001 (0.1% relative error on the smallest paired difference in [0.1, 1) points)")
