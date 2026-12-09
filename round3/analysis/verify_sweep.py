#!/usr/bin/env python3
"""Independent recomputation of a development-sweep summary (summarise_sweep.py) from the raw test files (acceptance gates G7, G8 of the sweep tasks).

Written separately from summarise_sweep.py and confirmatory.py and importing neither: reads plan.json, selection.json and test_<scenario>.json of every
trace of every level, finds each family's selected run and each reference run by its role, averages the test weeks per trace, and recomputes every number
of <prefix>_means.csv (means and 95% t intervals over traces, weeks meeting the target, share of epochs at 2048 MB or more, mean provisioned capacity,
selected settings, selections at a hard limit, selections compliant on validation) and of <prefix>_paired.csv (base family minus each other family and
reference: mean of the per-trace cost percentages and violating-window points with 95% t intervals, traces cheaper, traces with fewer violating windows,
weeks meeting the target). A week meets the target when its violating-window rate is at most the plan's target; the simulator's own flag must agree.
The tables carry six significant digits, so agreement means a relative difference below 1e-5 (relative to max(1, |value|)); counts and settings must match
exactly, and both tables must have exactly the rows recomputed here.
  python verify_sweep.py <tables dir> <prefix> <factor> <level>=<run dir> [<level>=<run dir> ...] [--base=PRISM]"""
import csv
import glob
import json
import math
import os
import sys

from scipy.stats import t as T

TOL = 1e-5


def tci(x):
    n = len(x)
    m = sum(x) / n
    if n < 2:
        return m, float("nan"), float("nan")
    sd = math.sqrt(sum((a - m) ** 2 for a in x) / (n - 1))
    h = T.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h


def level(run):
    """(kind, name, deadline) -> {seed: per-trace means}; (name, deadline) -> selections in seed order; flag disagreements."""
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    target = float(plan["target"])
    acc, sel, flags = {}, {}, 0
    seeds = sorted(int(x) for x in os.listdir(run) if x.isdigit())
    for s in seeds:
        weeks = sorted(glob.glob(os.path.join(run, str(s), "test_*.json")))
        assert len(weeks) == len(plan["scenarios"]), (run, s, len(weeks))
        for w in weeks:
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                for role in r["roles"]:
                    parts = role.split("|")
                    if parts[0] == "selected":
                        keys = [("selected", parts[1], parts[2])]
                    elif parts[0] == "reference":
                        keys = [("reference", parts[1], d) for d in r["outcome"]]
                    else:
                        continue
                    for kind, name, d in keys:
                        o = r["outcome"][d]
                        met = o["violating_window_rate"] <= target + 1e-12
                        flags += met != bool(o["slo_met"])
                        share = sum(v for m, v in r["mem_share"].items() if int(m) >= 2048)
                        acc.setdefault((kind, name, float(d)), {}).setdefault(s, []).append(
                            (r["cost_ext"]["central"], r["cost"], 100.0 * o["violating_window_rate"], met, share, r["mean_provisioned"]))
        for x in json.load(open(os.path.join(run, str(s), "selection.json"), encoding="utf-8"))["selections"]:
            sel.setdefault((x["family"], float(x["deadline"])), []).append(x)
    out = {}
    for k, per in acc.items():
        out[k] = {}
        for s, v in per.items():
            assert len(v) == len(plan["scenarios"]), (run, k, s, len(v))
            n = len(v)
            out[k][s] = dict(central=sum(a[0] for a in v) / n, base=sum(a[1] for a in v) / n, viol=sum(a[2] for a in v) / n,
                             met=sum(a[3] for a in v), weeks=n, share=sum(a[4] for a in v) / n, prov=sum(a[5] for a in v) / n)
    return out, sel, flags


def num(a, b):
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return 0.0 if math.isnan(a) and math.isnan(b) else float("inf")
    return abs(a - b) / max(1.0, abs(b))


