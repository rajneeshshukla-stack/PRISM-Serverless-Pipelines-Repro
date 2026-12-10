#!/usr/bin/env python3
"""Rule (1) of the start-up reading (comparable compliance within the margin or favouring PRISM; a cheaper, less compliant family is a trade-off)
applied to every comparator of a summarise_sweep.py table whose factor is not numeric (the Huawei arrival series, R3-T21 and R3-T21A).

The classification is classify() of startup_reading.py, imported unchanged, so the rule is the committed one. For each deadline the script prints
every method's pooled cost, violating windows and weeks meeting the target (from the means table), then PRISM's paired difference against each
comparator with its rule-(1) reading (from the paired table). Nothing is recomputed: the tables are verified separately (verify_sweep.py).
Development or post hoc evidence: estimates and 95% t intervals over traces or series; no decisions.
  python family_reading.py <tables dir> <prefix> [--margin=0.5] [--target=2.0]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from startup_reading import classify, fmt, rows  # noqa: E402


def main(tables, prefix, margin, target):
    P = rows(os.path.join(tables, f"{prefix}_paired.csv"))
    M = rows(os.path.join(tables, f"{prefix}_means.csv"))
    factor = list(P[0].keys())[0]
    print(f"# family_reading.py on {prefix}_paired.csv and {prefix}_means.csv; factor {factor}; target {target:g}% of windows; "
          f"comparable-compliance margin {margin:g} points (rule (1) of the start-up reading, classify() of startup_reading.py)")
    for lv in sorted({r[factor] for r in P}):
        for D in sorted({float(r["deadline_s"]) for r in P if r[factor] == lv}, reverse=True):
            print(f"\n## {factor} {lv}, deadline {D:g} s")
            for m in sorted((m for m in M if m[factor] == lv and float(m["deadline_s"]) == D), key=lambda m: m["method"]):
                v = float(m["violating_pct"])
                print(f"   {m['method']}: cost USD {float(m['cost']):,.2f} [{float(m['cost_lo']):,.2f}, {float(m['cost_hi']):,.2f}], violating windows {v:.2f}% "
                      f"({'within' if v <= target else 'above'} the {target:g}% target on average), weeks meeting the target {m['weeks_met']} of {m['weeks']}")
            for r in sorted((r for r in P if r[factor] == lv and float(r["deadline_s"]) == D), key=lambda r: r["comparator"]):
                _, text = classify(r, margin)
                print(f"   {r['base']} against {r['comparator']}: cost {fmt(r['cost_pct'])}% [{fmt(r['cost_lo'])}, {fmt(r['cost_hi'])}], violating windows "
                      f"{fmt(r['viol_points'])} [{fmt(r['viol_lo'])}, {fmt(r['viol_hi'])}] points: {text}")
    return 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sys.exit(main(a[0], a[1], float(o.get("margin", 0.5)), float(o.get("target", 2.0))))
