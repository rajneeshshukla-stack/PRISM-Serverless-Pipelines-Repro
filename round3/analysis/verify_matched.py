#!/usr/bin/env python3
"""Independent recomputation of the costs at matched compliance (PROTOCOL_v3, section 7) and of the frontier means from the raw test files.

Written after deviation D-1 (round3/protocol/DEVIATIONS_v3.md) to check <prefix>_matched_at_prism_rate.csv, <prefix>_matched_fixed_targets.csv and
<prefix>_test_frontier_means.csv; it imports nothing from confirmatory.py. Violating rates are kept as whole numbers of violating windows over a
trace's test weeks (672 windows a week), so two settings with the same number of violating windows have the same rate by construction. Per trace,
deadline and family, the undominated points (cost strictly falling as the rate rises) form the frontier; between neighbouring points the cost is
linear in the rate; below the lowest rate there is none; at or above the cheapest point's rate its cost applies. A comparison is made only where
both families reach the rate on at least 80% of traces; mean of per-trace percentage differences with a 95% t interval; labels as section 6
(difference against 0, equivalence within +-2%). The tables carry six significant digits, so agreement means a relative difference below 1e-5.
  python verify_matched.py <run dir> <tables dir> [--prefix=R3-A1]"""
import csv
import glob
import json
import math
import os
import sys
from fractions import Fraction

from scipy.stats import t as student

LEVELS = ["central", "lower", "upper", "base"]
TARGETS = [0.25, 0.5, 1.0, 1.5, 2.0]
WINDOWS = 672


def key(d):
    return f"{float(d):g}"


def level_cost(r, lv):
    return r["cost"] if lv == "base" else r["cost_ext"][lv]


def count(r, d):
    x = r["outcome"][d]["violating_window_rate"] * WINDOWS
    assert abs(x - round(x)) < 1e-6, (r["run"], d, x)
    return round(x)


def load(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    ds = [key(d) for d in plan["deadlines"]]
    front, sel, weeks = {}, {}, {}
    for sd in sorted((x for x in os.listdir(run) if x.isdigit()), key=int):
        files = sorted(glob.glob(os.path.join(run, sd, "test_*.json")))
        weeks[int(sd)] = len(files)
        for w in files:
            with open(w, encoding="utf-8") as fh:
                runs = json.load(fh)["runs"]
            for r in runs:
                for role in r["roles"]:
                    p = role.split("|")
                    if p[0] == "frontier":
                        for d in ([key(r["deadline"])] if r.get("deadline") is not None else [x for x in ds if x in r["outcome"]]):
                            front.setdefault((r["family"], d, int(sd)), {}).setdefault((r["mem"], r["param"]), []).append(
                                (count(r, d), {lv: level_cost(r, lv) for lv in LEVELS}))
                    elif p[0] == "selected" and p[1] == "PRISM":
                        d = key(p[2])
                        sel.setdefault((d, int(sd)), []).append((count(r, d), {lv: level_cost(r, lv) for lv in LEVELS}))
            del runs
    return plan, ds, front, sel, weeks


def point(obs, lv):
    """(exact rate in percent, mean cost) of one setting over a trace's test weeks."""
    n = len(obs)
    return Fraction(100 * sum(c for c, _ in obs), n * WINDOWS), sum(x[lv] for _, x in obs) / n


def frontier(points):
    out, best = [], math.inf
    for v, c in sorted(points):
        if c < best - 1e-9:
            out.append((v, c))
            best = c
    return out


def cost_at(env, v):
    if v < env[0][0]:
        return None
    for (v0, c0), (v1, c1) in zip(env, env[1:]):
        if v <= v1:
            return c0 + (c1 - c0) * float((v - v0) / (v1 - v0))
    return env[-1][1]


def tci(x):
    n = len(x)
    m = sum(x) / n
    h = student.ppf(0.975, n - 1) * math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) / math.sqrt(n)
    return m, m - h, m + h


def label(lo, hi):
    d = "PRISM costlier" if lo > 0 else "PRISM cheaper" if hi < 0 else "no difference shown"
    return d + ("; equivalent within 2%" if lo > -2.0 and hi < 2.0 else "; equivalence not shown")


