#!/usr/bin/env python3
"""One table per development sweep, with the statistics of confirmatory.py (trace as unit, 95% t intervals, extended cost).

  python summarise_sweep.py <out dir> <prefix> <factor name> <level>=<run dir> [<level>=<run dir> ...] [--base=PRISM]
Writes <prefix>_means.csv (cost, violating windows, selected settings per level, deadline and family) and <prefix>_paired.csv
(base family minus each other family). Development or exploratory evidence: estimates and intervals, no decisions."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402


def one(level, run):
    plan, S, T = C.load(run)
    L = C.long_table(plan, S, T)
    L = L[L.kind != "frontier"]
    P = C.per_trace(L)
    rows = []
    for (kind, name, D), g in P.groupby(["kind", "name", "deadline"]):
        (c, cl, ch), (v, vl, vh) = C.t_ci(g.central), C.t_ci(g.viol)
        x = [s for q in S.values() for s in q["selections"] if s["family"] == name and float(s["deadline"]) == D]
        rows.append(dict(level=level, deadline_s=D, method=name, kind=kind, traces=len(g), cost=c, cost_lo=cl, cost_hi=ch, cost_published_model=g.base.mean(),
                         violating_pct=v, viol_lo=vl, viol_hi=vh, weeks_met=int(g.weeks_met.sum()), weeks=int(g.weeks.sum()), memory_2048_or_more_pct=100 * g.mem_ge_2048.mean(),
                         provisioned=g.provisioned.mean(), selected=" ".join(f"{s['param']:g}" + (f"@{s['mem']}" if s["mem"] else "") for s in x),
                         at_hard_limit=sum(s["at_hard_limit"] for s in x), compliant_on_validation=sum(s["compliant"] for s in x)))
    return plan, P, rows


def main(out, prefix, factor, levels, base):
    means, pairs = [], []
    for level, run in levels:
        plan, P, rows = one(level, run)
        means += rows
        names = [n for n in P[P.kind == "selected"].name.unique() if n != base]
        for D in sorted(P.deadline.unique()):
            a = P[(P.kind == "selected") & (P.name == base) & (P.deadline == D)].set_index("seed").sort_index()
            for kind, ns in (("selected", names), ("reference", list(P[P.kind == "reference"].name.unique()))):
                for n in ns:
                    b = P[(P.kind == kind) & (P.name == n) & (P.deadline == D)].set_index("seed").sort_index()
                    if len(a) < 2 or list(a.index) != list(b.index):
                        continue
                    dc, dv = 100 * (a.central / b.central - 1), a.viol - b.viol
                    (c, cl, ch), (v, vl, vh) = C.t_ci(dc), C.t_ci(dv)
                    pairs.append({"level": level, "deadline_s": D, "base": base, "comparator": n, "traces": len(dc), "cost_pct": c, "cost_lo": cl, "cost_hi": ch, "viol_points": v,
                                  "viol_lo": vl, "viol_hi": vh, "traces_cheaper": int((dc < 0).sum()), "traces_fewer": int((dv < -1e-9).sum()), "base_weeks_met": int(a.weeks_met.sum()),
                                  "comparator_weeks_met": int(b.weeks_met.sum()), "weeks": int(a.weeks.sum())})
    M, Q = (pd.DataFrame(x).rename(columns=dict(level=factor)) for x in (means, pairs))
    M.to_csv(os.path.join(out, f"{prefix}_means.csv"), index=False, lineterminator="\n", float_format="%.6g")
    Q.to_csv(os.path.join(out, f"{prefix}_paired.csv"), index=False, lineterminator="\n", float_format="%.6g")
    return M, Q


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    M, Q = main(a[0], a[1], a[2], [x.split("=", 1) for x in a[3:]], o.get("base", "PRISM"))
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 60)
    f = a[2]
    print(M[[f, "deadline_s", "method", "kind", "cost", "violating_pct", "weeks_met", "weeks", "memory_2048_or_more_pct", "selected"]].round(2).to_string(index=False))
    print(Q[[f, "deadline_s", "comparator", "cost_pct", "cost_lo", "cost_hi", "viol_points", "viol_lo", "viol_hi", "base_weeks_met", "comparator_weeks_met"]].round(2).to_string(index=False))
