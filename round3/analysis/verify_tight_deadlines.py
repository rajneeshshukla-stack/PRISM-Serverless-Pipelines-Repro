#!/usr/bin/env python3
"""Independent recomputation of the tables of tight_deadlines.py from the raw run files (imports neither it nor pandas).

  python round3/analysis/verify_tight_deadlines.py <tables dir> <prefix> <run dir>
A second implementation: runs are found from selection.json and the driver's run-id rule (family|auto|param|D<deadline>), not from
the roles of test_<scenario>.json; counts, capacities and charges are accumulated in plain loops. Every number and setting of
<prefix>_fallback_by_cause.csv, <prefix>_fallback_by_trace.csv and <prefix>_screen_binds.csv is compared; strings and counts must
match exactly, other numbers within a relative 1e-5 (the tables keep six significant digits). Exit 0 only if all agree."""
import csv
import json
import math
import os
import sys

import numpy as np
from scipy import stats

PC, EPOCH_S, TOL = 4.1667e-6, 300.0, 1e-5
FAMS = ("PRISM", "PRISM+screen")
NAMES = {0: "feasible", 1: "latency", 2: "concurrency"}


def mean_ci(x):
    x = [v for v in x if not math.isnan(v)]
    n = len(x)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    m = sum(x) / n
    if n < 2:
        return m, float("nan"), float("nan")
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    h = stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)
    return m, m - h, m + h


def rid(f, p, D):
    return f"{f}|auto|{p:g}|D{D:g}"


