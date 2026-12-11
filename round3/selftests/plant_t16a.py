"""Plant four errors in a copy of the R3-T16A tables (self-test of verify_sweep.py). Prints where and what kind of change, never the values,
so the tables are not read before their independent check. The fourth error is a small relative error on a small value: a 0.1% change of the
paired violating-window difference with the smallest magnitude in [0.1, 1) points (chosen by the code, not by reading the table)."""
import csv
import os
import sys

d = sys.argv[1]


def rows_of(name):
    with open(os.path.join(d, name), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return rows, list(rows[0].keys())


def write(name, rows, cols):
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def edit(name, match, col, fn, what):
    rows, cols = rows_of(name)
    hit = [r for r in rows if all(r[k] == v for k, v in match.items())]
    assert len(hit) == 1, (name, match, len(hit))
    old = hit[0][col]
    hit[0][col] = fn(old)
    assert hit[0][col] != old
    print("planted", name, match, col, what)
    write(name, rows, cols)


def swap(s):
    a = s.split(" ")
    i = next(i for i, t in enumerate(a) if "@" in t)
    p, m = a[i].split("@")
    a[i] = p + "@" + ("2048" if m == "1024" else "1024")
    return " ".join(a)


edit("R3-T16A_means.csv", {"startup_s": "8", "deadline_s": "14.5", "method": "QuantProv-q90"}, "cost", lambda x: f"{float(x) + 1:.6g}", "+1 USD")
edit("R3-T16A_means.csv", {"startup_s": "0.5", "deadline_s": "14.5", "method": "MemAdapt-q90"}, "selected", swap, "one selection's memory size swapped (1024 <-> 2048)")
edit("R3-T16A_paired.csv", {"startup_s": "6", "deadline_s": "14.5", "comparator": "QuantProv-q90"}, "base_weeks_met", lambda x: str(int(x) - 1), "-1")
rows, cols = rows_of("R3-T16A_paired.csv")
small = [r for r in rows if 0.1 <= abs(float(r["viol_points"])) < 1]
assert small, "no paired violating-window difference in [0.1, 1) points"
r = min(small, key=lambda r: abs(float(r["viol_points"])))
edit("R3-T16A_paired.csv", {"startup_s": r["startup_s"], "deadline_s": r["deadline_s"], "comparator": r["comparator"]}, "viol_points",
     lambda x: f"{float(x) * 1.001:.6g}", "x 1.001 (0.1% relative error on the smallest such value in [0.1, 1) points)")
