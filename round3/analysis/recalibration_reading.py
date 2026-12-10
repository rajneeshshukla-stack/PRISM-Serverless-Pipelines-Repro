#!/usr/bin/env python3
"""The recalibration readings applied mechanically to the tables of recalibration_study.py and recalibration_operating_points.py.

Rules (round3/protocol/reading_rules_cycle3.md, quoted there from CYCLE_LOG.md 2026-12-10 01:27Z, and R3-T18A rule (5)):
 C2 (1) at each deadline, over the matched violating-window rates that both variants reach on at least 4 of 5 traces (rows of <label>b with both_reach
        >= 4 and an interval): recalibration improves the attainable trade-off if the interval of recalibrated minus not-recalibrated cost lies below 0 at
        one rate or more and above 0 at none; worsens it if above 0 at one or more and below 0 at none; only shifts the operating point if every
        common-rate interval lies within +-2% while the tuned selections differ by more than 0.5 points in violating windows; otherwise "not resolved on
        five development traces".
    (2) rates reached by fewer than 4 traces of either variant are outside the common region and not compared (listed);
    (3) the tuned selections (<label>c) are read with rule (1) of the start-up reading (classify() of startup_reading.py, imported unchanged).
 R3-T18A (5a) the operating points at PRISM's selected budget (<label>d, column 'reading', written by recalibration_operating_points.py);
         (5b) the tuned selections: confirmed if PRISM's cost interval lies above 0 and it violates more than 0.5 points fewer windows; if PRISM is
         costlier (interval above 0) while the violating windows differ by at most 0.5 points, the closed-loop result differs ("recalibration costlier
         at comparable compliance"); any other pattern is reported as it is.
Sign convention: PRISM (recalibrated) minus PRISM without recalibration. Nothing is recomputed; the tables are verified separately (verify_recalibration.py).
  python recalibration_reading.py <tables dir> <label> [--margin=0.5] [--band=2]"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from startup_reading import classify  # noqa: E402


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(x):
    return float(x) if x not in ("", None) else None


def rule1(b_rows, sel_diff, band, margin):
    common = [r for r in b_rows if int(r["both_reach"]) >= 4 and num(r["lo"]) is not None]
    outside = [r for r in b_rows if r not in common]
    below = [r for r in common if num(r["hi"]) < 0]
    above = [r for r in common if num(r["lo"]) > 0]
    if not common:
        verdict = "not resolved on five development traces (no common rate)"
    elif below and not above:
        verdict = "improves the attainable trade-off"
    elif above and not below:
        verdict = "worsens the attainable trade-off"
    elif all(num(r["lo"]) >= -band and num(r["hi"]) <= band for r in common) and sel_diff is not None and abs(sel_diff) > margin:
        verdict = "only shifts the operating point"
    else:
        verdict = "not resolved on five development traces"
    return common, outside, below, above, verdict


def main(tables, label, margin, band):
    B = rows(os.path.join(tables, f"{label}b_recalibration_matched.csv"))
    Cc = rows(os.path.join(tables, f"{label}c_recalibration_selected.csv"))
    dpath = os.path.join(tables, f"{label}d_recalibration_operating_points.csv")
    D = rows(dpath) if os.path.exists(dpath) else []
    print(f"# recalibration_reading.py on {label}b, {label}c" + (f" and {label}d" if D else "") + f"; margin {margin:g} points; band +-{band:g}%; "
          "sign: PRISM (recalibrated) minus PRISM without recalibration")
    for dl in sorted({float(r["deadline_s"]) for r in B}, reverse=True):
        b_rows = [r for r in B if float(r["deadline_s"]) == dl]
        c = next((r for r in Cc if float(r["deadline_s"]) == dl and r.get("cost_level", "central") == "central"), None)
        sel_diff = num(c["viol_points"]) if c else None
        common, outside, below, above, verdict = rule1(b_rows, sel_diff, band, margin)
        print(f"\n## deadline {dl:g} s")
        for r in common:
            side = "below 0" if r in below else "above 0" if r in above else "includes 0"
            print(f"   rate {float(r['target_viol_pct']):g}%: {float(r['recalibrated_minus_not_pct']):+.2f}% [{float(r['lo']):+.2f}, {float(r['hi']):+.2f}] "
                  f"({side}; both variants reach it on {r['both_reach']} of {r['traces']} traces)")
        print("   rule (2) outside the common region: " + (", ".join(f"{float(r['target_viol_pct']):g}% (both reach on {r['both_reach']})" for r in outside) or "none"))
        print(f"   rule (1): recalibration {verdict}")
        if c:
            _, text = classify(c, margin)
            lo, vp = float(c["cost_lo"]), float(c["viol_points"])
            print(f"   rule (3), tuned selections: cost {float(c['cost_pct']):+.2f}% [{float(c['cost_lo']):+.2f}, {float(c['cost_hi']):+.2f}], violating windows "
                  f"{vp:+.2f} [{float(c['viol_lo']):+.2f}, {float(c['viol_hi']):+.2f}] points: {text}")
            if lo > 0 and vp < -margin:
                r5b = "confirmed in closed loop (recalibration costlier, more than 0.5 points fewer violating windows)"
            elif lo > 0 and abs(vp) <= margin:
                r5b = "the closed-loop result differs: recalibration costlier at comparable compliance"
            else:
                r5b = "another pattern, reported as it is: " + text
            print(f"   rule (5b), the submitted claim against the tuned selections: {r5b}")
        d_all = [r for r in D if float(r["deadline_s"]) == dl and r["trace"] == "all"]
        for r in d_all:
            print(f"   rule (5a), operating points at PRISM's selected budget ({r['traces']} traces; left out {r['left_out']}): cost {float(r['cost_pct']):+.2f}% "
                  f"[{float(r['cost_lo']):+.2f}, {float(r['cost_hi']):+.2f}], violating windows {float(r['viol_points']):+.2f} [{float(r['viol_lo']):+.2f}, "
                  f"{float(r['viol_hi']):+.2f}] points: {r['reading']}")
        out_d = [r["trace"] for r in D if float(r["deadline_s"]) == dl and r["trace"] != "all" and r["in_grid"] == "False"]
        if D:
            print("   rule (5a) traces left out (selected budget outside the frontier grid): " + (", ".join(out_d) or "none"))
    return 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sys.exit(main(a[0], a[1], float(o.get("margin", 0.5)), float(o.get("band", 2.0))))
