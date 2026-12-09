#!/usr/bin/env python3
"""Post hoc sensitivity of the held-out comparisons to the locality of the grid-expansion rule (audit of cycle 1, F-05 and F-15).

PROTOCOL_v3 section 4 tunes each deadline over the values of that deadline's own search; the expansion stops when the choice is interior. A value
that was run on the same validation week for the other deadline's search, met the 2% target at this deadline and was cheaper, is therefore not
chosen. This script applies the section-4 rule (cheapest setting with a violating-window rate of at most 2%; ties: lower rate, smaller memory, the
more conservative parameter) to every validation run of a family, whatever search it was run for, lists the selections that would change, and
recomputes the affected paired comparisons with the alternative settings' test-week results where the test frontier holds that setting.
MemAdapt-q90 keeps its own memory size (its rule fixes it) and runs as QuantProv-q90. Post hoc: the locked selections stand.
  python expansion_sensitivity.py <run dir> <out dir> [--prefix=R3-A]
Writes <prefix>_expansion_alternatives_posthoc.csv and <prefix>_expansion_sensitivity_posthoc.csv."""
import csv
import glob
import json
import math
import os
import sys

from scipy.stats import t as student

TARGET = 0.02
COMPS = [("C1'", "QuantProv-q90"), ("C2'", "Reactive"), ("C3'", "MemAdapt-q90"), ("S2", "PredHead+S")]


def key(d):
    return f"{float(d):g}"


def tci(x):
    n = len(x)
    m = sum(x) / n
    h = student.ppf(0.975, n - 1) * math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1)) / math.sqrt(n)
    return m, m - h, m + h


def rule(cands, conservative):
    sign = 1 if conservative == "low" else -1
    ok = [c for c in cands if c["viol"] <= TARGET + 1e-12]
    if ok:
        return min(ok, key=lambda c: (c["cost"], c["viol"], c["mem"], sign * c["param"]))
    return min(cands, key=lambda c: (c["viol"], c["cost"], c["mem"], sign * c["param"]))


