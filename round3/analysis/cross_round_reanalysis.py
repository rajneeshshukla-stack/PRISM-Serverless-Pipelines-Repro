#!/usr/bin/env python3
"""Reanalyses RA-1, RA-2, RA-3 and RA-5 of the cross-round regression phase (round3/protocol/reading_rules_cross_round.md).

Post hoc descriptions of outputs that already exist (the held-out runs confirmatory_B and confirmatory_A, written by the frozen runner at
460e662). Nothing is selected, tuned or decided; no simulation is run. Computed from the raw per-epoch and per-window arrays (*.npz) and
from selection.json; verify_cross_round_reanalysis.py recomputes every table from the JSON fields instead.

  RA-1  PRISM's cold-hit estimate kappa in its validation-selected test runs: mean, and share of epochs at the floor 0.1
  RA-2  severity and persistence of violating windows (attainment < 0.99) of every family's validation-selected test runs
  RA-3  risk budget against violating windows: PRISM's validation rate per eps (selection.json grid rows) against the four test weeks of
        the same eps (test frontier); 95% prediction interval from the validation rates; coverage; operator bound
  RA-5  what PRISM reduces to under Configuration B: share of epochs whose capacity is the unconstrained cost minimum ('free'), share in
        which the applied capacity exceeds the optimiser's (smoothing), memory sizes

  python cross_round_reanalysis.py <runs root (V38/03_runs)> <out dir>
Writes R3X-T03..R3X-T06 CSV files. Statistics: trace as unit, 95% t intervals over traces (scipy t), pooled shares where stated."""
import csv
import glob
import json
import math
import os
import sys

import numpy as np
from scipy import stats

FLOOR = 0.1          # PRISM's default cold-hit floor (PrismConfig.kappa_clip[0])
THR = 0.99           # record-level attainment that makes a window compliant
TARGET = 0.02        # violating-window target


def tci(x):
    x = np.asarray(x, float)
    n = len(x)
    m = float(x.mean())
    if n < 2:
        return m, float("nan"), float("nan")
    h = float(stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / math.sqrt(n))
    return m, m - h, m + h


def traces(run):
    return sorted(d for d in os.listdir(run) if d.isdigit())


def weeks(run, seed):
    out = []
    for f in sorted(glob.glob(os.path.join(run, seed, "test_*.json"))):
        sc = os.path.basename(f)[5:-5]
        out.append((sc, json.load(open(f, encoding="utf-8")), np.load(f[:-5] + ".npz")))
    return out


def selected(runs_json, family, D):
    role = f"selected|{family}|{D:g}"
    hit = [r for r in runs_json["runs"] if role in (r.get("roles") or [])]
    return hit[0] if hit else None


def runs_of(mask):
    out, n = [], 0
    for v in mask:
        if v:
            n += 1
        elif n:
            out.append(n)
            n = 0
    if n:
        out.append(n)
    return out


def ra1_ra5(root, out):
    rows1, rows5 = [], []
    for cfg, run in (("B", "confirmatory_B"), ("A", "confirmatory_A")):
        path = os.path.join(root, run)
        for D in (14.5, 12.0):
            per1, per5 = [], []
            for s in traces(path):
                km, kf, fr, sm, m2 = [], [], [], [], []
                for sc, J, Z in weeks(path, s):
                    r = selected(J, "PRISM", D)
                    if r is None:
                        continue
                    k32 = Z[r["run"] + "|kappa"]                  # stored as float32: the floor is float32(0.1), not 0.1
                    k = k32.astype(float)
                    km.append(k.mean())
                    kf.append(float(np.mean(k32 <= np.float32(FLOOR))))
                    if r["run"] + "|free" in Z.files:
                        fr.append(float(np.mean(Z[r["run"] + "|free"])))
                        P, Popt = Z[r["run"] + "|P"], Z[r["run"] + "|P_opt"]
                        sm.append(float(np.mean(np.any(P > Popt, axis=1))))
                    mem = Z[r["run"] + "|mem"]
                    m2.append(float(np.mean(mem >= 2048)))
                if km:
                    per1.append((s, np.mean(km), np.mean(kf), len(km)))
                    if fr:
                        per5.append((s, np.mean(fr), np.mean(sm), np.mean(m2), len(fr)))
            if per1:
                a, b = tci([p[1] for p in per1]), tci([p[2] for p in per1])
                rows1.append(dict(configuration=cfg, deadline_s=D, traces=len(per1), weeks=sum(p[3] for p in per1),
                                  kappa_mean=a[0], kappa_mean_lo=a[1], kappa_mean_hi=a[2],
                                  floor_share_pct=100 * b[0], floor_share_lo=100 * b[1], floor_share_hi=100 * b[2],
                                  floor_share_min_trace_pct=100 * min(p[2] for p in per1), floor_share_max_trace_pct=100 * max(p[2] for p in per1)))
            if per5:
                a, b, c = (tci([p[i] for p in per5]) for i in (1, 2, 3))
                rows5.append(dict(configuration=cfg, deadline_s=D, traces=len(per5), weeks=sum(p[4] for p in per5),
                                  capacity_is_cost_minimum_pct=100 * a[0], lo=100 * a[1], hi=100 * a[2],
                                  budget_binding_pct=100 * (1 - a[0]), smoothing_raised_pct=100 * b[0], smoothing_lo=100 * b[1], smoothing_hi=100 * b[2],
                                  memory_2048_or_more_pct=100 * c[0]))
    write(os.path.join(out, "R3X-T03_kappa_heldout.csv"), rows1)
    write(os.path.join(out, "R3X-T06_capacity_rule_heldout.csv"), rows5)
    return rows1, rows5


