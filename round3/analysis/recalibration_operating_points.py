#!/usr/bin/env python3
"""Rule (5a) of round3/protocol/reading_rules_cycle3.md: PRISM against PRISM without recalibration at PRISM's validation-selected risk budget on each
trace, both read from their test frontiers. This is the closed-loop counterpart of the submitted Table VI, which held eps at the validation-selected value.
  python recalibration_operating_points.py <run dir of dev_<A|B>_recalibration> <out dir> <label>
Writes <label>d_recalibration_operating_points.csv: per deadline and trace, PRISM's selected eps, whether it lies in the frontier grid, each variant's mean
cost (central billing) and violating-window rate over the trace's test weeks, and PRISM minus the variant (percent of the variant's cost; points); then one
row per deadline (trace 'all') with the means over the traces whose eps lies in the grid, 95% t intervals and the reading of rule (5a):
  confirmed in closed loop if PRISM's violating-window interval lies below 0 and its cost interval above 0 (the submitted direction: recalibration buys
  compliance at a cost); contradicted if either interval lies entirely on the other side of 0; otherwise not resolved on the development traces.
Development evidence. Recomputed independently by verify_recalibration.py."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402
from recalibration_study import frontier  # noqa: E402


def reading(cost_lo, cost_hi, viol_lo, viol_hi):
    if viol_lo > 0 or cost_hi < 0:
        return "contradicted in closed loop"
    if viol_hi < 0 and cost_lo > 0:
        return "confirmed in closed loop"
    return "not resolved on the development traces"


def table(run):
    plan, S, T = C.load(run)
    F = frontier(T)
    rows = []
    for d in [float(x) for x in plan["deadlines"]]:
        grid = sorted(F[(F.deadline == d) & (F.variant == "PRISM")].eps.unique())
        per = []
        for seed in sorted(S):
            sel = [s for s in S[seed]["selections"] if s["family"] == "PRISM" and float(s["deadline"]) == d]
            assert len(sel) == 1, (seed, d, sel)
            eps = float(sel[0]["param"])
            row = dict(deadline_s=d, trace=str(seed), selected_eps=eps, in_grid=any(abs(eps - g) < 1e-12 for g in grid))
            if row["in_grid"]:
                a = F[(F.variant == "PRISM") & (F.deadline == d) & (F.seed == seed) & ((F.eps - eps).abs() < 1e-12)]
                b = F[(F.variant == "PRISM, no recalibration") & (F.deadline == d) & (F.seed == seed) & ((F.eps - eps).abs() < 1e-12)]
                assert len(a) == 1 and len(b) == 1, (seed, d, eps, len(a), len(b))
                a, b = a.iloc[0], b.iloc[0]
                row.update(prism_cost=a.cost, norecal_cost=b.cost, cost_pct=100 * (a.cost / b.cost - 1), prism_viol=a.viol, norecal_viol=b.viol,
                           viol_points=a.viol - b.viol)
                per.append(row)
            rows.append(row)
        if len(per) >= 2:
            c, cl, ch = C.t_ci([r["cost_pct"] for r in per])
            v, vl, vh = C.t_ci([r["viol_points"] for r in per])
            rows.append(dict(deadline_s=d, trace="all", traces=len(per), left_out=sum(not r["in_grid"] for r in rows if r["deadline_s"] == d and r["trace"] != "all"),
                             prism_cost=sum(r["prism_cost"] for r in per) / len(per), norecal_cost=sum(r["norecal_cost"] for r in per) / len(per),
                             cost_pct=c, cost_lo=cl, cost_hi=ch, prism_viol=sum(r["prism_viol"] for r in per) / len(per),
                             norecal_viol=sum(r["norecal_viol"] for r in per) / len(per), viol_points=v, viol_lo=vl, viol_hi=vh, reading=reading(cl, ch, vl, vh)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    run, out, lab = sys.argv[1:4]
    D = table(run)
    cols = ["deadline_s", "trace", "selected_eps", "in_grid", "traces", "left_out", "prism_cost", "norecal_cost", "cost_pct", "cost_lo", "cost_hi",
            "prism_viol", "norecal_viol", "viol_points", "viol_lo", "viol_hi", "reading"]
    D = D.reindex(columns=cols)
    D.to_csv(os.path.join(out, f"{lab}d_recalibration_operating_points.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 240, "display.max_columns", 30)
    print(D.round(3).to_string(index=False))
