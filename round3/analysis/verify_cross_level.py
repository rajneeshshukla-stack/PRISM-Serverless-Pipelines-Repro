#!/usr/bin/env python3
"""Independent recomputation of <prefix>_cross_level.csv (cross_level_pairs.py) from the raw test files, importing neither that script nor
confirmatory.py. For every family's validation-selected run (role 'selected|<family>|<deadline>') of every test week: cost = cost_ext['central'],
violating windows = 100 x outcome[deadline]['violating_window_rate'], target met when that rate is at most the plan's target; per trace the mean over
its test weeks; level against base level paired by trace; 95% t intervals. Agreement: relative difference below 1e-5 (relative to max(1, |x|)),
counts exactly, and the same set of rows.
  python verify_cross_level.py <tables dir> <prefix> <factor> <base level>=<run dir> <level>=<run dir> [...]      exit 0 if equal"""
import csv
import glob
import json
import math
import os
import sys

from scipy.stats import t as T

TOL = 1e-5


def ci(x):
    n = len(x)
    m = sum(x) / n
    sd = math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1))
    h = T.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h


def traces(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    target = float(plan["target"])
    out = {}
    for s in sorted(int(x) for x in os.listdir(run) if x.isdigit()):
        for f in sorted(glob.glob(os.path.join(run, str(s), "test_*.json"))):
            for r in json.load(open(f, encoding="utf-8"))["runs"]:
                for role in r.get("roles") or []:
                    if not role.startswith("selected|"):
                        continue
                    _, fam, d = role.split("|")
                    rate = r["outcome"][d]["violating_window_rate"]
                    out.setdefault((fam, float(d)), {}).setdefault(s, []).append((r["cost_ext"]["central"], 100 * rate, rate <= target + 1e-12))
    return out


def main(tables, prefix, factor, base, levels):
    b_name, b_run = base
    B = traces(b_run)
    want = {}
    for name, run in levels:
        A = traces(run)
        for key, by_seed in A.items():
            if key not in B:
                continue
            seeds = sorted(set(by_seed) & set(B[key]))
            if len(seeds) < 2:
                continue
            mean = lambda w, i: sum(x[i] for x in w) / len(w)  # noqa: E731
            dc = [100 * (mean(by_seed[s], 0) / mean(B[key][s], 0) - 1) for s in seeds]
            dv = [mean(by_seed[s], 1) - mean(B[key][s], 1) for s in seeds]
            c, v = ci(dc), ci(dv)
            want[(name, f"{key[1]:g}", key[0])] = dict(traces=len(seeds), cost_change_pct=c[0], cost_lo=c[1], cost_hi=c[2], viol_change_points=v[0],
                                                     viol_lo=v[1], viol_hi=v[2], weeks_met=sum(sum(x[2] for x in by_seed[s]) for s in seeds),
                                                     weeks_met_base=sum(sum(x[2] for x in B[key][s]) for s in seeds),
                                                     weeks=sum(len(by_seed[s]) for s in seeds))
    got = {}
    for r in csv.DictReader(open(os.path.join(tables, f"{prefix}_cross_level.csv"), encoding="utf-8")):
        got[(r[factor], f"{float(r['deadline_s']):g}", r["family"])] = r
    bad = []
    if set(got) != set(want):
        bad.append(f"rows differ: table only {sorted(set(got) - set(want))[:6]}, recomputed only {sorted(set(want) - set(got))[:6]}")
    for k, w in want.items():
        g = got.get(k)
        if g is None:
            continue
        for c, v in w.items():
            x = float(g[c])
            if (isinstance(v, int) and int(round(x)) != v) or abs(x - v) > TOL * max(1.0, abs(v)):
                bad.append(f"{k} {c}: table {g[c]} recomputed {v}")
    print(f"{len(want)} rows recomputed; {len(bad)} differences")
    for b in bad[:40]:
        print("  " + b)
    return 0 if not bad else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[0], a[1], a[2], a[3].split("=", 1), [x.split("=", 1) for x in a[4:]]))
