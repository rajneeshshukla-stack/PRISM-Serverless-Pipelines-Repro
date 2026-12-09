#!/usr/bin/env python3
"""Configuration contrast (PROTOCOL_v3, section 9): the same comparisons under Configuration A and Configuration B on the same traces.

  python round3/analysis/configuration_contrast.py <run dir B> <run dir A> <out dir> [--prefix=R3-A0] [--incomplete=yes]
For every primary and secondary comparison and deadline: PRISM's paired difference under A and under B on the traces that both runs hold, and the
per-trace change B minus A with a 95% t interval over those traces. Also each tuned family's cost, violating windows and memory under both.
Prespecified secondary: estimates and intervals, no decisions."""
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402


def per_trace(run, seeds):
    plan, S, T = C.load(run)
    return plan, C.per_trace(C.long_table(plan, {s: S[s] for s in seeds}, {k: v for k, v in T.items() if k[0] in seeds}))


if __name__ == "__main__":
    b, a, out = sys.argv[1:4]
    o = dict(x[2:].split("=", 1) for x in sys.argv[4:])
    (pb, Sb, Tb), (pa, Sa, Ta) = C.load(b), C.load(a)
    for plan, S, T in ((pb, Sb, Tb), (pa, Sa, Ta)):
        comp = C.completeness(plan, S, T)
        if o.get("incomplete") != "yes" and (comp["missing_traces"] or comp["test_weeks_found"] != comp["expected_test_weeks"] or not comp["one_plan_and_code"]):
            raise SystemExit(f"{plan['name']} is incomplete: " + json.dumps({k: v for k, v in comp.items() if k != "stamps"}))
    seeds = sorted(set(Sa) & set(Sb))
    (_, PB), (_, PA) = per_trace(b, seeds), per_trace(a, seeds)
    rows = []
    for D in [float(d) for d in pb["deadlines"] if float(d) in [float(x) for x in pa["deadlines"]]]:
        for cid, comp in C.PRIMARY + C.SECONDARY:
            got = {}
            for cfg, P in (("A", PA), ("B", PB)):
                s = P[(P.kind == "selected") & (P.deadline == D)]
                x, y = (s[s.name == n].set_index("seed").sort_index() for n in ("PRISM", comp))
                if len(x) == len(y) == len(seeds):
                    got[cfg] = (100 * (x.central / y.central - 1), x.viol - y.viol)
            if len(got) < 2:
                continue
            r = dict(comparison=cid, comparator=comp, deadline_s=D, traces=len(seeds))
            for cfg in "AB":
                (m, lo, hi), (v, vl, vh) = C.t_ci(got[cfg][0]), C.t_ci(got[cfg][1])
                r.update({f"cost_pct_{cfg}": m, f"cost_lo_{cfg}": lo, f"cost_hi_{cfg}": hi, f"viol_points_{cfg}": v, f"viol_lo_{cfg}": vl, f"viol_hi_{cfg}": vh,
                          f"cost_call_{cfg}": C.cost_label(lo, hi), f"viol_call_{cfg}": C.viol_label(vl, vh)})
            (m, lo, hi), (v, vl, vh) = C.t_ci(got["B"][0] - got["A"][0]), C.t_ci(got["B"][1] - got["A"][1])
            r.update(cost_change_B_minus_A=m, cost_change_lo=lo, cost_change_hi=hi, viol_change_B_minus_A=v, viol_change_lo=vl, viol_change_hi=vh,
                     calls_differ=(r["cost_call_A"] != r["cost_call_B"]) or (r["viol_call_A"] != r["viol_call_B"]))
            rows.append(r)
    Q = pd.DataFrame(rows)
    fam = []
    for cfg, P in (("A", PA), ("B", PB)):
        g = P[P.kind != "frontier"].groupby(["kind", "name", "deadline"])
        fam.append(g.agg(traces=("seed", "size"), cost=("central", "mean"), viol=("viol", "mean"), weeks_met=("weeks_met", "sum"), weeks=("weeks", "sum"),
                         mem_ge_2048=("mem_ge_2048", "mean")).reset_index().assign(configuration=cfg))
    F = pd.concat(fam, ignore_index=True)
    pre = o.get("prefix", "R3-A0")
    Q.to_csv(os.path.join(out, f"{pre}_paired_A_and_B.csv"), index=False, lineterminator="\n", float_format="%.6g")
    F.to_csv(os.path.join(out, f"{pre}_family_means_A_and_B.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(f"{len(seeds)} traces in both runs")
    print(Q[["comparison", "comparator", "deadline_s", "cost_pct_A", "cost_pct_B", "cost_change_B_minus_A", "cost_change_lo", "cost_change_hi", "viol_points_A", "viol_points_B",
             "calls_differ"]].round(2).to_string(index=False))
