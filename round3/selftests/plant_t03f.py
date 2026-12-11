"""Plant two errors in a copy of R3-T03f (self-test of verify_s31_smoothing_pairs.py), printing where and what kind of change, never the values:
a 0.1% relative error on the new-spike violating-window difference, and the stationary scenario's count of traces with fewer violating windows changed by 1.
  python plant_t03f.py <copy of R3-T03f csv>"""
import csv
import sys

p = sys.argv[1]
rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
cols = list(rows[0])
for r in rows:
    if r["scenario"] == "new_spike":
        r["viol_points"] = f"{float(r['viol_points']) * 1.001:.6g}"
        print("planted new_spike viol_points x 1.001")
    if r["scenario"] == "stationary":
        r["traces_fewer"] = str(int(r["traces_fewer"]) + 1 if int(r["traces_fewer"]) < 5 else int(r["traces_fewer"]) - 1)
        print("planted stationary traces_fewer changed by 1")
with open(p, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
