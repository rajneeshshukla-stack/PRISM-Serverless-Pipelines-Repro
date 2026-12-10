#!/usr/bin/env python3
"""Per-trace values of a run's selected methods and references: one row per trace, deadline and method, averaged over that trace's test weeks.

  python round3/analysis/per_trace_table.py <run dir> <out csv> [<means csv of summarise_sweep.py> <factor column> <level>]
Columns: trace, deadline, method, kind, setting (memory and parameter of a selected method), weeks, cost (central billing), violating windows (%),
weeks meeting the target. With a summarise_sweep.py means table, the means over traces of this table are compared with it (relative 1e-5, six
significant digits) and the script exits 1 on any difference, so the per-trace table rests on the same raw values as the verified summary."""
import csv
import glob
import json
import os
import sys


def main(run, out, means=None, factor=None, level=None):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    target = float(plan["target"])
    rows = {}
    for sd in sorted((x for x in os.listdir(run) if x.isdigit()), key=int):
        for w in sorted(glob.glob(os.path.join(run, sd, "test_*.json"))):
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                for role in r["roles"]:
                    p = role.split("|")
                    if p[0] == "selected":
                        kind, name, ds = "selected", p[1], [f"{float(p[2]):g}"]
                    elif p[0] == "reference":
                        kind, name, ds = "reference", p[1], [d for d in r["outcome"]]
                    else:
                        continue
                    for d in ds:
                        rate = r["outcome"][d]["violating_window_rate"]
                        setting = "" if kind == "reference" else (f"{r['param']:g}" + (f"@{r['mem']}" if r.get("mem") else ""))
                        rows.setdefault((int(sd), d, name, kind, setting), []).append((r["cost_ext"]["central"], 100 * rate, rate <= target + 1e-12))
    table = [dict(trace=k[0], deadline_s=k[1], method=k[2], kind=k[3], setting=k[4], weeks=len(v), cost=sum(x[0] for x in v) / len(v),
                  violating_pct=sum(x[1] for x in v) / len(v), weeks_met=sum(x[2] for x in v)) for k, v in sorted(rows.items())]
    with open(out, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, list(table[0]), lineterminator="\n")
        wr.writeheader()
        for r in table:
            wr.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"{len(table)} rows written to {out}")
    if not means:
        return 0
    bad = n = 0
    for m in csv.DictReader(open(means, encoding="utf-8")):
        if m[factor] != level:
            continue
        g = [r for r in table if r["method"] == m["method"] and float(r["deadline_s"]) == float(m["deadline_s"])]
        for col, want in (("cost", m["cost"]), ("violating_pct", m["violating_pct"])):
            n += 1
            got = sum(r[col] for r in g) / len(g)
            if abs(got - float(want)) > 1e-5 * max(1.0, abs(float(want))):
                bad += 1
                print("DIFFERENCE", m["method"], m["deadline_s"], col, got, want)
        n += 1
        if sum(r["weeks_met"] for r in g) != int(m["weeks_met"]):
            bad += 1
            print("DIFFERENCE", m["method"], m["deadline_s"], "weeks_met", sum(r["weeks_met"] for r in g), m["weeks_met"])
    print(f"means over traces compared with {os.path.basename(means)} ({level}): {n} numbers, {bad} differences")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