def recompute(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    seeds = sorted(int(d) for d in os.listdir(run) if d.isdigit())
    acc, binds, memc, warm = {}, {}, {}, {}
    for sd in seeds:
        sel = json.load(open(os.path.join(run, str(sd), "selection.json"), encoding="utf-8"))["selections"]
        for D in [float(x) for x in plan["deadlines"]]:
            p = {}
            for f in FAMS:
                ps = [s["param"] for s in sel if s["family"] == f and float(s["deadline"]) == D]
                p[f] = ps
            diff = tot = 0
            for sc in plan["scenarios"]:
                Z = np.load(os.path.join(run, str(sd), f"test_{sc}.npz"))
                bounds = json.load(open(os.path.join(run, str(sd), f"test_{sc}.json"), encoding="utf-8"))["size_bounds"]
                for size in bounds:
                    v = bounds[size]["viol"]
                    warm.setdefault((D, int(size)), []).append(float(v[[k for k in v if float(k) == D][0]]))
                dec = {}
                for f in FAMS:
                    k = rid(f, p[f][0], D)
                    cause, P, Popt, free, mem = Z[k + "|cause"], Z[k + "|P"], Z[k + "|P_opt"], Z[k + "|free"], Z[k + "|mem"]
                    a = acc.setdefault((D, f, sd), {c: [0, 0, 0.0, 0.0] for c in NAMES.values()})
                    for e in range(len(cause)):
                        c = NAMES[int(cause[e])]
                        cap = float(sum(int(v) for v in P[e]))
                        a[c][0] += 1
                        a[c][1] += int(not bool(free[e]))
                        a[c][2] += cap
                        a[c][3] += PC * cap * float(mem[e]) / 1024.0 * EPOCH_S
                        mk = (D, f, c, int(mem[e]))
                        memc[mk] = memc.get(mk, 0) + 1
                    dec[f] = (P, mem)
                for e in range(len(dec["PRISM"][1])):
                    tot += 1
                    if int(dec["PRISM"][1][e]) != int(dec["PRISM+screen"][1][e]) or any(int(x) != int(y) for x, y in zip(dec["PRISM"][0][e], dec["PRISM+screen"][0][e])):
                        diff += 1
            binds[(D, sd)] = dict(prism_param=" ".join(f"{v:g}" for v in p["PRISM"]), screen_param=" ".join(f"{v:g}" for v in p["PRISM+screen"]),
                                  same_setting=str(p["PRISM"] == p["PRISM+screen"]), epochs_with_different_decisions=diff, epochs=tot)
    return acc, binds, memc, warm


def num(a, b):
    a, b = (float("nan") if x == "" else float(x) for x in (a, b))         # pandas writes NaN as an empty cell
    if math.isnan(a) and math.isnan(b):
        return 0.0
    if math.isnan(a) or math.isnan(b):
        return float("inf")
    return abs(a - b) / max(1.0, abs(b))


def main(tables, prefix, run):
    acc, binds, memc, warm = recompute(run)
    rd = lambda n: list(csv.DictReader(open(os.path.join(tables, f"{prefix}_{n}.csv"), encoding="utf-8")))  # noqa: E731
    bad, worst, n = 0, 0.0, 0

    def cmp(where, col, got, want, exact=False):
        nonlocal bad, worst, n
        n += 1
        if exact:
            ok = str(got) == str(want)
        else:
            d = num(got, want)
            worst = max(worst, d if math.isfinite(d) else worst)
            ok = d <= TOL
        if not ok:
            bad += 1
            print("DIFFERENCE", where, col, got, want)

    trace = {}
    for (D, f, sd), a in acc.items():
        ep = sum(v[0] for v in a.values())
        ch = sum(v[3] for v in a.values())
        t = dict(epochs=ep)
        for c, v in a.items():
            t[f"{c}_pct"] = 100 * v[0] / ep
            t[f"{c}_epochs"] = v[0]
            t[f"{c}_escalated"] = v[1]
            t[f"mean_P_{c}"] = v[2] / v[0] if v[0] else float("nan")
            t[f"charge_{c}_pct"] = 100 * v[3] / ch if ch else float("nan")
        trace[(D, f, sd)] = t
    rows = rd("fallback_by_trace")
    seen = set()
    for r in rows:
        key = (float(r["deadline_s"]), r["family"], int(r["seed"]))
        seen.add(key)
        if key not in trace:
            bad += 1
            print("MISSING in recomputation", key)
            continue
        for col, want in trace[key].items():
            cmp(("trace",) + key, col, r[col], want, exact=col.endswith("_epochs") or col.endswith("_escalated") or col == "epochs")
    for key in set(trace) - seen:
        bad += 1
        print("MISSING in table", key)
    for r in rd("fallback_by_cause"):
        D, f = float(r["deadline_s"]), r["family"]
        ks = sorted(k for k in trace if k[0] == D and k[1] == f)
        cmp((D, f), "traces", r["traces"], len(ks), exact=True)
        cmp((D, f), "epochs", r["epochs"], sum(trace[k]["epochs"] for k in ks), exact=True)
        for c in NAMES.values():
            m, lo, hi = mean_ci([trace[k][f"{c}_pct"] for k in ks])
            for col, want in ((f"{c}_pct", m), (f"{c}_lo", lo), (f"{c}_hi", hi)):
                cmp((D, f), col, r[col], want)
            cmp((D, f), f"{c}_epochs", r[f"{c}_epochs"], sum(acc[k][c][0] for k in ks), exact=True)
            cmp((D, f), f"{c}_escalated", r[f"{c}_escalated"], sum(acc[k][c][1] for k in ks), exact=True)
            e = sum(acc[k][c][0] for k in ks)
            cmp((D, f), f"mean_P_{c}", r[f"mean_P_{c}"], sum(acc[k][c][2] for k in ks) / e if e else float("nan"))
            cmp((D, f), f"charge_{c}_pct", r[f"charge_{c}_pct"], mean_ci([trace[k][f"charge_{c}_pct"] for k in ks])[0])
        b = [binds[(D, sd)] for sd in sorted(sd for (d, sd) in binds if d == D)]
        cmp((D, f), "selected", r["selected"], " ".join(x["prism_param" if f == "PRISM" else "screen_param"] for x in b), exact=True)
        cmp((D, f), "traces_same_setting", r["traces_same_setting"], sum(x["same_setting"] == "True" for x in b), exact=True)
        cmp((D, f), "epochs_with_different_decisions", r["epochs_with_different_decisions"], sum(x["epochs_with_different_decisions"] for x in b), exact=True)
    for r in rd("screen_binds"):
        key = (float(r["deadline_s"]), int(r["seed"]))
        for col in ("prism_param", "screen_param", "same_setting", "epochs_with_different_decisions", "epochs"):
            cmp(("binds",) + key, col, r[col], binds[key][col], exact=True)
    seen = set()
    for r in rd("memory_by_cause"):
        key = (float(r["deadline_s"]), r["family"], r["cause"], int(r["memory_mb"]))
        seen.add(key)
        cmp(("memory",) + key, "epochs", r["epochs"], memc.get(key, "missing"), exact=True)
    for key in set(memc) - seen:
        bad += 1
        print("MISSING in table", ("memory",) + key)
    seen = set()
    for r in rd("warm_bounds"):
        key = (float(r["deadline_s"]), int(r["memory_mb"]))
        seen.add(key)
        v = warm.get(key, [])
        cmp(("warm",) + key, "weeks", r["weeks"], len(v), exact=True)
        cmp(("warm",) + key, "weeks_above_target", r["weeks_above_target"], sum(x > 0.02 + 1e-12 for x in v), exact=True)
        for col, want in (("mean_pct", 100 * sum(v) / len(v) if v else float("nan")), ("min_pct", 100 * min(v) if v else float("nan")),
                          ("max_pct", 100 * max(v) if v else float("nan"))):
            cmp(("warm",) + key, col, r[col], want)
    for key in set(warm) - seen:
        bad += 1
        print("MISSING in table", ("warm",) + key)
    print(f"{n} numbers and settings compared with {prefix}_fallback_by_cause.csv, _fallback_by_trace.csv, _screen_binds.csv, _memory_by_cause.csv and _warm_bounds.csv; "
          f"largest relative difference {worst:.2e}; {bad} above tolerance or missing")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
