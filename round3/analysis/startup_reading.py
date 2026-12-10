#!/usr/bin/env python3
"""Applies the start-up reading rules (1)-(4) mechanically to a start-up sweep summarised by summarise_sweep.py, and prints each rule's outcome.

The rules were fixed before the Configuration B sweep's tables existed (cycle 2) and are quoted unchanged in round3/protocol/reading_rules_cycle3.md:
 (1) comparable compliance: PRISM's difference in violating windows against a family lies within +-0.5 points or favours PRISM, i.e. PRISM minus family
     <= +0.5 points (mean over traces); a family whose selected setting is cheaper but violates more windows is a trade-off, not a cost benefit;
 (2) on-demand execution at a size whose violating windows exceed the 2% target is not an alternative, whatever its cost;
 (3) PRISM adds value at a level if, against each tuned family, its cost interval lies below 0 at comparable compliance; the operating region is the set
     of such levels, or none;
 (4) break-even: the tested interval between adjacent levels where the sign of PRISM's mean cost difference against QuantProv-q90 changes, and, for
     provisioned concurrency itself, the interval where on-demand execution at the cheapest size first violates more than 2% of windows.
Rule (5) of reading_rules_cycle3.md (configuration dependence) compares this script's operating region under the two configurations.
Development evidence: estimates and 95% t intervals over traces, as written in the tables; nothing is recomputed here (the tables are verified separately).
  python startup_reading.py <tables dir> <prefix> [--families=QuantProv-q90,MemAdapt-q90,Reactive] [--target=2.0] [--margin=0.5]"""
import csv
import os
import sys


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fmt(x):
    return f"{float(x):+.2f}"


def classify(r, margin):
    lo, hi, d = float(r["cost_lo"]), float(r["cost_hi"]), float(r["viol_points"])
    comparable = d <= margin                    # rule (1): within the margin or favouring PRISM
    cost = "PRISM cheaper" if hi < 0 else "PRISM costlier" if lo > 0 else "no cost difference shown"
    if not comparable:
        return comparable, f"{cost}, PRISM violates {d:.2f} points more windows: not comparable compliance"
    if d < -margin and lo > 0:                  # rule (1): the family is cheaper but violates more windows
        return comparable, f"trade-off: the family is cheaper and violates {-d:.2f} points more windows (not a cost benefit of either)"
    if d < -margin:
        return comparable, f"{cost}, and PRISM violates {-d:.2f} points fewer windows"
    return comparable, f"{cost}, comparable compliance (within {margin:g} points: {fmt(d)})"


def main(tables, prefix, families, target, margin):
    P = rows(os.path.join(tables, f"{prefix}_paired.csv"))
    M = rows(os.path.join(tables, f"{prefix}_means.csv"))
    factor = list(P[0].keys())[0]
    deadlines = sorted({float(r["deadline_s"]) for r in P}, reverse=True)
    print(f"# startup_reading.py on {prefix}_paired.csv and {prefix}_means.csv; factor {factor}; tuned families {', '.join(families)}; "
          f"target {target:g}% of windows; comparable-compliance margin {margin:g} points")
    for D in deadlines:
        levels = sorted({float(r[factor]) for r in P if float(r["deadline_s"]) == D})
        print(f"\n## deadline {D:g} s: levels {', '.join(f'{x:g}' for x in levels)}")
        region, signs, od = [], [], []
        for lv in levels:
            here = {r["comparator"]: r for r in P if float(r[factor]) == lv and float(r["deadline_s"]) == D}
            ok_all = True
            print(f"{lv:g} s:")
            for fam in families:
                r = here.get(fam)
                if r is None:
                    print(f"   {fam}: missing")
                    ok_all = False
                    continue
                comparable, text = classify(r, margin)
                ok_all &= comparable and float(r["cost_hi"]) < 0
                print(f"   against {fam}: cost {fmt(r['cost_pct'])}% [{fmt(r['cost_lo'])}, {fmt(r['cost_hi'])}], violating windows {fmt(r['viol_points'])} "
                      f"[{fmt(r['viol_lo'])}, {fmt(r['viol_hi'])}] points: {text}")
            q = here.get("QuantProv-q90")
            signs.append((lv, None if q is None else float(q["cost_pct"])))
            # rule (2): on-demand references at this level, from the means table
            refs = [m for m in M if float(m[factor]) == lv and float(m["deadline_s"]) == D and m["method"].startswith("On demand")]
            if refs:
                cheapest = min(refs, key=lambda m: float(m["cost"]))
                alts = [m["method"] + f" ({float(m['violating_pct']):.2f}% of windows, USD {float(m['cost']):,.1f})" for m in refs]
                feas = [m["method"] for m in refs if float(m["violating_pct"]) <= target]
                od.append((lv, float(cheapest["violating_pct"]), cheapest["method"]))
                print(f"   on demand: {'; '.join(alts)}; alternatives under rule (2): {', '.join(feas) if feas else 'none'}; "
                      f"cheapest size: {cheapest['method']}")
            if ok_all:
                region.append(lv)
        print(f"rule (3) operating region at {D:g} s: " + (", ".join(f"{x:g} s" for x in region) if region else "none"))
        ch = [(a, b) for (a, x), (b, y) in zip(signs, signs[1:]) if x is not None and y is not None and (x < 0) != (y < 0)]
        print(f"rule (4) sign change of PRISM's mean cost difference against QuantProv-q90 at {D:g} s: "
              + (", ".join(f"between {a:g} and {b:g} s" for a, b in ch) if ch else f"no break-even in {levels[0]:g}-{levels[-1]:g} s")
              + " (means: " + ", ".join(f"{a:g}: {fmt(x)}%" for a, x in signs if x is not None) + ")")
        if od:
            first = next((i for i, (lv, v, _) in enumerate(od) if v > target), None)
            where = ("not within the tested levels" if first is None else f"at or below {od[0][0]:g} s" if first == 0
                     else f"between {od[first - 1][0]:g} and {od[first][0]:g} s")
            print(f"rule (4) on-demand execution at the cheapest size first violates more than {target:g}% of windows: {where} ("
                  + ", ".join(f"{lv:g}: {v:.2f}% ({m})" for lv, v, m in od) + ")")
    return 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    fams = o.get("families", "QuantProv-q90,MemAdapt-q90,Reactive").split(",")
    sys.exit(main(a[0], a[1], fams, float(o.get("target", 2.0)), float(o.get("margin", 0.5))))
