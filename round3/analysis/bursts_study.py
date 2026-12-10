#!/usr/bin/env python3
"""Unseen bursts at set distances from the known spikes, on other days, and irregular (R2-Maj-18). Development traces; exploratory.
  python bursts_study.py <out dir> <label> <run dir> [<run dir> ...]
Per scenario: each tuned rule's cost and violating windows (<label>a); PRISM against each rule, and each rule against its unsmoothed twin (<label>b).
If PRISM's advantage over the unsmoothed rules shrinks as the new burst moves away from a known spike, it came from retained capacity, not adaptation."""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402

TWINS = [("PRISM", "PRISM, no smoothing"), ("QuantProv-q90", "QuantProv-q90, no smoothing"), ("PredHead+S", "PredHead")]

if __name__ == "__main__":
    out, lab, runs = sys.argv[1], sys.argv[2], sys.argv[3:]
    A, B = [], []
    for run in runs:
        plan, S, T = C.load(run)
        src = plan["source"]["base"]
        L = C.long_table(plan, S, T)
        L = L[L.kind == "selected"]
        names = sorted(L.name.unique())
        for sc in plan["scenarios"]:
            P = C.per_trace(L[L.scenario == sc])
            for (n, d), g in P.groupby(["name", "deadline"]):
                (c, cl, ch), (v, vl, vh) = C.t_ci(g.central), C.t_ci(g.viol)
                A.append(dict(workload=src, scenario=sc, deadline_s=d, method=n, traces=len(g), cost=c, cost_lo=cl, cost_hi=ch, violating_pct=v, viol_lo=vl, viol_hi=vh,
                              weeks_met=int(g.weeks_met.sum())))
            pairs = [(f"PRISM vs {n}", "PRISM", n) for n in names if n != "PRISM"] + [(f"{a} vs {b}", a, b) for a, b in TWINS if a in names and b in names]
            pairs = list(dict.fromkeys(pairs))         # "PRISM vs PRISM, no smoothing" is in both lists; keep it once
            for lab2, a, b in pairs:
                for d in sorted(P.deadline.unique()):
                    x, y = (P[(P.name == n) & (P.deadline == d)].set_index("seed").sort_index() for n in (a, b))
                    if len(x) < 2 or list(x.index) != list(y.index):
                        continue
                    (c, cl, ch), (v, vl, vh) = C.t_ci(100 * (x.central / y.central - 1)), C.t_ci(x.viol - y.viol)
                    B.append(dict(workload=src, scenario=sc, deadline_s=d, comparison=lab2, traces=len(x), cost_pct=c, cost_lo=cl, cost_hi=ch, viol_points=v, viol_lo=vl, viol_hi=vh,
                                  traces_fewer=int(((x.viol - y.viol) < -1e-9).sum())))
    A, B = pd.DataFrame(A), pd.DataFrame(B)
    A.to_csv(os.path.join(out, f"{lab}a_bursts_means.csv"), index=False, lineterminator="\n", float_format="%.6g")
    B.to_csv(os.path.join(out, f"{lab}b_bursts_paired.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 230, "display.max_columns", 30, "display.max_rows", 400)
    print(B[B.comparison.str.contains("no smoothing|PredHead$")].round(2).to_string(index=False))
