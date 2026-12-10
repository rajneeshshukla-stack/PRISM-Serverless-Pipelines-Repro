#!/usr/bin/env python3
"""Independent recomputation of the tables of recalibration_study.py from the raw test files (imports neither it nor confirmatory.py).

  python round3/analysis/verify_recalibration.py <run dir> <tables dir> <label>
<label>a: per variant, deadline and risk budget, the mean over traces of each trace's mean cost (central billing) and violating-window rate over
its test weeks, and the standard deviation of the rate over traces.
<label>b: per deadline and fixed rate, each variant's frontier cost at that rate per trace (rates kept as whole numbers of violating windows;
undominated points, cost strictly falling as the rate rises; linear between neighbours; none below the lowest rate; the cheapest point's cost at
or above its rate) and, where both variants reach the rate on at least 4 traces, the mean of per-trace percentage differences (recalibrated minus
not) with a 95% t interval.
<label>c: the two tuned selections, PRISM against PRISM without recalibration: estimates, intervals, counts and the compliance reading (bootstrap
intervals and p values are not recomputed).
<label>d (checked when the file exists; rule (5a) of round3/protocol/reading_rules_cycle3.md): per deadline and trace, PRISM's selected risk budget (read
here from the selected runs of the test files, not from selection.json), whether it lies in the frontier grid, both variants' frontier cost and rate at
that budget and their differences; per deadline, means over the traces in the grid with 95% t intervals and the reading of rule (5a).
Strings and counts must match exactly; other numbers within a relative 1e-5 (the tables keep six significant digits). Exit 0 only if all agree."""
import csv
import glob
import json
import math
import os
import sys
from fractions import Fraction

from scipy.stats import t as student

WINDOWS, TOL, MARGIN = 672, 1e-5, 0.5
RATES = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0]
VARIANT = {None: "PRISM", "norecal": "PRISM, no recalibration"}


def key(d):
    return f"{float(d):g}"


def count(r, d):
    x = r["outcome"][d]["violating_window_rate"] * WINDOWS
    assert abs(x - round(x)) < 1e-6, (r["run"], d, x)
    return round(x)


def load(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    target = float(plan["target"])
    front, sel, selp = {}, {}, {}
    for sd in sorted((x for x in os.listdir(run) if x.isdigit()), key=int):
        for w in sorted(glob.glob(os.path.join(run, sd, "test_*.json"))):
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                if "frontier" in r["roles"] and r["family"] == "PRISM" and r.get("tag") in VARIANT:
                    d = key(r["deadline"])
                    front.setdefault((VARIANT[r.get("tag")], d, r["param"], int(sd)), []).append((count(r, d), r["cost_ext"]["central"]))
                for role in r["roles"]:
                    p = role.split("|")
                    if p[0] == "selected" and p[1] in VARIANT.values():
                        d = key(p[2])
                        n = count(r, d)
                        sel.setdefault((p[1], d, int(sd)), []).append((n, r["cost_ext"]["central"], r["outcome"][d]["violating_window_rate"] <= target + 1e-12))
                        if p[1] == "PRISM":
                            assert selp.setdefault((d, int(sd)), r["param"]) == r["param"], (sd, d)
    return plan, front, sel, selp


def rule_5a(cost_lo, cost_hi, viol_lo, viol_hi):
    """Rule (5a): the submitted direction is fewer violating windows (interval below 0) at a higher cost (interval above 0) with recalibration."""
    if viol_lo > 0 or cost_hi < 0:
        return "contradicted in closed loop"
    if viol_hi < 0 and cost_lo > 0:
        return "confirmed in closed loop"
    return "not resolved on the development traces"


def tci(x):
    n = len(x)
    m = sum(x) / n
    if n < 2:
        return m, float("nan"), float("nan")
    h = student.ppf(0.975, n - 1) * math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) / math.sqrt(n)
    return m, m - h, m + h


def sd(x):
    n = len(x)
    m = sum(x) / n
    return math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) if n > 1 else float("nan")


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


def num(a, b):
    a, b = (float("nan") if x in ("", None) else float(x) for x in (a, b))
    if math.isnan(a) and math.isnan(b):
        return 0.0
    if math.isnan(a) or math.isnan(b):
        return math.inf
    return abs(a - b) / max(1.0, abs(b))


