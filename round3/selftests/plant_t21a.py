"""Plant three errors in a copy of the R3-T21A tables (self-test of verify_sweep.py), as for R3-T21 plus a small relative error on a small value.
Prints where and what kind of change, never the values."""
import csv
import os
import sys

d = sys.argv[1]


def rows_of(name):
    with open(os.path.join(d, name), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return rows, list(rows[0].keys())


def edit(name, match, col, fn, what):
    rows, cols = rows_of(name)
    hit = [r for r in rows if all(r[k] == v for k, v in match.items())]
    assert len(hit) == 1, (name, match, len(hit))
    old = hit[0][col]
    hit[0][col] = fn(old)
    assert hit[0][col] != old
    print("planted", name, match, col, what)
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


edit("R3-T21A_means.csv", {"workload": "huawei", "deadline_s": "14.5", "method": "Static"}, "cost", lambda x: f"{float(x) + 1:.6g}", "+1 USD")
edit("R3-T21A_paired.csv", {"workload": "huawei", "deadline_s": "12", "comparator": "Scheduled"}, "base_weeks_met", lambda x: str(int(x) - 1 if int(x) > 0 else 1), "changed by 1")
rows, _ = rows_of("R3-T21A_paired.csv")
small = [r for r in rows if 0.1 <= abs(float(r["viol_points"])) < 1]
assert small, "no paired violating-window difference in [0.1, 1) points"
r = min(small, key=lambda r: abs(float(r["viol_points"])))
edit("R3-T21A_paired.csv", {"workload": "huawei", "deadline_s": r["deadline_s"], "comparator": r["comparator"]}, "viol_points",
     lambda x: f"{float(x) * 1.001:.6g}", "x 1.001 (0.1% relative error on the smallest such value in [0.1, 1) points)")
