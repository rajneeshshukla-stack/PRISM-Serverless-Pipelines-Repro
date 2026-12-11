#!/usr/bin/env python3
"""Each family against itself across the levels of a development sweep (reading rules L5 and T1 of reading_rules_cross_round.md): per trace, the
family's validation-selected test weeks at a level against the same family at the base level; cost in percent of the base level's cost (extended
model, central values), violating windows in points; 95% t intervals over the paired traces. Same per-trace code as summarise_sweep.py
(confirmatory.load / long_table / per_trace). Development evidence: estimates and intervals, no decisions.
  python cross_level_pairs.py <out dir> <prefix> <factor> <base level>=<run dir> <level>=<run dir> [...]"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402


def per_trace(run):
    plan, S, T = C.load(run)
    L = C.long_table(plan, S, T)
    L = L[L.kind == "selected"]
    return C.per_trace(L)


def main(out, prefix, factor, base, levels):
    b_name, b_run = base
    B = per_trace(b_run)
    rows = []
    for name, run in levels:
        P = per_trace(run)
        for (fam, D), g in P.groupby(["name", "deadline"]):
            a = g.set_index("seed").sort_index()
            b = B[(B.name == fam) & (B.deadline == D)].set_index("seed").sort_index()
            common = sorted(set(a.index) & set(b.index))
            if len(common) < 2:
                continue
            a, b = a.loc[common], b.loc[common]
            dc, dv = 100 * (a.central / b.central - 1), a.viol - b.viol
            (c, cl, ch), (v, vl, vh) = C.t_ci(dc), C.t_ci(dv)
            rows.append({factor: name, "base": b_name, "deadline_s": D, "family": fam, "traces": len(common), "cost_change_pct": c, "cost_lo": cl,
                         "cost_hi": ch, "viol_change_points": v, "viol_lo": vl, "viol_hi": vh, "weeks_met": int(a.weeks_met.sum()),
                         "weeks_met_base": int(b.weeks_met.sum()), "weeks": int(a.weeks.sum())})
    Q = pd.DataFrame(rows)
    Q.to_csv(os.path.join(out, f"{prefix}_cross_level.csv"), index=False, lineterminator="\n", float_format="%.6g")
    return Q


if __name__ == "__main__":
    a = sys.argv[1:]
    Q = main(a[0], a[1], a[2], a[3].split("=", 1), [x.split("=", 1) for x in a[4:]])
    pd.set_option("display.width", 220, "display.max_columns", 20)
    print(Q.round(3).to_string(index=False))
