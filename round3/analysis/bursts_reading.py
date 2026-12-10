#!/usr/bin/env python3
"""The unseen-burst readings applied mechanically to the tables of bursts_study.py (<label>a_bursts_means.csv, <label>b_bursts_paired.csv).

Rules (round3/protocol/reading_rules_cycle3.md, C5 quoted there from CYCLE_LOG.md 2026-12-10 01:27Z, and R3-T19A):
 (1) each tuned method's violating windows and cost per scenario (offsets of 15-240 min after a known spike, irregular, another day, none);
 (2) PRISM's advantage over an unsmoothed rule (its paired difference in violating windows, PRISM minus the rule; the lead is its negative) came from
     retained capacity if the lead is smaller by more than 0.5 points at 240 min than at 15 min; if the two differ by at most 0.5 points the runs show
     no sign of retained capacity (consistent with adaptation); if it is larger at 240 min, retained capacity does not explain it;
 (3) smoothing: each rule against its unsmoothed twin per scenario (interval below 0, including 0, or above 0; largest absolute mean change);
 (6) of R3-T19A: the smoothing clauses follow rule (3) under both configurations (run this script on both tables).
Rule (5) of R3-T19A (configuration dependence) is configuration_dependence.py. Nothing is recomputed; the tables are verified separately (verify_bursts.py).
  python bursts_reading.py <tables dir> <label> [--margin=0.5]"""
import csv
import os
import sys

UNSMOOTHED = ["PRISM vs PredHead", "PRISM vs QuantProv-q90, no smoothing"]
TWINS = ["PRISM vs PRISM, no smoothing", "QuantProv-q90 vs QuantProv-q90, no smoothing", "PredHead+S vs PredHead"]
ORDER = ["after_15", "after_30", "after_60", "after_120", "after_240", "irregular", "other_day", "none"]


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def side(lo, hi):
    return "includes 0" if lo <= 0 <= hi else ("below 0" if hi < 0 else "above 0")


def main(tables, label, margin):
    M = rows(os.path.join(tables, f"{label}a_bursts_means.csv"))
    P = rows(os.path.join(tables, f"{label}b_bursts_paired.csv"))
    key = lambda r: (ORDER.index(r["scenario"]) if r["scenario"] in ORDER else 99, r["workload"])          # noqa: E731
    print(f"# bursts_reading.py on {label}a_bursts_means.csv and {label}b_bursts_paired.csv; margin {margin:g} points")
    for dl in sorted({float(r["deadline_s"]) for r in P}, reverse=True):
        print(f"\n## deadline {dl:g} s")
        print("rule (1), each method per scenario (cost USD; violating windows %; weeks meeting the target):")
        for sc in sorted({(r["workload"], r["scenario"]) for r in M if float(r["deadline_s"]) == dl}, key=lambda x: (ORDER.index(x[1]) if x[1] in ORDER else 99, x[0])):
            ms = sorted((r for r in M if float(r["deadline_s"]) == dl and (r["workload"], r["scenario"]) == sc), key=lambda r: r["method"])
            print(f"   {sc[0]}/{sc[1]}: " + "; ".join(f"{r['method']} {float(r['cost']):,.1f}, {float(r['violating_pct']):.2f}%, {r['weeks_met']}" for r in ms))
        print("rule (2), PRISM's lead over each unsmoothed rule (points of violating windows, PRISM minus the rule):")
        for comp in UNSMOOTHED:
            got = {r["scenario"]: r for r in P if float(r["deadline_s"]) == dl and r["comparison"] == comp and r["workload"] == "six_hourly"}
            if "after_15" not in got or "after_240" not in got:
                print(f"   {comp}: 15 or 240 min missing")
                continue
            l15, l240 = -float(got["after_15"]["viol_points"]), -float(got["after_240"]["viol_points"])
            diff = l15 - l240
            verdict = ("came from retained capacity" if diff > margin else
                       "retained capacity does not explain it (larger at 240 min)" if diff < -margin else
                       "no sign of retained capacity (consistent with adaptation)")
            lead_max = max(abs(l15), abs(l240))
            power = (f"; the lead itself is at most {lead_max:.2f} points, so it could not shrink by more than {margin:g}: a test of little power"
                     if lead_max <= margin else "")
            print(f"   {comp}: lead {l15:+.2f} at 15 min, {l240:+.2f} at 240 min (change {diff:+.2f}): {verdict}{power}; by offset: "
                  + ", ".join(f"{s.split('_')[1]} min {-float(got[s]['viol_points']):+.2f}" for s in ORDER[:5] if s in got))
        print("rule (3), smoothing: each rule against its unsmoothed twin (points [95% CI]; cost %):")
        for comp in TWINS:
            rs = sorted((r for r in P if float(r["deadline_s"]) == dl and r["comparison"] == comp), key=key)
            if not rs:
                continue
            big = max(rs, key=lambda r: abs(float(r["viol_points"])))
            nonzero = [f"{r['workload']}/{r['scenario']}" for r in rs if side(float(r["viol_lo"]), float(r["viol_hi"])) != "includes 0"]
            print(f"   {comp}: largest mean change {float(big['viol_points']):+.2f} points ({big['workload']}/{big['scenario']}); intervals excluding 0: "
                  + (", ".join(nonzero) if nonzero else "none"))
            for r in rs:
                print(f"      {r['workload']}/{r['scenario']}: {float(r['viol_points']):+.2f} [{float(r['viol_lo']):+.2f}, {float(r['viol_hi']):+.2f}] "
                      f"({side(float(r['viol_lo']), float(r['viol_hi']))}); cost {float(r['cost_pct']):+.2f}%")
        print("PRISM against QuantProv-q90 and smoothed headroom by scenario (the comparisons rule (5) and the texts use):")
        for comp in ["PRISM vs QuantProv-q90", "PRISM vs PredHead+S", "PRISM vs Reactive"]:
            for r in sorted((r for r in P if float(r["deadline_s"]) == dl and r["comparison"] == comp), key=key):
                print(f"   {comp}, {r['workload']}/{r['scenario']}: cost {float(r['cost_pct']):+.2f}% [{float(r['cost_lo']):+.2f}, {float(r['cost_hi']):+.2f}], "
                      f"violating windows {float(r['viol_points']):+.2f} [{float(r['viol_lo']):+.2f}, {float(r['viol_hi']):+.2f}]")
    return 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sys.exit(main(a[0], a[1], float(o.get("margin", 0.5))))
