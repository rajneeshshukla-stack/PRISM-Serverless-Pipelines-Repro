#!/usr/bin/env python3
"""Independent recomputation of the cross-round reanalysis tables (R3X-T03 .. R3X-T06) written by cross_round_reanalysis.py.

Written separately and importing nothing from it. Different data paths:
  - kappa (RA-1), binding and smoothing shares (RA-5): the per-run summaries the frozen runner wrote into test_*.json (row["prism"]),
    and memory from row["mem_share"], not the NPZ arrays;
  - weekly violating rate, longest run, number of runs and worst window (RA-2): the simulator's own metrics (row["outcome"][deadline]),
    checked against the NPZ arrays; isolated windows and the attainment bands are recounted with array shifts, not a run-length loop;
  - validation rates (RA-3): val.json run outcomes, not selection.json's grid rows.
Means and 95% t intervals over traces are recomputed with an own t quantile (scipy.stats.t only for the quantile). Agreement: relative
difference below 1e-5 (relative to max(1, |value|)), counts and labels exactly, and the same set of rows.
  python verify_cross_round_reanalysis.py <runs root> <tables dir>            exit 0 if every table agrees, 1 otherwise"""
import csv
import glob
import json
import math
import os
import sys

import numpy as np
from scipy.stats import t as T

TOL = 1e-5


def ci(v):
    n = len(v)
    m = sum(v) / n
    if n < 2:
        return m, float("nan"), float("nan")
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
    h = T.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h


