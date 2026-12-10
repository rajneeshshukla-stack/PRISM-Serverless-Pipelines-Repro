#!/usr/bin/env python3
"""Smoothed against unsmoothed headroom in the closed-loop retuning study of Supplementary Section S31 (Configuration A, development traces 101-105,
the stored Round-2 study outputs): per scenario, the mean over traces of PredHead+S minus PredHead in violating windows (percentage points) and of the
per-trace percentage cost difference (PredHead+S relative to PredHead), with 95% t intervals, and the traces on which smoothing lowered the violating
windows. Read from the stored week files at full precision; each family's setting is selected as closed_loop_retuning_study.py selects it (the
Round-2 rule, checked against the stored group files). Post hoc: added in cycle 3 after the audit (C3-05; cycle 2: C2-18) asked for a table that
gives this difference, which the texts cite. No simulation.
  python s31_smoothing_pairs.py <out csv>"""
import csv
import glob
import json
import os
import sys

import numpy as np
from scipy import stats

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prism-repro", "docs", "revision", "closed_loop_families_20261124")
SC = ["stationary", "growth", "bursty", "new_spike"]
FAM = {"PredHead+S": ("CMPe", "PredHead+hyst"), "PredHead": ("CMPb", "PredHead")}      # as in closed_loop_retuning_study.py
SEEDS = range(101, 106)


def selected_tests(st, seed, name):
    W = [json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(ROOT, "weeks", st, str(seed), name, "*.json"))]
    v = [w for w in W if w["week"] == "val"]
    ok = [w for w in v if w["violating_window_rate"] <= 0.02 + 1e-12]
    s = min(ok, key=lambda w: (w["cost"], w["violating_window_rate"])) if ok else min(v, key=lambda w: (w["violating_window_rate"], w["cost"]))
    g = json.load(open(os.path.join(ROOT, "groups", st, f"group_{seed}_{name}.json"), encoding="utf-8"))
    assert g["selected"] == s["param"], (st, seed, name, g["selected"], s["param"])
    T = {w["scenario"]: w for w in W if w["week"] == "test" and w["param"] == s["param"]}
    assert sorted(T) == sorted(SC), (st, seed, name, sorted(T))
    return T


def t_ci(x):
    x = np.asarray(x, float)
    h = float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))
    return float(x.mean()), float(x.mean()) - h, float(x.mean()) + h


if __name__ == "__main__":
    per = {f: {s: selected_tests(st, s, name) for s in SEEDS} for f, (st, name) in FAM.items()}
    for s in SEEDS:                                                    # the two families ran the same streams
        for sc in SC:
            assert per["PredHead+S"][s][sc]["counts_sha256"] == per["PredHead"][s][sc]["counts_sha256"], (s, sc)
    rows = []
    for sc in SC:
        dv = [100 * (per["PredHead+S"][s][sc]["violating_window_rate"] - per["PredHead"][s][sc]["violating_window_rate"]) for s in SEEDS]
        dc = [100 * (per["PredHead+S"][s][sc]["cost"] / per["PredHead"][s][sc]["cost"] - 1) for s in SEEDS]
        (v, vl, vh), (c, cl, ch) = t_ci(dv), t_ci(dc)
        rows.append(dict(scenario=sc, comparison="PredHead+S minus PredHead", traces=len(dv), viol_points=v, viol_lo=vl, viol_hi=vh,
                         cost_pct=c, cost_lo=cl, cost_hi=ch, traces_fewer=sum(x < -1e-9 for x in dv)))
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{x:.6g}" if isinstance(x, float) else x) for k, x in r.items()})
    for r in rows:
        print(f"{r['scenario']}: violating windows {r['viol_points']:+.2f} [{r['viol_lo']:+.2f}, {r['viol_hi']:+.2f}] points, cost {r['cost_pct']:+.2f}% "
              f"[{r['cost_lo']:+.2f}, {r['cost_hi']:+.2f}], fewer on {r['traces_fewer']} of {r['traces']} traces")
