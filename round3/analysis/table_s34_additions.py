#!/usr/bin/env python3
"""The three results that Table S34 left out, re-aggregated from stored rows (R3-Maj-05). No simulation.
(1) closed-loop violating windows under the unseen spike, every family: from R3-T03 (closed_loop_retuning_study.py);
(2) every family's compliance when the spike schedule shifts (fast simulator, development traces, Windows);
(3) PRISM's paired differences under scikit-learn 1.8.0 and 1.9.1, on Windows and on Linux.
  python table_s34_additions.py <tables dir>"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

REV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prism-repro", "docs", "revision")
OUT = sys.argv[1]
SC = ["stationary", "growth", "bursty", "new_spike"]
NAME = {"PredHead+hyst": "PredHead+S", "QuantProv_q90": "QuantProv-q90", "QuantProv_q99": "QuantProv-q99", "OnDemand": "On-demand"}


def half(x):
    x = np.asarray(x, float)
    return float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


# (1)
m = pd.read_csv(os.path.join(OUT, "R3-T03b_test_means.csv"))
d = pd.read_csv(os.path.join(OUT, "R3-T03c_paired_differences.csv"))
d = d[d.scenario == "new_spike"].rename(columns=dict(
    comparator="family", cost_pct="prism_minus_family_cost_pct", cost_half_width="paired_cost_half_width",
    violating_points="prism_minus_family_points", violating_half_width="paired_points_half_width"))
a = m[m.scenario == "new_spike"].merge(d[["family", "prism_minus_family_cost_pct", "paired_cost_half_width", "prism_minus_family_points",
                                          "paired_points_half_width", "traces_prism_fewer"]], how="left", on="family")
a.to_csv(os.path.join(OUT, "R3-T04a_closed_loop_unseen_spike.csv"), index=False, lineterminator="\n")
# (2)
rows = [json.loads(x) for s in range(101, 106) for x in open(os.path.join(REV, "technical_pass_20261122", "shifted_triggers", f"rows_{s}.jsonl"))]
R = pd.DataFrame(rows)
R["key"] = R.family + "|" + R.spec.map(lambda s: json.dumps({k: v for k, v in s.items() if k != "param"}, sort_keys=True))
sel = []
for (seed, key), g in R[R.week == "val"].groupby(["seed", "key"]):
    ok = g[g.violating_window_rate <= 0.02 + 1e-12]
    s = ok.sort_values(["cost", "violating_window_rate"]).iloc[0] if len(ok) else g.sort_values(["violating_window_rate", "cost"]).iloc[0]
    t = R[(R.seed == seed) & (R.key == key) & (R.week == "test") & (R.scenario == "shifted_triggers")]
    t = t[t.param == s.param] if s.param == s.param and s.param is not None else t
    assert len(t) == 1, (seed, key, len(t))
    sel.append(dict(seed=seed, family=NAME.get(s.family, s.family), selected=s.param, cost=t.cost.iloc[0], viol=100 * t.violating_window_rate.iloc[0]))
S = pd.DataFrame(sel)
fams = ["PRISM", "QuantProv-q90", "QuantProv-q99", "PredHead+S", "PredHead", "Reactive", "Static", "Scheduled", "On-demand"]
pr = S[S.family == "PRISM"].set_index("seed")
out = []
for f in fams:
    x = S[S.family == f].set_index("seed").sort_index()
    q = dict(family=f, mean_cost_usd=round(x.cost.mean(), 0), mean_violating_pct=round(x.viol.mean(), 2), violating_half_width=round(half(x.viol), 2),
             traces_meeting_2pct=int((x.viol <= 2 + 1e-9).sum()), traces=len(x))
    if f != "PRISM":
        dc, dv = 100 * (pr.cost / x.cost - 1), pr.viol - x.viol
        q.update(prism_minus_family_cost_pct=round(dc.mean(), 1), cost_half_width=round(half(dc), 1), prism_minus_family_points=round(dv.mean(), 2),
                 points_half_width=round(half(dv), 2))
    out.append(q)
B = pd.DataFrame(out)
B.to_csv(os.path.join(OUT, "R3-T04b_shifted_triggers_all_families.csv"), index=False, lineterminator="\n")
# (3)
out = []
for plat, folder in (("Windows", "table6_versions"), ("Linux", "table6_versions/linux_20261124")):
    J = {v: json.load(open(os.path.join(REV, folder, f"table6_sklearn_{v}.json")))["per_seed"] for v in ("1.8.0", "1.9.1")}
    for comp in ("QuantProv_q90", "PredHead+hyst", "PredHead"):
        for sc in SC:
            q = dict(platform=plat, comparator=NAME.get(comp, comp), scenario=sc)
            for v, P in J.items():
                dc = [100 * (P[s]["PRISM"]["test"][sc]["cost"] / P[s][comp]["test"][sc]["cost"] - 1) for s in P]
                dv = [100 * (P[s]["PRISM"]["test"][sc]["viol"] - P[s][comp]["test"][sc]["viol"]) for s in P]
                q.update({f"cost_pct_{v}": round(np.mean(dc), 1), f"cost_half_{v}": round(half(dc), 1), f"cost_excl_0_{v}": bool(abs(np.mean(dc)) > half(dc)),
                          f"points_{v}": round(np.mean(dv), 2), f"points_half_{v}": round(half(dv), 2)})
            q["cost_reading_changes"] = q["cost_excl_0_1.8.0"] != q["cost_excl_0_1.9.1"]
            out.append(q)
Cc = pd.DataFrame(out)
Cc.to_csv(os.path.join(OUT, "R3-T04c_library_versions_paired.csv"), index=False, lineterminator="\n")
for n, x in (("R3-T04a", a), ("R3-T04b", B), ("R3-T04c", Cc)):
    print("\n##", n)
    print(x.to_string(index=False))
