#!/usr/bin/env python3
"""Configuration A, C1-C3 under the extended billing model (R2-Maj-14, R2-Maj-24, R2-Min-18). Historical reanalysis.

The Round-2 runs stored no per-epoch schedules, so the 350 test weeks (seeds 106-130, the settings selected then) are run
again with the same code path, split, seeds and settings. A week counts only if cost, violating-window rate, attainment,
cold-start ratio, overflow share and p99 equal the stored values exactly; one mismatch stops the analysis. Nothing is
selected again: this re-costs what was reported and is not fresh confirmation.
  python historical_recost.py run <work dir> [--workers=4]          # Windows, where C1-C3 ran
  python historical_recost.py analyse <work dir> <out dir>"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402
from prism_r3 import REPO, runs  # noqa: E402

OLD = os.path.join(REPO, "prism-repro/docs/revision/confirmatory_20261122/run")
SETS = {"C1C2": (14.5, ("stationary", "growth", "bursty", "new_spike"), {"PRISM": "PRISM", "QuantProv_q90": "QuantProv-q90", "Reactive": "Reactive"}),
        "C3": (12.0, ("stationary",), {"PRISM": "PRISM", "MemAdapt_q90": "MemAdapt-q90"})}
KEYS = ("cost", "violating_window_rate", "record_attainment", "cold_start_ratio", "overflow_share", "p99_latency")


def one(seed, out):
    t = runs.TraceData.build(seed, runs.COLD_SPLIT)
    cfg, rows, arrays = runs.make_cfg(), [], {}
    for sc in SETS["C1C2"][1]:
        w = t.world(cfg, "test", sc)
        for st, (D, scs, fams) in SETS.items():
            if sc not in scs:
                continue
            for old_name, fam in fams.items():
                g = json.load(open(os.path.join(OLD, "groups", st, f"group_{seed}_{old_name}.json")))
                stored = next(x for x in g["tests"] if x["scenario"] == sc)
                r, a = runs.execute(t, cfg, w, "test", sc, dict(family=fam, param=g["selected"], mem=1024 if fam in ("QuantProv-q90", "Reactive") else None, deadline=D))
                o = r["outcome"][f"{D:g}"]
                now = dict(cost=r["cost"], violating_window_rate=o["violating_window_rate"], record_attainment=o["record_attainment"],
                           cold_start_ratio=r["cold_start_ratio"], overflow_share=r["overflow_share"], p99_latency=r["p99_latency"])
                rows.append(dict(set=st, seed=seed, scenario=sc, deadline=D, name=fam, param=g["selected"], exact={k: now[k] == stored[k] for k in KEYS},
                                 stored={k: stored[k] for k in KEYS}, now=now, row=r))
                arrays.update({f"{st}|{sc}|{fam}|{k}": a[k] for k in ("P", "mem")})
    np.savez_compressed(os.path.join(out, f"schedules_{seed}.npz"), **arrays)
    with open(os.path.join(out, f"weeks_{seed}.json"), "w", newline="\n") as f:
        json.dump(rows, f)
    return seed, len(rows), sum(not all(x["exact"].values()) for x in rows)


def run(out, workers):
    os.makedirs(out, exist_ok=True)
    todo = [s for s in range(106, 131) if not os.path.exists(os.path.join(out, f"weeks_{s}.json"))]
    with ProcessPoolExecutor(workers, max_tasks_per_child=3) as ex:
        for f in as_completed([ex.submit(one, s, out) for s in todo]):
            print(time.strftime("%H:%M:%S"), "seed %d: %d weeks, %d not exact" % f.result(), flush=True)


def analyse(work, out):
    R = [x for s in range(106, 131) for x in json.load(open(os.path.join(work, f"weeks_{s}.json")))]
    bad = [x for x in R if not all(x["exact"].values())]
    print(f"{len(R)} weeks regenerated, {len(bad)} differ from the stored values")
    if len(R) != 350 or bad:
        raise SystemExit("not analysed: the regeneration is incomplete or not exact")
    L = pd.DataFrame([dict(set=x["set"], seed=x["seed"], scenario=x["scenario"], deadline=x["deadline"], name=x["name"], viol=100 * x["now"]["violating_window_rate"],
                           **{lv: C.cost_of(x["row"], lv) for lv in C.LEVELS}, **{f"{p}_{lv}": x["row"]["ext_parts"][lv][p] for lv in ("lower", "central", "upper")
                                                                                 for p in ("activation", "init", "recycling", "rounding")},
                           switches=x["row"]["ext_parts"]["memory_switches"], added=x["row"]["ext_parts"]["environments_added"],
                           orch=x["row"]["orchestration"]["duration"] + x["row"]["orchestration"]["requests"], mem2048=sum(v for m, v in x["row"]["mem_share"].items() if int(m) >= 2048)) for x in R])
    rows, raw = [], {}
    for cid, st, comp in (("C1", "C1C2", "QuantProv-q90"), ("C2", "C1C2", "Reactive"), ("C3", "C3", "MemAdapt-q90")):
        a, b = (L[(L.set == st) & (L.name == n)].groupby("seed")[C.LEVELS + ["viol"]].mean() for n in ("PRISM", comp))
        dv = a.viol - b.viol
        (mv, vl, vh) = C.t_ci(dv)
        for lv in ("base", "lower", "central", "upper"):
            dc = 100 * (a[lv] / b[lv] - 1)
            m, lo, hi = C.t_ci(dc)
            bl, bh = C.boot_ci(dc)
            if lv in ("base", "central"):
                raw.setdefault(lv, []).append((cid, dc, dv))
            rows.append(dict(comparison=cid, comparator=comp, cost_level=lv, traces=len(dc), prism_cost=a[lv].mean(), comparator_cost=b[lv].mean(), mean_of_trace_percentages=m, lo=lo, hi=hi,
                             boot_lo=bl, boot_hi=bh, percentage_of_mean_costs=100 * (a[lv].mean() / b[lv].mean() - 1), p=C.p_zero(dc), equivalence_p=C.p_tost(dc, C.COST_MARGIN),
                             call=C.cost_label(lo, hi), viol_points=mv, viol_lo=vl, viol_hi=vh, viol_p=C.p_zero(dv), viol_equivalence_p=C.p_tost(dv, C.VIOL_MARGIN), viol_call=C.viol_label(vl, vh)))
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(out, "R3-T10a_C1_C3_extended_billing.csv"), index=False, lineterminator="\n", float_format="%.6g")
    H = []
    for lv, q in raw.items():
        for what, i, margin in (("cost", 1, C.COST_MARGIN), ("violating windows", 2, C.VIOL_MARGIN)):
            p, e = [C.p_zero(x[i]) for x in q], [C.p_tost(x[i], margin) for x in q]
            conf = 1 - C.ALPHA / 3
            for (cid, *d), a, b, c2, d2 in zip(q, p, C.holm(p), e, C.holm(e)):
                m, lo, hi = C.t_ci(d[i - 1], conf)
                H.append(dict(cost_level=lv, endpoint=what, comparison=cid, p=a, p_holm=b, equivalence_p=c2, equivalence_p_holm=d2, simultaneous_confidence=conf, estimate=m, lo=lo, hi=hi))
    H = pd.DataFrame(H)
    H.to_csv(os.path.join(out, "R3-T10b_C1_C3_holm.csv"), index=False, lineterminator="\n", float_format="%.6g")
    g = L.groupby(["set", "name"])
    S = pd.DataFrame({**{f"{p}_{lv}_pct": 100 * g[f"{p}_{lv}"].sum() / g["base"].sum() for lv in ("lower", "central", "upper") for p in ("activation", "init", "recycling", "rounding")},
                      **{f"total_{lv}_pct": 100 * (g[lv].sum() / g["base"].sum() - 1) for lv in ("lower", "central", "upper")}, "environments_added": g["added"].mean(),
                      "memory_switches_per_week": g["switches"].mean(), "orchestration_usd": g["orch"].mean(), "orchestration_pct_of_base": 100 * g["orch"].sum() / g["base"].sum()}).reset_index()
    S.to_csv(os.path.join(out, "R3-T10c_C1_C3_billing_components.csv"), index=False, lineterminator="\n", float_format="%.4g")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(T.to_string(index=False), "\n", H.to_string(index=False), "\n", S.T.to_string())


if __name__ == "__main__":
    o = dict(a[2:].split("=") for a in sys.argv[2:] if a.startswith("--"))
    run(sys.argv[2], int(o.get("workers", 4))) if sys.argv[1] == "run" else analyse(sys.argv[2], sys.argv[3])