def ra2(root, out):
    path = os.path.join(root, "confirmatory_B")
    fams = ["PRISM", "QuantProv-q90", "MemAdapt-q90", "Reactive", "PredHead+S", "PRISM+screen"]
    rows, detail = [], []
    for D in (14.5, 12.0):
        key = f"att_{D:g}"
        for fam in fams:
            per_trace_rate, n_viol, n_iso, n_ge98, n_lt95, longest, worst, met, nweeks = [], 0, 0, 0, 0, [], [], 0, 0
            for s in traces(path):
                rates = []
                for sc, J, Z in weeks(path, s):
                    r = selected(J, fam, D)
                    if r is None:
                        continue
                    att = Z[r["run"] + "|" + key].astype(float)
                    viol = att < THR - 1e-12
                    rs = runs_of(viol)
                    rate = float(viol.mean())
                    rates.append(rate)
                    nweeks += 1
                    met += rate <= TARGET + 1e-12
                    n_viol += int(viol.sum())
                    n_iso += sum(1 for x in rs if x == 1)
                    n_ge98 += int(np.sum(viol & (att >= 0.98)))
                    n_lt95 += int(np.sum(viol & (att < 0.95)))
                    longest.append(max(rs) if rs else 0)
                    worst.append(float(att.min()))
                    detail.append(dict(deadline_s=D, family=fam, seed=s, scenario=sc, run=r["run"], windows=len(att), violating=int(viol.sum()),
                                       violating_rate=rate, runs=len(rs), longest_run=max(rs) if rs else 0, isolated=sum(1 for x in rs if x == 1),
                                       worst_attainment=float(att.min()), violating_ge98=int(np.sum(viol & (att >= 0.98))),
                                       violating_lt95=int(np.sum(viol & (att < 0.95)))))
                if rates:
                    per_trace_rate.append(np.mean(rates))
            if not nweeks:
                continue
            m = tci(per_trace_rate)
            rows.append(dict(deadline_s=D, family=fam, traces=len(per_trace_rate), weeks=nweeks, weeks_met=met,
                             violating_pct=100 * m[0], violating_lo=100 * m[1], violating_hi=100 * m[2], violating_windows=n_viol,
                             isolated_share_pct=100 * n_iso / n_viol if n_viol else float("nan"),
                             share_ge98_pct=100 * n_ge98 / n_viol if n_viol else float("nan"),
                             share_lt95_pct=100 * n_lt95 / n_viol if n_viol else float("nan"),
                             longest_run_max=max(longest), longest_run_median=float(np.median(longest)),
                             weeks_with_run_ge3=int(sum(1 for x in longest if x >= 3)),
                             worst_attainment_min=min(worst), worst_attainment_median=float(np.median(worst))))
    write(os.path.join(out, "R3X-T04_severity_heldout.csv"), rows)
    write(os.path.join(out, "R3X-T04d_severity_heldout_weeks.csv"), detail)
    return rows


