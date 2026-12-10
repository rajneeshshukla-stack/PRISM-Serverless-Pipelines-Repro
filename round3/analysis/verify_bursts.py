#!/usr/bin/env python3
"""Independent recomputation of the tables of bursts_study.py from the raw test files (imports neither it nor confirmatory.py).

  python round3/analysis/verify_bursts.py <tables dir> <label> <run dir> [<run dir> ...]
<label>a_bursts_means.csv: per workload, scenario, deadline and tuned method, the mean over traces of the test week's cost (central billing) and
violating-window rate with 95% t intervals, and the weeks meeting the target. <label>b_bursts_paired.csv: per workload, scenario and deadline, PRISM
against every other method and each smoothed rule against its unsmoothed twin: mean of per-trace percentage cost differences and of differences in
violating windows, 95% t intervals, and the traces with fewer violating windows. Every row must exist in both directions; strings and counts must
match exactly, other numbers within a relative 1e-5 (six significant digits); a key that appears twice in a table counts as an error. Exit 0 only if all agree."""
import csv
import glob
import json
import math
import os
import sys

from scipy.stats import t as student

TOL = 1e-5
TWINS = [("PRISM", "PRISM, no smoothing"), ("QuantProv-q90", "QuantProv-q90, no smoothing"), ("PredHead+S", "PredHead")]


def key(d):
    return f"{float(d):g}"


def tci(x):
    n = len(x)
    m = sum(x) / n
    if n < 2:
        return m, float("nan"), float("nan")
    h = student.ppf(0.975, n - 1) * math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) / math.sqrt(n)
    return m, m - h, m + h


def num(a, b):
    a, b = (float("nan") if x in ("", None) else float(x) for x in (a, b))
    if math.isnan(a) and math.isnan(b):
        return 0.0
    if math.isnan(a) or math.isnan(b):
        return math.inf
    return abs(a - b) / max(1.0, abs(b))


def recompute(runs):
    A, B = {}, {}
    for run in runs:
        plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
        src, target = plan["source"]["base"], float(plan["target"])
        obs = {}                                                  # (scenario, name, deadline) -> {seed: (cost, viol %, met)}
        names = set()
        for sd in sorted((x for x in os.listdir(run) if x.isdigit()), key=int):
            for w in sorted(glob.glob(os.path.join(run, sd, "test_*.json"))):
                J = json.load(open(w, encoding="utf-8"))
                sc = J["scenario"]
                for r in J["runs"]:
                    for role in r["roles"]:
                        p = role.split("|")
                        if p[0] != "selected":
                            continue
                        d = key(p[2])
                        rate = r["outcome"][d]["violating_window_rate"]
                        obs.setdefault((sc, p[1], d), {})[int(sd)] = (r["cost_ext"]["central"], 100 * rate, rate <= target + 1e-12)
                        names.add(p[1])
        for (sc, name, d), v in obs.items():
            seeds = sorted(v)
            (c, cl, ch), (vv, vl, vh) = tci([v[s][0] for s in seeds]), tci([v[s][1] for s in seeds])
            A[(src, sc, d, name)] = dict(traces=len(seeds), cost=c, cost_lo=cl, cost_hi=ch, violating_pct=vv, viol_lo=vl, viol_hi=vh,
                                         weeks_met=sum(v[s][2] for s in seeds))
        pairs = [(f"PRISM vs {n}", "PRISM", n) for n in sorted(names) if n != "PRISM"] + [(f"{a} vs {b}", a, b) for a, b in TWINS if a in names and b in names]
        for sc in plan["scenarios"]:
            for lab2, a, b in pairs:
                for d in sorted({k[2] for k in obs if k[0] == sc}, key=float):
                    x, y = obs.get((sc, a, d), {}), obs.get((sc, b, d), {})
                    if len(x) < 2 or sorted(x) != sorted(y):
                        continue
                    seeds = sorted(x)
                    dc = [100 * (x[s][0] / y[s][0] - 1) for s in seeds]
                    dv = [x[s][1] - y[s][1] for s in seeds]
                    (c, cl, ch), (vv, vl, vh) = tci(dc), tci(dv)
                    B[(src, sc, d, lab2)] = dict(traces=len(seeds), cost_pct=c, cost_lo=cl, cost_hi=ch, viol_points=vv, viol_lo=vl, viol_hi=vh,
                                                 traces_fewer=sum(z < -1e-9 for z in dv))
    return A, B


def main(tables, lab, runs):
    A, B = recompute(runs)
    bad, worst, n = 0, 0.0, 0
    for name, want, kcols in ((f"{lab}a_bursts_means.csv", A, ("workload", "scenario", "deadline_s", "method")),
                              (f"{lab}b_bursts_paired.csv", B, ("workload", "scenario", "deadline_s", "comparison"))):
        seen = set()
        for r in csv.DictReader(open(os.path.join(tables, name), encoding="utf-8")):
            k = (r[kcols[0]], r[kcols[1]], key(r[kcols[2]]), r[kcols[3]])
            if k in seen:
                bad += 1
                print("DUPLICATE row in table", name, k)
            seen.add(k)
            if k not in want:
                bad += 1
                print("MISSING in recomputation", name, k)
                continue
            for col, w in want[k].items():
                n += 1
                if col in ("traces", "weeks_met", "traces_fewer"):
                    ok = str(r[col]) == str(w)
                else:
                    d = num(r[col], w)
                    if math.isfinite(d):
                        worst = max(worst, d)
                    ok = d <= TOL
                if not ok:
                    bad += 1
                    print("DIFFERENCE", name, k, col, r[col], w)
        for k in set(want) - seen:
            bad += 1
            print("MISSING in table", name, k)
    print(f"{n} numbers compared with {lab}a_bursts_means.csv and {lab}b_bursts_paired.csv ({len(A)} and {len(B)} rows recomputed); largest relative difference "
          f"{worst:.2e}; {bad} above tolerance or missing")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