def load(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def close(a, b):
    if isinstance(b, str):
        return str(a) == b
    if b is None:
        return a in ("", None)
    try:
        x = float(a)
    except (TypeError, ValueError):
        return False
    if math.isnan(b):
        return math.isnan(x)
    return abs(x - b) <= TOL * max(1.0, abs(b))


def sel(J, fam, D):
    want = f"selected|{fam}|{D:g}"
    for r in J["runs"]:
        if want in (r.get("roles") or []):
            return r
    return None


def test_files(run, s):
    return sorted(glob.glob(os.path.join(run, s, "test_*.json")))


def seeds(run):
    return sorted(x for x in os.listdir(run) if x.isdigit())


def check(table, key_cols, expect, problems, name):
    got = {tuple(r[c] for c in key_cols): r for r in table}
    if set(got) != set(expect):
        problems.append(f"{name}: rows differ: only in table {sorted(set(got) - set(expect))[:5]}, only recomputed {sorted(set(expect) - set(got))[:5]}")
    for k, vals in expect.items():
        r = got.get(k)
        if r is None:
            continue
        for c, v in vals.items():
            if not close(r.get(c), v):
                problems.append(f"{name} {k} {c}: table {r.get(c)} recomputed {v}")


def main(root, tables):
    problems = []
    # ---- RA-1 and RA-5 from the runner's per-run summaries ----
    e1, e5 = {}, {}
    for cfg, name in (("B", "confirmatory_B"), ("A", "confirmatory_A")):
        run = os.path.join(root, name)
        for D in (14.5, 12.0):
            k_tr, f_tr, fr_tr, sm_tr, m_tr, w1, w5 = [], [], [], [], [], 0, 0
            for s in seeds(run):
                ks, fs, frs, sms, ms = [], [], [], [], []
                for f in test_files(run, s):
                    r = sel(json.load(open(f, encoding="utf-8")), "PRISM", D)
                    if r is None:
                        continue
                    p = r["prism"]
                    ks.append(p["kappa_mean"])
                    fs.append(p["kappa_floor_share"])
                    if "budget_not_binding_share" in p:
                        frs.append(p["budget_not_binding_share"])
                        sms.append(p["smoothing_raised_share"])
                    ms.append(sum(v for m, v in r["mem_share"].items() if int(m) >= 2048))
                if ks:
                    k_tr.append(sum(ks) / len(ks)); f_tr.append(sum(fs) / len(fs)); w1 += len(ks)
                if frs:
                    fr_tr.append(sum(frs) / len(frs)); sm_tr.append(sum(sms) / len(sms)); m_tr.append(sum(ms) / len(ms)); w5 += len(frs)
            if k_tr:
                a, b = ci(k_tr), ci(f_tr)
                e1[(cfg, f"{D:g}")] = dict(traces=str(len(k_tr)), weeks=str(w1), kappa_mean=a[0], kappa_mean_lo=a[1], kappa_mean_hi=a[2],
                                           floor_share_pct=100 * b[0], floor_share_lo=100 * b[1], floor_share_hi=100 * b[2],
                                           floor_share_min_trace_pct=100 * min(f_tr), floor_share_max_trace_pct=100 * max(f_tr))
            if fr_tr:
                a, b, c = ci(fr_tr), ci(sm_tr), ci(m_tr)
                e5[(cfg, f"{D:g}")] = dict(traces=str(len(fr_tr)), weeks=str(w5), capacity_is_cost_minimum_pct=100 * a[0], lo=100 * a[1], hi=100 * a[2],
                                           budget_binding_pct=100 * (1 - a[0]), smoothing_raised_pct=100 * b[0], smoothing_lo=100 * b[1],
                                           smoothing_hi=100 * b[2], memory_2048_or_more_pct=100 * c[0])
    for t in load(os.path.join(tables, "R3X-T03_kappa_heldout.csv")):
        t["deadline_s"] = f"{float(t['deadline_s']):g}"
    t1 = load(os.path.join(tables, "R3X-T03_kappa_heldout.csv"))
    for r in t1:
        r["deadline_s"] = f"{float(r['deadline_s']):g}"
    check(t1, ("configuration", "deadline_s"), e1, problems, "R3X-T03")
    t5 = load(os.path.join(tables, "R3X-T06_capacity_rule_heldout.csv"))
    for r in t5:
        r["deadline_s"] = f"{float(r['deadline_s']):g}"
    check(t5, ("configuration", "deadline_s"), e5, problems, "R3X-T06")

    # ---- RA-2: simulator metrics + array recount ----
    run = os.path.join(root, "confirmatory_B")
    e2 = {}
    for D in (14.5, 12.0):
        for fam in ["PRISM", "QuantProv-q90", "MemAdapt-q90", "Reactive", "PredHead+S", "PRISM+screen"]:
            tr, nv, iso, ge98, lt95, longest, worst, met, nw = [], 0, 0, 0, 0, [], [], 0, 0
            for s in seeds(run):
                rs = []
                for f in test_files(run, s):
                    J = json.load(open(f, encoding="utf-8"))
                    r = sel(J, fam, D)
                    if r is None:
                        continue
                    o = r["outcome"][f"{D:g}"]
                    Z = np.load(f[:-5] + ".npz")
                    att = Z[f"{r['run']}|att_{D:g}"].astype(np.float64)
                    v = att < 0.99 - 1e-12
                    if abs(float(np.count_nonzero(v)) / v.size - o["violating_window_rate"]) > 1e-12:
                        problems.append(f"RA-2 {fam} {D} {s} {os.path.basename(f)}: array rate differs from the simulator's")
                    if abs(float(att.min()) - o["worst_window_attainment"]) > 1e-6:
                        problems.append(f"RA-2 {fam} {D} {s} {os.path.basename(f)}: worst window differs from the simulator's")
                    left = np.concatenate(([False], v[:-1]))
                    right = np.concatenate((v[1:], [False]))
                    rs.append(o["violating_window_rate"])
                    nw += 1
                    met += o["violating_window_rate"] <= 0.02 + 1e-12
                    nv += int(np.count_nonzero(v))
                    iso += int(np.count_nonzero(v & ~left & ~right))
                    ge98 += int(np.count_nonzero(v & (att >= 0.98)))
                    lt95 += int(np.count_nonzero(v & (att < 0.95)))
                    longest.append(int(o["longest_run"]))
                    worst.append(float(o["worst_window_attainment"]))
                if rs:
                    tr.append(sum(rs) / len(rs))
            if not nw:
                continue
            m = ci(tr)
            srt = sorted(longest)
            med_l = (srt[(len(srt) - 1) // 2] + srt[len(srt) // 2]) / 2
            sw = sorted(worst)
            med_w = (sw[(len(sw) - 1) // 2] + sw[len(sw) // 2]) / 2
            e2[(f"{D:g}", fam)] = dict(traces=str(len(tr)), weeks=str(nw), weeks_met=str(met), violating_pct=100 * m[0], violating_lo=100 * m[1],
                                       violating_hi=100 * m[2], violating_windows=str(nv),
                                       isolated_share_pct=100 * iso / nv if nv else float("nan"), share_ge98_pct=100 * ge98 / nv if nv else float("nan"),
                                       share_lt95_pct=100 * lt95 / nv if nv else float("nan"), longest_run_max=str(max(longest)),
                                       longest_run_median=med_l, weeks_with_run_ge3=str(sum(1 for x in longest if x >= 3)),
                                       worst_attainment_min=min(worst), worst_attainment_median=med_w)
    t2 = load(os.path.join(tables, "R3X-T04_severity_heldout.csv"))
    for r in t2:
        r["deadline_s"] = f"{float(r['deadline_s']):g}"
    check(t2, ("deadline_s", "family"), e2, problems, "R3X-T04")

    # ---- RA-3: validation from val.json ----
    e3, e3s = {}, {}
    for D in (14.5, 12.0):
        val, test, chosen = {}, {}, {}
        for s in seeds(run):
            V = json.load(open(os.path.join(run, s, "val.json"), encoding="utf-8"))
            for r in V["runs"]:
                if r["family"] == "PRISM" and r["deadline"] == D and r.get("tag") in (None, ""):
                    val.setdefault(r["param"], {})[s] = r["outcome"][f"{D:g}"]["violating_window_rate"]
            S = json.load(open(os.path.join(run, s, "selection.json"), encoding="utf-8"))
            chosen[s] = [x["param"] for x in S["selections"] if x["family"] == "PRISM" and float(x["deadline"]) == D][0]
            for f in test_files(run, s):
                for r in json.load(open(f, encoding="utf-8"))["runs"]:
                    if r["family"] == "PRISM" and r["deadline"] == D and "frontier" in (r.get("roles") or []):
                        test.setdefault(r["param"], {}).setdefault(s, []).append(r["outcome"][f"{D:g}"]["violating_window_rate"])
        best = None
        for e in sorted(set(val) & set(test)):
            ss = sorted(set(val[e]) & set(test[e]))
            if len(ss) < 2:
                continue
            v = [val[e][s] for s in ss]
            n = len(v)
            m = sum(v) / n
            sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1))
            h = T.ppf(0.975, n - 1) * sd * math.sqrt(1 + 1 / n)
            lo, hi = max(0.0, m - h), min(1.0, m + h)
            tw = [w for s in ss for w in test[e][s]]
            ins = sum(1 for w in tw if lo - 1e-12 <= w <= hi + 1e-12) / len(tw)
            if hi <= 0.02 + 1e-12:
                best = e
            e3[(f"{D:g}", f"{e:g}")] = dict(traces=str(n), validation_mean_pct=100 * m, validation_sd_pct=100 * sd, pi_lo_pct=100 * lo, pi_hi_pct=100 * hi,
                                            test_weeks=str(len(tw)), test_mean_pct=100 * sum(tw) / len(tw), test_inside_pi_pct=100 * ins,
                                            test_weeks_above_target=str(sum(1 for w in tw if w > 0.02 + 1e-12)),
                                            test_weeks_below_pi=str(sum(1 for w in tw if w < lo - 1e-12)),
                                            test_weeks_above_pi=str(sum(1 for w in tw if w > hi + 1e-12)),
                                            upper_bound_within_target=str(hi <= 0.02 + 1e-12))
        n_w = n_b = n_t = 0                                  # every trace's selected run, from the test JSON outcome (the producer uses the NPZ windows)
        for s, e in chosen.items():
            if s in val.get(e, {}) and val[e][s] <= 0.02 + 1e-12:
                n_t += 1
                for f in test_files(run, s):
                    w = sel(json.load(open(f, encoding="utf-8")), "PRISM", D)["outcome"][f"{D:g}"]["violating_window_rate"]
                    n_w += 1
                    n_b += w > 0.02 + 1e-12
        e3s[(f"{D:g}",)] = dict(traces_selected_compliant_on_validation=str(n_t), test_weeks=str(n_w), test_weeks_above_target=str(n_b),
                                share_above_pct=100 * n_b / n_w if n_w else float("nan"),
                                largest_eps_upper_bound_within_target=(f"{best:g}" if best is not None else None))
    t3 = load(os.path.join(tables, "R3X-T05_eps_mapping_heldout.csv"))
    for r in t3:
        r["deadline_s"] = f"{float(r['deadline_s']):g}"
        r["eps"] = f"{float(r['eps']):g}"
    check(t3, ("deadline_s", "eps"), e3, problems, "R3X-T05")
    t3s = load(os.path.join(tables, "R3X-T05s_eps_transfer_selected.csv"))
    for r in t3s:
        r["deadline_s"] = f"{float(r['deadline_s']):g}"
        if r.get("largest_eps_upper_bound_within_target"):
            r["largest_eps_upper_bound_within_target"] = f"{float(r['largest_eps_upper_bound_within_target']):g}"
    check(t3s, ("deadline_s",), e3s, problems, "R3X-T05s")

    print(f"{len(problems)} differences")
    for p in problems[:60]:
        print("  " + p)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