if __name__ == "__main__":
    run, out = sys.argv[1:3]
    pre = dict(a[2:].split("=", 1) for a in sys.argv[3:]).get("prefix", "R3-A")
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    fam = plan["families"]
    seeds = sorted((x for x in os.listdir(run) if x.isdigit()), key=int)
    alts, sel_cost, alt_cost = [], {}, {}
    for sd in seeds:
        S = json.load(open(os.path.join(run, sd, "selection.json"), encoding="utf-8"))["selections"]
        V = json.load(open(os.path.join(run, sd, "val.json"), encoding="utf-8"))["runs"]
        for s in S:
            f, D = s["family"], key(s["deadline"])
            if f in ("PRISM", "PRISM+screen"):
                continue
            src = fam[f].get("runs_as", f)
            cands = [dict(mem=v["mem"], param=v["param"], cost=v["cost_ext"]["central"], viol=v["outcome"][D]["violating_window_rate"])
                     for v in V if v["family"] == src and D in v["outcome"] and (f != "MemAdapt-q90" or v["mem"] == s["mem"])]
            best = rule(cands, fam[f]["conservative"])
            if (best["mem"], best["param"]) != (s["mem"], s["param"]):
                alts.append(dict(seed=int(sd), family=f, deadline_s=float(D), locked_mem=s["mem"], locked_param=s["param"], locked_val_cost=s["val_cost"],
                                 locked_val_viol_pct=100 * s["val_viol"], alternative_mem=best["mem"], alternative_param=best["param"],
                                 alternative_val_cost=best["cost"], alternative_val_viol_pct=100 * best["viol"]))
    # test weeks: the selected runs and the frontier runs, per trace, family, deadline and setting (mean over the four test weeks, central cost)
    want = {(a["seed"], a["family"] if a["family"] != "MemAdapt-q90" else "QuantProv-q90", key(a["deadline_s"]), a["alternative_mem"], a["alternative_param"]) for a in alts}
    acc_sel, acc_alt = {}, {}
    for sd in seeds:
        for w in sorted(glob.glob(os.path.join(run, sd, "test_*.json"))):
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                for role in r["roles"]:
                    p = role.split("|")
                    if p[0] == "selected":
                        d = key(p[2])
                        acc_sel.setdefault((int(sd), p[1], d), []).append((r["cost_ext"]["central"], 100 * r["outcome"][d]["violating_window_rate"]))
                    elif p[0] == "frontier":
                        for d in ([key(r["deadline"])] if r.get("deadline") is not None else list(r["outcome"])):
                            k = (int(sd), r["family"], key(d), r["mem"], r["param"])
                            if k in want:
                                acc_alt.setdefault(k, []).append((r["cost_ext"]["central"], 100 * r["outcome"][key(d)]["violating_window_rate"]))
    mean = lambda xs: (sum(c for c, _ in xs) / len(xs), sum(v for _, v in xs) / len(xs))  # noqa: E731
    for a in alts:
        k = (a["seed"], a["family"] if a["family"] != "MemAdapt-q90" else "QuantProv-q90", key(a["deadline_s"]), a["alternative_mem"], a["alternative_param"])
        a["test_weeks_of_alternative"] = len(acc_alt.get(k, []))
        if a["test_weeks_of_alternative"] == len(plan["scenarios"]):
            a["alternative_test_cost"], a["alternative_test_viol_pct"] = mean(acc_alt[k])
    os.makedirs(out, exist_ok=True)
    cols = [c for c in (alts[0] if alts else {}) if not c.startswith("alternative_test_c") and c != "alternative_test_viol_pct"] + ["alternative_test_cost", "alternative_test_viol_pct"]
    with open(os.path.join(out, f"{pre}_expansion_alternatives_posthoc.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, cols, lineterminator="\n")
        wr.writeheader()
        wr.writerows(alts)
    rows = []
    for D in sorted({a["deadline_s"] for a in alts}, reverse=True):
        for cid, comp in COMPS:
            hit = {a["seed"]: a for a in alts if a["family"] == comp and a["deadline_s"] == D}
            if not hit:
                continue
            d = key(D)
            base, alt, used = [], [], 0
            for s in map(int, seeds):
                pc, pv = mean(acc_sel[(s, "PRISM", d)])
                cc, cv = mean(acc_sel[(s, comp, d)])
                base.append((100 * (pc / cc - 1), pv - cv))
                if s in hit and "alternative_test_cost" in hit[s]:
                    cc, cv = hit[s]["alternative_test_cost"], hit[s]["alternative_test_viol_pct"]
                    used += 1
                alt.append((100 * (pc / cc - 1), pv - cv))
            (m0, l0, h0), (m1, l1, h1) = tci([x for x, _ in base]), tci([x for x, _ in alt])
            (v0, _, _), (v1, _, _) = tci([y for _, y in base]), tci([y for _, y in alt])
            rows.append(dict(comparison=cid, comparator=comp, deadline_s=D, traces=len(seeds), selections_that_would_change=len(hit), alternatives_with_test_data=used,
                             cost_pct_locked=m0, lo_locked=l0, hi_locked=h0, cost_pct_with_alternatives=m1, lo_with_alternatives=l1, hi_with_alternatives=h1,
                             viol_points_locked=v0, viol_points_with_alternatives=v1))
    with open(os.path.join(out, f"{pre}_expansion_sensitivity_posthoc.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, list(rows[0]) if rows else ["comparison"], lineterminator="\n")
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"{len(alts)} selections would change under the rule applied to every validation run")
    for a in alts:
        print("  ", a["seed"], a["family"], a["deadline_s"], (a["locked_mem"], a["locked_param"]), "->", (a["alternative_mem"], a["alternative_param"]),
              "test data" if "alternative_test_cost" in a else "no test data")
    for r in rows:
        print(f"  {r['comparison']} {r['comparator']} {r['deadline_s']:g} s: {r['cost_pct_locked']:+.2f}% [{r['lo_locked']:+.2f}, {r['hi_locked']:+.2f}] -> "
              f"{r['cost_pct_with_alternatives']:+.2f}% [{r['lo_with_alternatives']:+.2f}, {r['hi_with_alternatives']:+.2f}] "
              f"({r['alternatives_with_test_data']} of {r['selections_that_would_change']} alternatives with test data)")
