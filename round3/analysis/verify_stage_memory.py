#!/usr/bin/env python3
"""Independent recomputation of R3-T13c from R3-T13b, a check of the two arms' sizes against R3-T13a, and a comparison of the shared arm with
the stored MemAdapt-q90 runs (imports neither stage_memory.py nor confirmatory.py).

  python round3/analysis/verify_stage_memory.py <tables dir> <run dir of dev_B>
1. R3-T13c_stage_memory_summary.csv from R3-T13b_stage_memory_runs.csv: per deadline, per-trace means over the test weeks of each arm, their means,
   and the mean of per-trace differences (size per stage minus shared; cost in %, violating windows in points) with 95% t intervals. Inputs keep
   six significant digits: numbers within a relative 1e-4, percentage cost differences within 2e-3 percentage points.
2. The arms' sizes follow the stated rule in R3-T13a: shared = the smallest size held by all four stages whose warm miss probability is at most
   0.5% at that deadline; per stage = among assignments with at most 0.5%, the lowest GB-s per record (ties by warm miss probability).
3. Reported, not required: where the shared arm's tuned scale equals dev_B's MemAdapt-q90 selection (same rule, same size), the share of test weeks
   whose violating windows agree (relative 1e-5, the table's six significant digits) and the largest relative cost difference (the stage study bills with its own implementation of the
   extended model).
Exit 0 only if 1 and 2 hold."""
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


def main(tables, devb):
    rd = lambda n: list(csv.DictReader(open(os.path.join(tables, n), encoding="utf-8")))  # noqa: E731
    A, B, C = rd("R3-T13a_stage_memory_assignments.csv"), rd("R3-T13b_stage_memory_runs.csv"), rd("R3-T13c_stage_memory_summary.csv")
    bad, n, worst, worst_abs = 0, 0, 0.0, 0.0

    def cmp(where, col, got, want, abs_tol=None, exact=False):
        nonlocal bad, n, worst, worst_abs
        n += 1
        if exact:
            ok = str(got) == str(want)
        else:
            g, w = float(got), float(want)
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
    per = {}
    for r in B:
        per.setdefault((float(r["deadline_s"]), r["arm"], int(r["seed"])), []).append(r)
    for r in C:
        D = float(r["deadline_s"])
        seeds = sorted({k[2] for k in per if k[0] == D})
        m = {(arm, s): (sum(float(x["cost"]) for x in per[(D, arm, s)]) / len(per[(D, arm, s)]),
                        sum(float(x["violating_pct"]) for x in per[(D, arm, s)]) / len(per[(D, arm, s)]), per[(D, arm, s)][0]["assignment"])
             for arm in ("size per stage", "shared size") for s in seeds}
        dc = [100 * (m[("size per stage", s)][0] / m[("shared size", s)][0] - 1) for s in seeds]
        dv = [m[("size per stage", s)][1] - m[("shared size", s)][1] for s in seeds]
        (c, cl, ch), (v, vl, vh) = tci(dc), tci(dv)
        cmp(D, "per_stage", r["per_stage"], m[("size per stage", seeds[0])][2], exact=True)
        cmp(D, "shared", r["shared"], m[("shared size", seeds[0])][2], exact=True)
        for col, w in (("cost_per_stage", sum(m[("size per stage", s)][0] for s in seeds) / len(seeds)), ("cost_shared", sum(m[("shared size", s)][0] for s in seeds) / len(seeds)),
                       ("violating_per_stage", sum(m[("size per stage", s)][1] for s in seeds) / len(seeds)), ("violating_shared", sum(m[("shared size", s)][1] for s in seeds) / len(seeds)),
                       ("points", v), ("points_lo", vl), ("points_hi", vh)):
            cmp(D, col, r[col], w)
        for col, w in (("cost_pct", c), ("cost_lo", cl), ("cost_hi", ch)):
            cmp(D, col, r[col], w, abs_tol=2e-3)
        # 2. the sizes follow the rule
        col = "warm_miss_14_5" if D == 14.5 else "warm_miss_12"
        shared = next(a["assignment"] for a in sorted((a for a in A if len(set(a["assignment"].split(" / "))) == 1), key=lambda a: int(a["assignment"].split(" / ")[0]))
                      if float(a[col]) <= 0.005)
        ok = sorted((a for a in A if float(a[col]) <= 0.005), key=lambda a: (float(a["gbs_per_record"]), float(a[col])))
        cmp(D, "shared size by the rule", r["shared"], shared, exact=True)
        cmp(D, "size per stage by the rule", r["per_stage"], ok[0]["assignment"], exact=True)
    # 3. shared arm against the stored MemAdapt-q90 runs (reported)
    same = total = 0
    worst_cost = 0.0
    for r in B:
        if r["arm"] != "shared size":
            continue
        D, sd = float(r["deadline_s"]), r["seed"]
        sel = next(x for x in json.load(open(os.path.join(devb, sd, "selection.json"), encoding="utf-8"))["selections"] if x["family"] == "MemAdapt-q90" and float(x["deadline"]) == D)
        if abs(float(sel["param"]) - float(r["scale"])) > 1e-9 or int(sel["mem"]) != int(r["assignment"].split(" / ")[0]):
            continue
        J = json.load(open(os.path.join(devb, sd, f"test_{r['scenario']}.json"), encoding="utf-8"))
        st = next(x for x in J["runs"] if f"selected|MemAdapt-q90|{D:g}" in x["roles"])
        total += 1
        w = 100 * st["outcome"][f"{D:g}"]["violating_window_rate"]
        same += abs(float(r["violating_pct"]) - w) <= 1e-5 * max(1.0, abs(w))   # R3-T13b keeps six significant digits
        worst_cost = max(worst_cost, abs(float(r["cost"]) / st["cost_ext"]["central"] - 1))
    print(f"{n} numbers and settings compared with R3-T13c and the rule of R3-T13a; largest absolute difference {worst_abs:.2e} over the columns checked to an "
          f"absolute tolerance; largest relative difference {worst:.2e}; {bad} above tolerance or missing")
    print(f"shared arm against dev_B's MemAdapt-q90 where the tuned scale agrees: {same} of {total} test weeks with the same violating windows; "
          f"largest relative cost difference {worst_cost:.2e} (reported, not required)")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