def main(tables, prefix, factor, levels, base):
    means, pairs, flags = {}, {}, 0
    for lv, run in levels:
        X, S, f = level(run)
        flags += f
        for (kind, name, D), per in X.items():
            seeds = sorted(per)
            g = [per[s] for s in seeds]
            c, v = tci([x["central"] for x in g]), tci([x["viol"] for x in g])
            x = S.get((name, D), []) if kind == "selected" else []
            means[(lv, D, name)] = dict(kind=kind, traces=len(g), cost=c[0], cost_lo=c[1], cost_hi=c[2], cost_published_model=sum(x["base"] for x in g) / len(g),
                                        violating_pct=v[0], viol_lo=v[1], viol_hi=v[2], weeks_met=sum(x["met"] for x in g), weeks=sum(x["weeks"] for x in g),
                                        memory_2048_or_more_pct=100 * sum(x["share"] for x in g) / len(g), provisioned=sum(x["prov"] for x in g) / len(g),
                                        selected=" ".join(f"{s['param']:g}" + (f"@{s['mem']}" if s["mem"] else "") for s in x),
                                        at_hard_limit=sum(bool(s["at_hard_limit"]) for s in x), compliant_on_validation=sum(bool(s["compliant"]) for s in x))
        for D in sorted({k[2] for k in X}):
            a = X.get(("selected", base, D))
            if not a or len(a) < 2:
                continue
            for (kind, name, D2), b in X.items():
                if D2 != D or (kind == "selected" and name == base) or sorted(a) != sorted(b):
                    continue
                seeds = sorted(a)
                dc = [100 * (a[s]["central"] / b[s]["central"] - 1) for s in seeds]
                dv = [a[s]["viol"] - b[s]["viol"] for s in seeds]
                c, v = tci(dc), tci(dv)
                pairs[(lv, D, name)] = dict(base=base, traces=len(seeds), cost_pct=c[0], cost_lo=c[1], cost_hi=c[2], viol_points=v[0], viol_lo=v[1], viol_hi=v[2],
                                            traces_cheaper=sum(d < 0 for d in dc), traces_fewer=sum(d < -1e-9 for d in dv),
                                            base_weeks_met=sum(a[s]["met"] for s in seeds), comparator_weeks_met=sum(b[s]["met"] for s in seeds),
                                            weeks=sum(a[s]["weeks"] for s in seeds))
    worst, n, bad = 0.0, 0, 0
    for name, mine, col in (("means", means, "method"), ("paired", pairs, "comparator")):
        with open(os.path.join(tables, f"{prefix}_{name}.csv"), encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        seen = set()
        for r in rows:
            k = (r[factor], float(r["deadline_s"]), r[col])
            seen.add(k)
            if k not in mine:
                print("ROW NOT RECOMPUTED", name, k)
                bad += 1
                continue
            for f, b in mine[k].items():
                if isinstance(b, str):
                    ok = r[f] == b
                    d = 0.0 if ok else float("inf")
                elif isinstance(b, int) and not isinstance(b, bool):
                    ok = int(float(r[f])) == b
                    d = 0.0 if ok else float("inf")
                else:
                    d = num(r[f], b)
                    ok = d <= TOL
                    worst = max(worst, d)
                n += 1
                if not ok:
                    bad += 1
                    print("DIFFERENCE", name, k, f, r[f], b)
        for k in sorted(set(mine) - seen, key=str):
            print("ROW MISSING FROM TABLE", name, k)
            bad += 1
    print(f"{len(levels)} levels; {n} numbers and settings compared with {prefix}_means.csv and {prefix}_paired.csv; largest relative difference {worst:.2e}; "
          f"{bad} above tolerance or missing; weeks where the target rule and the simulator's flag disagree: {flags}")
    return 0 if bad == 0 and flags == 0 else 1


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sys.exit(main(a[0], a[1], a[2], [x.split("=", 1) for x in a[3:]], o.get("base", "PRISM")))
