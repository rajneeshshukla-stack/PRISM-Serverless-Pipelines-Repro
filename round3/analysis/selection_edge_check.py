#!/usr/bin/env python3
"""Check of tuned selections that end at the hard limit of their expansion, for a development sweep (no statistic is changed).

For each level, trace and named family whose selection is flagged at_hard_limit, prints from selection.json:
  - the selected memory size and parameter, its validation cost and violating-window rate;
  - the validation costs of the last two parameters on the selected size (is the cost still falling at the edge?);
  - whether any setting at a smaller size was compliant on validation, and the cheapest such setting's cost (it must be dearer than the selection,
    or the tuning rule did not pick the cheapest compliant setting);
  - the execution-only bound of the selected size (size_bounds: the cost of executions alone, a lower bound on any setting at that size) against
    the validation cost of the reference family's selection on the same trace (default PRISM). If the bound is higher, no setting of the flagged
    family at that size, however far its ladder were extended, could cost less than the reference family on validation.
Validation (tuning) data only; test weeks are not read.
  python selection_edge_check.py <level>=<run dir> [<level>=<run dir> ...] --families=Reactive[,...] [--ref=PRISM] [--deadline=14.5]"""
import json
import os
import sys


def selections(run, seed):
    s = json.load(open(os.path.join(run, str(seed), "selection.json"), encoding="utf-8"))
    return s["selections"]


def main(levels, families, ref, deadline):
    flagged = 0
    for lev, run in levels:
        plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
        target = float(plan["target"])
        target = target / 100 if target > 1 else target          # validation rates are fractions
        seeds = sorted(int(x) for x in os.listdir(run) if x.isdigit())
        print(f"## level {lev} ({run}), deadline {deadline:g} s, target {100 * target:g}% of windows")
        for seed in seeds:
            S = [x for x in selections(run, seed) if float(x["deadline"]) == deadline]
            R = next((x for x in S if x["family"] == ref), None)
            for x in S:
                if x["family"] not in families or not x["at_hard_limit"]:
                    continue
                flagged += 1
                rows = [r for r in x["grid_rows"] if r["mem"] == x["mem"]]
                rows.sort(key=lambda r: r["param"])
                last = rows[-2:]
                falling = len(last) == 2 and last[1]["cost"] < last[0]["cost"]
                smaller = [r for r in x["grid_rows"] if r["mem"] is not None and x["mem"] is not None and r["mem"] < x["mem"]]
                smaller_ok = [r for r in smaller if r["viol"] <= target]
                cheapest = min(smaller_ok, key=lambda r: r["cost"]) if smaller_ok else None
                bound = x["size_bounds"].get(str(x["mem"]), {}).get("cost")
                line = (f"trace {seed}: {x['family']} {x['param']:g}@{x['mem']} compliant {x['compliant']}, validation cost {x['val_cost']:.2f}, "
                        f"violating {100 * x['val_viol']:.2f}%; last two parameters on {x['mem']} MB: "
                        + ", ".join(f"{r['param']:g} -> {r['cost']:.2f}" for r in last)
                        + f" (cost {'still falling' if falling else 'not falling'} at the edge); smaller sizes compliant: {len(smaller_ok)} of {len(smaller)} settings"
                        + (f", the cheapest {cheapest['param']:g}@{cheapest['mem']} at {cheapest['cost']:.2f} "
                           f"({'dearer than' if cheapest['cost'] > x['val_cost'] else 'NOT DEARER THAN'} the selection)" if cheapest else ""))
                if R is not None and bound is not None:
                    line += (f"; execution-only bound at {x['mem']} MB {bound:.2f} vs {ref}'s validation cost {R['val_cost']:.2f} "
                             f"({ref} {R['param']:g}{'@' + str(R['mem']) if R['mem'] else ''}): "
                             + ("no setting at this size could cost less than " + ref if bound > R["val_cost"] else "a cheaper setting at this size is not excluded"))
                print(line)
    print(f"{flagged} selections at the hard limit checked")
    return 0


if __name__ == "__main__":
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    lv = [tuple(a.split("=", 1)) for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(lv, set(opts.get("families", "Reactive").split(",")), opts.get("ref", "PRISM"), float(opts.get("deadline", "14.5"))))