def ra3(root, out):
    path = os.path.join(root, "confirmatory_B")
    rows, sel_rows = [], []
    for D in (14.5, 12.0):
        val, test, chosen = {}, {}, {}
        for s in traces(path):
            S = json.load(open(os.path.join(path, s, "selection.json"), encoding="utf-8"))
            for x in S["selections"]:
                if x["family"] == "PRISM" and float(x["deadline"]) == D:
                    chosen[s] = x["param"]
                    for g in x["grid_rows"]:
                        val.setdefault(g["param"], {})[s] = g["viol"]
            for sc, J, Z in weeks(path, s):
                for r in J["runs"]:
                    if r["family"] == "PRISM" and r["deadline"] == D and "frontier" in (r.get("roles") or []):
                        test.setdefault(r["param"], {}).setdefault(s, []).append(r["outcome"][f"{D:g}"]["violating_window_rate"])
        best = None
        for e in sorted(set(val) & set(test)):
            seeds = sorted(set(val[e]) & set(test[e]))
            if len(seeds) < 2:
                continue
            v = np.array([val[e][s] for s in seeds])
            n = len(v)
            half = float(stats.t.ppf(0.975, n - 1) * v.std(ddof=1) * math.sqrt(1 + 1 / n))
            lo, hi = max(0.0, float(v.mean()) - half), min(1.0, float(v.mean()) + half)    # a rate lies in [0, 1] (upper cap: audit XA-03)
            tw = np.array([w for s in seeds for w in test[e][s]])
            inside = float(np.mean((tw >= lo - 1e-12) & (tw <= hi + 1e-12)))
            if hi <= TARGET + 1e-12:
                best = e
            rows.append(dict(deadline_s=D, eps=e, traces=n, validation_mean_pct=100 * v.mean(), validation_sd_pct=100 * v.std(ddof=1),
                             pi_lo_pct=100 * lo, pi_hi_pct=100 * hi, test_weeks=len(tw), test_mean_pct=100 * tw.mean(),
                             test_inside_pi_pct=100 * inside, test_weeks_above_target=int(np.sum(tw > TARGET + 1e-12)),
                             test_weeks_below_pi=int(np.sum(tw < lo - 1e-12)), test_weeks_above_pi=int(np.sum(tw > hi + 1e-12)),  # post hoc split
                             upper_bound_within_target=hi <= TARGET + 1e-12))
        # transfer at the selected eps: every trace's validation-selected run (role selected|PRISM|D), its test weeks' violating-window rates from
        # the per-window arrays. (The first version took the frontier-role runs, which exist only for eps on the frontier grid, and so dropped the
        # three traces selected at 0.1 at 12 s: independent audit, pass 1, XA-03.)
        n_ok, n_bad, n_tr = 0, 0, 0
        for s, e in chosen.items():
            if val.get(e, {}).get(s) is None or val[e][s] > TARGET + 1e-12:
                continue
            n_tr += 1
            for sc, J, Z in weeks(path, s):
                r = selected(J, "PRISM", D)
                w = float(np.mean(Z[r["run"] + f"|att_{D:g}"].astype(float) < THR - 1e-12))
                n_ok += 1
                n_bad += w > TARGET + 1e-12
        sel_rows.append(dict(deadline_s=D, traces_selected_compliant_on_validation=n_tr, test_weeks=n_ok, test_weeks_above_target=n_bad,
                             share_above_pct=100 * n_bad / n_ok if n_ok else float("nan"), largest_eps_upper_bound_within_target=best,
                             selected_eps=" ".join(f"{k}:{v}" for k, v in sorted(dict((str(e), sum(1 for x in chosen.values() if x == e)) for e in set(chosen.values())).items()))))
    write(os.path.join(out, "R3X-T05_eps_mapping_heldout.csv"), rows)
    write(os.path.join(out, "R3X-T05s_eps_transfer_selected.csv"), sel_rows)
    return rows, sel_rows


def write(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


def main(root, out):
    os.makedirs(out, exist_ok=True)
    r1, r5 = ra1_ra5(root, out)
    r2 = ra2(root, out)
    r3, s3 = ra3(root, out)
    for name, rows in (("RA-1", r1), ("RA-5", r5), ("RA-2", r2), ("RA-3", r3), ("RA-3 selected", s3)):
        print(name)
        for r in rows:
            print("  " + ", ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
