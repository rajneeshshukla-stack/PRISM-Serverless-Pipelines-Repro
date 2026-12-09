#!/usr/bin/env python3
"""Independent recomputation of the primary and secondary comparisons from the raw test files (acceptance gates G7, G8).

Written separately from confirmatory.py and importing nothing from it: reads selection.json and test_<scenario>.json of every trace, finds each
family's selected run by its role, averages the four test weeks per trace, and computes the paired differences, 95% t intervals, TOST p values and
Holm adjustment with plain formulas. Compares every number with <prefix>_paired_primary.csv / _paired_secondary.csv / _paired_holm.csv; those files
carry six significant digits, so agreement means a relative difference below 1e-5.
  python verify_primary.py <run dir> <tables dir> [--prefix=R3-A]"""
import csv
import glob
import json
import math
import os
import sys

from scipy.stats import t as T

COMPS = [("C1'", "QuantProv-q90"), ("C2'", "Reactive"), ("C3'", "MemAdapt-q90"), ("S1", "PRISM+screen"), ("S2", "PredHead+S")]
LEVELS = ["central", "lower", "upper", "base"]


def per_trace(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    out = {}
    for d in sorted(x for x in os.listdir(run) if x.isdigit()):
        weeks = sorted(glob.glob(os.path.join(run, d, "test_*.json")))
        assert len(weeks) == len(plan["scenarios"]), (d, len(weeks))
        acc = {}
        for w in weeks:
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                for role in r["roles"]:
                    if role.startswith("selected|"):
                        _, fam, D = role.split("|")
                        k = (fam, float(D))
                        cost = {lv: (r["cost"] if lv == "base" else r["cost_ext"][lv]) for lv in LEVELS}
                        acc.setdefault(k, []).append((cost, 100.0 * r["outcome"][D]["violating_window_rate"]))
        for k, v in acc.items():
            assert len(v) == len(weeks), (d, k, len(v))
            out[(int(d),) + k] = ({lv: sum(c[lv] for c, _ in v) / len(v) for lv in LEVELS}, sum(x for _, x in v) / len(v))
    return plan, out


def tci(x):
    n = len(x)
    m = sum(x) / n
    sd = math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1))
    h = T.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h, sd / math.sqrt(n)


def p_zero(x):
    m, _, _, se = tci(x)
    return 1.0 if se == 0 and m == 0 else 0.0 if se == 0 else 2 * T.sf(abs(m / se), len(x) - 1)


def p_tost(x, margin):
    m, _, _, se = tci(x)
    if se == 0:
        return 0.0 if abs(m) < margin else 1.0
    return max(T.sf((m + margin) / se, len(x) - 1), T.cdf((m - margin) / se, len(x) - 1))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run_max = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run_max = max(run_max, (len(ps) - rank) * ps[i])
        adj[i] = min(run_max, 1.0)
    return adj


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    run, tables = sys.argv[1:3]
    pre = dict(a[2:].split("=", 1) for a in sys.argv[3:]).get("prefix", "R3-A")
    plan, X = per_trace(run)
    seeds = sorted({k[0] for k in X})
    mine = {}
    for D in [float(d) for d in plan["deadlines"]]:
        for cid, comp in COMPS:
            if (seeds[0], comp, D) not in X:
                continue
            for lv in LEVELS:
                dc = [100 * (X[(s, "PRISM", D)][0][lv] / X[(s, comp, D)][0][lv] - 1) for s in seeds]
                dv = [X[(s, "PRISM", D)][1] - X[(s, comp, D)][1] for s in seeds]
                (m, lo, hi, _), (v, vl, vh, _) = tci(dc), tci(dv)
                mine[(cid, D, lv)] = dict(cost_pct=m, cost_lo=lo, cost_hi=hi, viol_points=v, viol_lo=vl, viol_hi=vh, cost_p=p_zero(dc), viol_p=p_zero(dv),
                                          cost_equivalence_p=p_tost(dc, 2.0), viol_equivalence_p=p_tost(dv, 0.5))
    worst, n = 0.0, 0
    for name in ("paired_primary", "paired_secondary"):
        for r in read(os.path.join(tables, f"{pre}_{name}.csv")):
            k = (r["comparison"], float(r["deadline_s"]), r["cost_level"])
            for f, v in mine[k].items():
                a, b = float(r[f]), v
                d = abs(a - b) / max(1.0, abs(b))
                worst, n = max(worst, d), n + 1
                if d > 1e-5:
                    print("DIFFERENCE", k, f, a, b)
    prim = [k for k in mine if k[0].startswith("C") and k[2] == "central"]
    prim.sort(key=lambda k: ([float(d) for d in plan["deadlines"]].index(k[1]), [c for c, _ in COMPS].index(k[0])))
    H = read(os.path.join(tables, f"{pre}_paired_holm.csv"))
    for f in ("cost_p", "viol_p", "cost_equivalence_p", "viol_equivalence_p"):
        adj = dict(zip(prim, holm([mine[k][f] for k in prim])))
        for r in H:
            k = (r["comparison"], float(r["deadline_s"]), "central")
            d = abs(float(r[f + "_holm"]) - adj[k])
            worst, n = max(worst, d), n + 1
            if d > 1e-5:
                print("HOLM DIFFERENCE", k, f, r[f + "_holm"], adj[k])
    print(f"{len(seeds)} traces; {n} numbers compared with {pre}_*.csv; largest relative difference {worst:.2e}")
    sys.exit(0 if worst <= 1e-5 else 1)