def read(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    run, tables = sys.argv[1:3]
    pre = dict(a[2:].split("=", 1) for a in sys.argv[3:]).get("prefix", "R3-A1")
    plan, ds, front, sel, weeks = load(run)
    seeds = sorted(weeks)
    assert all(n == len(plan["scenarios"]) for n in weeks.values()), weeks
    fams = sorted({f for f, _, _ in front if f != "PRISM"})
    own, fixed = {}, {}
    for lv in LEVELS:
        env = {k: frontier([point(obs, lv) for obs in pts.values()]) for k, pts in front.items()}
        for d in ds:
            for f in fams:
                for v in TARGETS:
                    q = [(cost_at(env[("PRISM", d, s)], Fraction(v)), cost_at(env[(f, d, s)], Fraction(v))) for s in seeds]
                    both = [(a, b) for a, b in q if a is not None and b is not None]
                    r = dict(prism_reaches=sum(a is not None for a, _ in q), comparator_reaches=sum(b is not None for _, b in q), common_support=len(both))
                    if len(both) >= 0.8 * len(seeds):
                        m, lo, hi = tci([100 * (a / b - 1) for a, b in both])
                        r.update(prism_minus_comparator_pct=m, lo=lo, hi=hi, prism_cost=sum(a for a, _ in both) / len(both),
                                 comparator_cost=sum(b for _, b in both) / len(both), reading=label(lo, hi))
                    else:
                        r["reading"] = "no common operating region on at least 80% of traces: not compared"
                    fixed[(d, f, v, lv)] = r
                got = []
                for s in seeds:
                    v, a = point(sel[(d, s)], lv)
                    got.append((a, cost_at(env[(f, d, s)], v), v))
                ok = [(a, b) for a, b, _ in got if b is not None]
                r = dict(comparator_reaches_prism_rate=len(ok), prism_viol_pct=float(sum(v for _, _, v in got) / len(got)))
                if len(ok) >= 0.8 * len(seeds):
                    m, lo, hi = tci([100 * (a / b - 1) for a, b in ok])
                    r.update(prism_minus_comparator_pct=m, lo=lo, hi=hi, reading=label(lo, hi))
                else:
                    r["reading"] = "comparator's grid does not reach PRISM's rate on at least 80% of traces: not compared"
                own[(d, f, lv)] = r
    worst, n, labels, bad = 0.0, 0, 0, 0

    def cmp(tag, k, row, mine):
        global worst, n, labels, bad
        for f, v in mine.items():
            if isinstance(v, str):
                labels += 1
                if row[f] != v:
                    bad += 1
                    print("LABEL", tag, k, f, row[f], "|", v)
                continue
            if row[f] == "":
                bad += 1
                print("MISSING", tag, k, f)
                continue
            e = abs(float(row[f]) - v) / max(1.0, abs(v))
            worst, n = max(worst, e), n + 1
            if e > 1e-5:
                print("DIFF", tag, k, f, row[f], v)

    R = read(os.path.join(tables, f"{pre}_matched_at_prism_rate.csv"))
    assert len(R) == len(own), (len(R), len(own))
    for row in R:
        k = (key(row["deadline_s"]), row["comparator"], row["cost_level"])
        assert int(row["traces"]) == len(seeds)
        cmp("own", k, row, own[k])
    R = read(os.path.join(tables, f"{pre}_matched_fixed_targets.csv"))
    assert len(R) == len(fixed), (len(R), len(fixed))
    for row in R:
        k = (key(row["deadline_s"]), row["comparator"], float(row["target_viol_pct"]), row["cost_level"])
        cmp("fixed", k, row, fixed[k])
    M = {}
    for (f, d, s), pts in front.items():
        for (mem, prm), obs in pts.items():
            v, c = point(obs, "central")
            M.setdefault((f, "" if mem is None else str(mem), float(prm), d), []).append((c, float(v)))
    means = 0
    for row in read(os.path.join(tables, f"{pre}_test_frontier_means.csv")):
        mem = row["mem"].split(".")[0] if row["mem"] else ""
        k = (row["family"], mem, float(row["param"]), key(row["deadline"]))
        xs = M[k]
        cmp("means", k, row, dict(traces=len(xs), cost=sum(c for c, _ in xs) / len(xs), viol=sum(v for _, v in xs) / len(xs)))
        means += 1
    print(f"{len(seeds)} traces; {n} numbers ({len(own)} rows at PRISM's rate, {len(fixed)} at fixed rates, {means} frontier means) compared with "
          f"{pre}_*.csv; largest relative difference {worst:.2e}; {labels} labels compared, {bad} differ")
    sys.exit(0 if worst <= 1e-5 and bad == 0 else 1)
