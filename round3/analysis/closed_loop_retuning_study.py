#!/usr/bin/env python3
"""The closed-loop retuning of seven baseline families, assembled in full from its stored week files (R4-Maj-03, R3-Maj-05).

Configuration A, closed-loop event-level simulator, development traces 101-105, Linux, commit 8030df7 (Round 2). No
simulation: every number is re-aggregated here from docs/revision/closed_loop_{families,kappa}_20261124/weeks, not copied
from the Round-2 analysis. The stored group files are used only to check the selections.
  python closed_loop_retuning_study.py <out dir>"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prism-repro")
REV = os.path.join(ROOT, "docs", "revision")
sys.path.insert(0, os.path.join(ROOT, "src"))
from prism_repro.experiment import GRIDS, GRIDS_WIDE  # noqa: E402

OUT = sys.argv[1]
SC = ["stationary", "growth", "bursty", "new_spike"]
SRC = {"PRISM": ("closed_loop_kappa_20261124", "K", "PRISM", "PRISM"),
       "QuantProv-q90": ("closed_loop_families_20261124", "CMPe", "QuantProv_q90", "QuantProv"),
       "Reactive": ("closed_loop_families_20261124", "CMPe", "Reactive", "Reactive"),
       "PredHead+S": ("closed_loop_families_20261124", "CMPe", "PredHead+hyst", "PredHead"),
       "PredHead": ("closed_loop_families_20261124", "CMPb", "PredHead", "PredHead"),
       "QuantProv-q99": ("closed_loop_families_20261124", "CMPb", "QuantProv_q99", "QuantProv"),
       "Static": ("closed_loop_families_20261124", "CMPb", "Static", "Static"),
       "Scheduled": ("closed_loop_families_20261124", "CMPb", "Scheduled", "Scheduled"),
       "On-demand": ("closed_loop_families_20261124", "OD", "OnDemand", None)}


def t_half(x):
    x = np.asarray(x, float)
    return float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


val, test, sel = [], [], []
for fam, (folder, st, name, grid) in SRC.items():
    for seed in range(101, 106):
        d = os.path.join(REV, folder, "weeks", st, str(seed), name)
        W = [json.load(open(p)) for p in glob.glob(os.path.join(d, "*.json"))]
        v = sorted((w for w in W if w["week"] == "val"), key=lambda w: w["param"])
        if v:                                                     # apply the Round-2 selection rule again
            ok = [w for w in v if w["violating_window_rate"] <= 0.02 + 1e-12]
            s = min(ok, key=lambda w: (w["cost"], w["violating_window_rate"])) if ok else min(v, key=lambda w: (w["violating_window_rate"], w["cost"]))
            g = json.load(open(os.path.join(REV, folder, "groups", st, f"group_{seed}_{name}.json")))
            assert g["selected"] == s["param"], (fam, seed, g["selected"], s["param"])
            ps = [w["param"] for w in v]
            sel.append(dict(family=fam, trace=seed, grid=f"{GRIDS[grid][0]}-{GRIDS[grid][-1]} ({len(GRIDS[grid])} values)",
                            values_added=", ".join(str(p) for p in ps if p not in GRIDS[grid]) or "none", selected=s["param"],
                            at_grid_edge=s["param"] in (ps[0], ps[-1]), val_cost_usd=round(s["cost"], 1),
                            val_violating_pct=round(100 * s["violating_window_rate"], 2), val_compliant=bool(ok)))
            val += [dict(family=fam, trace=seed, parameter=w["param"], cost_usd=round(w["cost"], 1),
                         violating_pct=round(100 * w["violating_window_rate"], 2), selected=w["param"] == s["param"]) for w in v]
        for w in W:
            if w["week"] == "test" and (not v or w["param"] == s["param"]):
                test.append(dict(family=fam, trace=seed, scenario=w["scenario"], parameter=w["param"], cost_usd=w["cost"],
                                 violating_pct=100 * w["violating_window_rate"], counts=w["counts_sha256"]))
T = pd.DataFrame(test)
assert len(T) == 9 * 5 * 4 and T.groupby(["trace", "scenario"]).counts.nunique().eq(1).all(), "weeks missing or streams differ"
A = []
for fam in SRC:
    for sc in SC + ["all four"]:
        x = T[T.family == fam]
        x = x[x.scenario == sc] if sc != "all four" else x.groupby("trace", as_index=False)[["cost_usd", "violating_pct"]].mean()
        raw = T[(T.family == fam) & ((T.scenario == sc) | (sc == "all four"))]
        A.append(dict(family=fam, scenario=sc, mean_cost_usd=round(x.cost_usd.mean(), 1), cost_half_width=round(t_half(x.cost_usd), 1),
                      mean_violating_pct=round(x.violating_pct.mean(), 2), violating_half_width=round(t_half(x.violating_pct), 2),
                      weeks_meeting_2pct=int((raw.violating_pct <= 2 + 1e-9).sum()), weeks=len(raw)))
D = []
piv = {m: T.pivot_table(index=["trace", "scenario"], columns="family", values=m) for m in ("cost_usd", "violating_pct")}
for fam in SRC:
    if fam == "PRISM":
        continue
    for sc in SC + ["all four"]:
        c, v = (piv[m].unstack("scenario") for m in ("cost_usd", "violating_pct"))
        if sc == "all four":
            cp, cf = c["PRISM"].mean(axis=1), c[fam].mean(axis=1)
            dv = v["PRISM"].mean(axis=1) - v[fam].mean(axis=1)
        else:
            cp, cf, dv = c["PRISM"][sc], c[fam][sc], v["PRISM"][sc] - v[fam][sc]
        dc = 100 * (cp / cf - 1)
        hc, hv = t_half(dc), t_half(dv)
        D.append(dict(comparator=fam, scenario=sc, cost_pct=round(dc.mean(), 2), cost_half_width=round(hc, 2),
                      cost_interval_excludes_0=bool(abs(dc.mean()) > hc), traces_prism_cheaper=int((dc < 0).sum()),
                      violating_points=round(dv.mean(), 2), violating_half_width=round(hv, 2),
                      violating_interval_excludes_0=bool(abs(dv.mean()) > hv), traces_prism_fewer=int((dv < -1e-9).sum())))
P = T.assign(cost_usd=T.cost_usd.round(1), violating_pct=T.violating_pct.round(2)).pivot_table(
    index=["family", "trace", "parameter"], columns="scenario", values=["cost_usd", "violating_pct"], dropna=True)
P = T.assign(cell=[f"{c:,.1f} / {v:.2f}" for c, v in zip(T.cost_usd, T.violating_pct)]).pivot(index=["family", "trace"], columns="scenario", values="cell")[SC].reset_index()
P = P.merge(pd.DataFrame(sel)[["family", "trace", "selected"]], how="left", on=["family", "trace"])
order = {f: i for i, f in enumerate(SRC)}
P = P.sort_values(["family", "trace"], key=lambda s: s.map(order) if s.name == "family" else s)
for name, df in (("R3-T03a_selections", pd.DataFrame(sel)), ("R3-T03b_test_means", pd.DataFrame(A)), ("R3-T03c_paired_differences", pd.DataFrame(D)),
                 ("R3-T03d_per_trace_cost_and_violating", P[["family", "trace", "selected", *SC]]), ("R3-T03e_validation_frontiers", pd.DataFrame(val))):
    df.to_csv(os.path.join(OUT, name + ".csv"), index=False, lineterminator="\n")
    print(f"\n## {name} ({len(df)} rows)")
    if not name.startswith("R3-T03e"):
        print(df.to_string(index=False))
