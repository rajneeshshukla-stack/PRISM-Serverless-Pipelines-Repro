"""Second self-test of verify_recalibration.py on R3-T18A: six planted errors, at least one per table, printing where and what kind of change.
The first version (plant_t18a.py) looked for the small value in table d, which has none in [0.1, 1) points, and stopped after three errors.
  (a) a frontier cost +1 USD; (a) a 0.1% relative error on the smallest violating-window rate in [0.1, 1)% of the frontier table (the small value);
  (b) both_reach of one matched rate changed by 1; (c) PRISM's weeks met changed by 1;
  (d) a 1e-4 relative change of the trace-level violating-window difference with the smallest magnitude; (d) the reading of the pooled row replaced."""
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
    print("planted", name, {k: hit[k] for k in cols[:3]}, col, what)
    with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


num = lambda x: x not in ("", "nan")                                                      # noqa: E731
edit(f"{lab}a_recalibration_frontiers.csv", lambda R: [r for r in R if r["variant"] == "PRISM"][3], "cost", lambda x: f"{float(x) + 1:.6g}", "+1 USD")
edit(f"{lab}a_recalibration_frontiers.csv",
     lambda R: min((r for r in R if num(r["viol"]) and 0.1 <= abs(float(r["viol"])) < 1), key=lambda r: abs(float(r["viol"]))),
     "viol", lambda x: f"{float(x) * 1.001:.6g}", "x 1.001 (0.1% relative error on the smallest frontier rate in [0.1, 1)%)")
edit(f"{lab}b_recalibration_matched.csv", lambda R: [r for r in R if r["both_reach"] not in ("", "5")][0], "both_reach",
     lambda x: str(int(x) + 1) if int(x) < 5 else str(int(x) - 1), "changed by 1")
edit(f"{lab}c_recalibration_selected.csv", lambda R: R[0], "prism_weeks_met", lambda x: str(int(x) - 1) if int(x) > 0 else "1", "changed by 1")
edit(f"{lab}d_recalibration_operating_points.csv",
     lambda R: min((r for r in R if r["trace"] != "all" and num(r["viol_points"])), key=lambda r: abs(float(r["viol_points"]))),
     "viol_points", lambda x: f"{float(x) * 1.0001:.6g}", "x 1.0001 (1e-4 relative change of the smallest trace-level difference)")
edit(f"{lab}d_recalibration_operating_points.csv", lambda R: [r for r in R if r["trace"] == "all"][0], "reading",
     lambda x: "not resolved on the development traces" if x != "not resolved on the development traces" else "confirmed in closed loop", "reading replaced")