def main(run, tables, lab):
    plan, front, sel, selp = load(run)
    rd = lambda n: list(csv.DictReader(open(os.path.join(tables, f"{lab}{n}.csv"), encoding="utf-8")))  # noqa: E731
    bad, worst, n = 0, 0.0, 0

    def cmp(where, col, got, want, exact=False):
        nonlocal bad, worst, n
        n += 1
        if exact:
            ok = str(got) == str(want)
        else:
            d = num(got, want)
            if math.isfinite(d):
                worst = max(worst, d)
            ok = d <= TOL
        if not ok:
            bad += 1
            print("DIFFERENCE", where, col, got, want)

    # per trace: exact mean rate (percent) and mean cost over its test weeks
    pt = {k: (Fraction(100 * sum(c for c, _ in v), len(v) * WINDOWS), sum(x for _, x in v) / len(v)) for k, v in front.items()}
    # a: frontier means
    groups = {}
    for (var, d, eps, s), (v, c) in pt.items():
        groups.setdefault((var, d, eps), []).append((s, float(v), c))
    seen = set()
    for r in rd("a_recalibration_frontiers"):
        k = (r["variant"], key(r["deadline"]), float(r["eps"]))
        seen.add(k)
        g = groups.get(k)
        if g is None:
            bad += 1
            print("MISSING in recomputation", k)
            continue
        cmp(("a",) + k, "traces", r["traces"], len(g), exact=True)
        cmp(("a",) + k, "cost", r["cost"], sum(c for _, _, c in g) / len(g))
        cmp(("a",) + k, "viol", r["viol"], sum(v for _, v, _ in g) / len(g))
        cmp(("a",) + k, "viol_sd", r["viol_sd"], sd([v for _, v, _ in g]))
    for k in set(groups) - seen:
        bad += 1
        print("MISSING in table a", k)
    # b: matched rates
    env = {}
    for (var, d, eps, s), (v, c) in pt.items():
        env.setdefault((var, d, s), []).append((v, c))
    env = {k: frontier(v) for k, v in env.items()}
    ds = sorted({k[1] for k in env}, key=float)
    rows_b = {(key(r["deadline_s"]), float(r["target_viol_pct"])): r for r in rd("b_recalibration_matched")}
    for d in ds:
        seeds = sorted({k[2] for k in env if k[1] == d})
        for v in RATES:
            r = rows_b.get((d, v))
            if r is None:
                bad += 1
                print("MISSING in table b", (d, v))
                continue
            q = [(cost_at(env[("PRISM", d, s)], Fraction(v).limit_denominator(1000)), cost_at(env[("PRISM, no recalibration", d, s)], Fraction(v).limit_denominator(1000)))
                 for s in seeds]
            ok = [(a, b) for a, b in q if a is not None and b is not None]
            cmp(("b", d, v), "traces", r["traces"], len(seeds), exact=True)
            cmp(("b", d, v), "both_reach", r["both_reach"], len(ok), exact=True)
            if len(ok) >= 4:
                m, lo, hi = tci([100 * (a / b - 1) for a, b in ok])
                for col, want in (("recalibrated_minus_not_pct", m), ("lo", lo), ("hi", hi), ("recalibrated_cost", sum(a for a, _ in ok) / len(ok)),
                                  ("not_recalibrated_cost", sum(b for _, b in ok) / len(ok))):
                    cmp(("b", d, v), col, r[col], want)
            else:
                for col in ("recalibrated_minus_not_pct", "lo", "hi", "recalibrated_cost", "not_recalibrated_cost"):
                    cmp(("b", d, v), col, r.get(col, ""), float("nan"))
    # c: the tuned selections
    for r in rd("c_recalibration_selected"):
        d = key(r["deadline_s"])
        seeds = sorted({s for (name, dd, s) in sel if dd == d and name == "PRISM"})
        A = {s: sel[("PRISM", d, s)] for s in seeds}
        B = {s: sel[("PRISM, no recalibration", d, s)] for s in seeds}
        cost = lambda o: sum(c for _, c, _ in o) / len(o)  # noqa: E731
        viol = lambda o: float(Fraction(100 * sum(n_ for n_, _, _ in o), len(o) * WINDOWS))  # noqa: E731
        dc = [100 * (cost(A[s]) / cost(B[s]) - 1) for s in seeds]
        dv = [viol(A[s]) - viol(B[s]) for s in seeds]
        (mc, lo, hi), (mv, vl, vh) = tci(dc), tci(dv)
        want = dict(traces=len(seeds), prism_cost=sum(cost(A[s]) for s in seeds) / len(seeds), comparator_cost=sum(cost(B[s]) for s in seeds) / len(seeds),
                    cost_pct=mc, cost_lo=lo, cost_hi=hi, prism_viol=sum(viol(A[s]) for s in seeds) / len(seeds),
                    comparator_viol=sum(viol(B[s]) for s in seeds) / len(seeds), viol_points=mv, viol_lo=vl, viol_hi=vh)
        want["cost_pct_of_means"] = 100 * (want["prism_cost"] / want["comparator_cost"] - 1)
        for col, w in want.items():
            cmp(("c", d), col, r[col], w, exact=(col == "traces"))
        counts = dict(traces_cheaper=sum(x < 0 for x in dc), traces_costlier=sum(x > 0 for x in dc), traces_fewer=sum(x < -1e-9 for x in dv),
                      traces_more=sum(x > 1e-9 for x in dv), prism_weeks_met=sum(m for s in seeds for _, _, m in A[s]),
                      comparator_weeks_met=sum(m for s in seeds for _, _, m in B[s]), weeks=sum(len(A[s]) for s in seeds))
        for col, w in counts.items():
            cmp(("c", d), col, r[col], w, exact=True)
        similar = vl > -MARGIN and vh < MARGIN
        cmp(("c", d), "reading", r["reading"], "similar compliance: costs can be compared" if similar else "similar compliance not shown: cost-compliance trade-off", exact=True)
    # d: rule (5a), operating points at PRISM's selected risk budget (only when the table exists)
    checked_d = os.path.exists(os.path.join(tables, f"{lab}d_recalibration_operating_points.csv"))
    if checked_d:
        got = {(key(r["deadline_s"]), r["trace"]): r for r in rd("d_recalibration_operating_points")}
        expected = set()
        for d in sorted({k[0] for k in selp}, key=float):
            grid = sorted({eps for (var, dd, eps, s) in pt if var == "PRISM" and dd == d})
            per, out = [], 0
            for s in sorted({k[1] for k in selp if k[0] == d}):
                expected.add((d, str(s)))
                eps = selp[(d, s)]
                g = next((e for e in grid if abs(eps - e) < 1e-12), None)
                r = got.get((d, str(s)))
                if r is None:
                    bad += 1
                    print("MISSING in table d", (d, s))
                    continue
                cmp(("d", d, s), "selected_eps", r["selected_eps"], eps)
                cmp(("d", d, s), "in_grid", r["in_grid"], str(g is not None), exact=True)
                if g is None:
                    out += 1
                    continue
                (va, ca), (vb, cb) = pt[("PRISM", d, g, s)], pt[("PRISM, no recalibration", d, g, s)]
                w = dict(prism_cost=ca, norecal_cost=cb, cost_pct=100 * (ca / cb - 1), prism_viol=float(va), norecal_viol=float(vb), viol_points=float(va - vb))
                for col, x in w.items():
                    cmp(("d", d, s), col, r[col], x)
                per.append(w)
            if len(per) >= 2:
                expected.add((d, "all"))
                r = got.get((d, "all"))
                if r is None:
                    bad += 1
                    print("MISSING in table d", (d, "all"))
                    continue
                (c, cl, ch), (v, vl, vh) = tci([w["cost_pct"] for w in per]), tci([w["viol_points"] for w in per])
                cmp(("d", d, "all"), "traces", r["traces"], len(per), exact=True)
                cmp(("d", d, "all"), "left_out", r["left_out"], out, exact=True)
                for col, x in (("prism_cost", sum(w["prism_cost"] for w in per) / len(per)), ("norecal_cost", sum(w["norecal_cost"] for w in per) / len(per)),
                               ("cost_pct", c), ("cost_lo", cl), ("cost_hi", ch), ("prism_viol", sum(w["prism_viol"] for w in per) / len(per)),
                               ("norecal_viol", sum(w["norecal_viol"] for w in per) / len(per)), ("viol_points", v), ("viol_lo", vl), ("viol_hi", vh)):
                    cmp(("d", d, "all"), col, r[col], x)
                cmp(("d", d, "all"), "reading", r["reading"], rule_5a(cl, ch, vl, vh), exact=True)
        for k in set(got) - expected:
            bad += 1
            print("ROW NOT EXPECTED in table d", k)
    print(f"{n} numbers and settings compared with {lab}a_recalibration_frontiers.csv, {lab}b_recalibration_matched.csv and {lab}c_recalibration_selected.csv"
          + (f" and {lab}d_recalibration_operating_points.csv" if checked_d else "") + "; "
          f"largest relative difference {worst:.2e}; {bad} above tolerance or missing (not recomputed: bootstrap intervals, p values, labels other than the reading)")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
