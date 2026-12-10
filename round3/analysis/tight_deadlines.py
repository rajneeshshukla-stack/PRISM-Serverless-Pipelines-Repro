#!/usr/bin/env python3
"""Tight deadlines (task B5; R2-Maj-07, R2-Maj-12): PRISM's and PRISM+screen's fallback epochs by cause in their selected runs.

  python round3/analysis/tight_deadlines.py <run dir> <out dir> [--prefix=R3-T17b]
Reads only the driver's outputs: selection.json, test_<scenario>.json (roles and the driver's recorded shares) and
test_<scenario>.npz (per epoch: cause code, applied and optimiser capacity, memory, and whether the level is the unconstrained
cost minimum at the chosen size). Cause codes are the frozen controller's (round3/prism_r3/policies.py): 0 feasible,
1 latency-limited (no allowed size's warm miss probability is within the budget, so no capacity level can meet it),
2 concurrency-limited (a size passes, but no capacity level meets the budget).
Escalation: the optimiser's level is above the unconstrained cost minimum at the chosen size (the recorded 'free' flag is false).
Provisioning charge: applied concurrency x memory x 300 s at the published price of provisioned capacity (USD 4.1667e-6 per
GB-s, manuscript Section III-D, prism_repro.config.Prices.pc); execution and request charges are not included.
Development evidence: the trace is the unit, 95% t intervals over traces, no decisions.
Writes <prefix>_fallback_by_cause.csv (deadline x family), <prefix>_fallback_by_trace.csv (deadline x family x trace),
<prefix>_screen_binds.csv (deadline x trace: the selected settings of both variants and the epochs whose decisions differ) and
<prefix>_memory_by_cause.csv (deadline x family x cause x memory size: epochs; added after the first run on the tight-deadline
plan, to show which size each variant chose in each kind of epoch) and <prefix>_warm_bounds.csv (deadline x memory size: the share
of a test week's windows that violate the target with every record warm, as the driver records it in test_<scenario>.json, over all
test weeks; also added afterwards, to say whether a deadline can be met at any size)."""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

PC = 4.1667e-6          # USD per GB-s of provisioned capacity (published price model)
EPOCH_S = 300.0
FAMS = ("PRISM", "PRISM+screen")
CAUSES = ((0, "feasible"), (1, "latency"), (2, "concurrency"))


def tci(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    m = x.mean()
    if len(x) < 2:
        return m, np.nan, np.nan
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return m, m - h, m + h


def collect(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    seeds = sorted((d for d in os.listdir(run) if d.isdigit()), key=int)
    rows, binds, check, mems, warm = [], [], 0.0, {}, []
    for sd in seeds:
        sel = json.load(open(os.path.join(run, sd, "selection.json"), encoding="utf-8"))["selections"]
        for D in map(float, plan["deadlines"]):
            par = {f: [s["param"] for s in sel if s["family"] == f and float(s["deadline"]) == D] for f in FAMS}
            differ = total = 0
            for sc in plan["scenarios"]:
                J = json.load(open(os.path.join(run, sd, f"test_{sc}.json"), encoding="utf-8"))
                Z = np.load(os.path.join(run, sd, f"test_{sc}.npz"))
                for size, b in J["size_bounds"].items():         # with every record warm, per deadline (driver's record)
                    warm.append(dict(deadline_s=D, memory_mb=int(size), seed=int(sd), scenario=sc, viol=float(b["viol"][f"{D:g}"])))
                keep = {}
                for f in FAMS:
                    r = [x for x in J["runs"] if f"selected|{f}|{D:g}" in x["roles"]]
                    if len(r) != 1:
                        sys.exit(f"trace {sd}, {sc}, {f} at {D:g} s: {len(r)} selected runs")
                    r = r[0]
                    rid = r["run"]
                    cause, P, Popt, free, mem = (Z[f"{rid}|{k}"] for k in ("cause", "P", "P_opt", "free", "mem"))
                    free = free.astype(bool)
                    cap, cap_opt = P.sum(1).astype(float), Popt.sum(1).astype(float)
                    charge = PC * cap * mem.astype(float) / 1024.0 * EPOCH_S
                    for c, name in CAUSES:
                        m = cause == c
                        rows.append(dict(deadline_s=D, family=f, seed=int(sd), scenario=sc, cause=name, epochs=int(m.sum()), escalated=int((m & ~free).sum()),
                                         sum_P=float(cap[m].sum()), sum_P_opt=float(cap_opt[m].sum()), charge=float(charge[m].sum())))
                        for size in np.unique(mem[m]):
                            key = (D, f, name, int(size))
                            mems[key] = mems.get(key, 0) + int((m & (mem == size)).sum())
                    d = r["prism"]                       # the driver's own shares of the same codes (frozen code)
                    check = max(check, abs(d["latency_limited_share"] - np.mean(cause == 1)), abs(d["concurrency_limited_share"] - np.mean(cause == 2)),
                                abs(d["infeasible_share"] - np.mean(cause != 0)))
                    keep[f] = (P, mem)
                diff = np.any(keep["PRISM"][0] != keep["PRISM+screen"][0], 1) | (keep["PRISM"][1] != keep["PRISM+screen"][1])
                differ += int(diff.sum())
                total += len(diff)
            binds.append(dict(deadline_s=D, seed=int(sd), prism_param=" ".join(f"{p:g}" for p in par["PRISM"]),
                              screen_param=" ".join(f"{p:g}" for p in par["PRISM+screen"]), same_setting=par["PRISM"] == par["PRISM+screen"],
                              epochs_with_different_decisions=differ, epochs=total))
    M = pd.DataFrame([dict(deadline_s=k[0], family=k[1], cause=k[2], memory_mb=k[3], epochs=v) for k, v in sorted(mems.items())])
    Wb = pd.DataFrame(warm).groupby(["deadline_s", "memory_mb"]).viol.agg(
        weeks="size", mean_pct=lambda v: 100 * v.mean(), min_pct=lambda v: 100 * v.min(), max_pct=lambda v: 100 * v.max(),
        weeks_above_target=lambda v: int((v > 0.02 + 1e-12).sum())).reset_index()
    return plan, pd.DataFrame(rows), pd.DataFrame(binds), check, M, Wb


def summarise(E, B):
    by = ["deadline_s", "family", "seed"]
    T = E.groupby(by + ["cause"], as_index=False)[["epochs", "escalated", "sum_P", "sum_P_opt", "charge"]].sum()
    W = T.pivot_table(index=by, columns="cause", values=["epochs", "escalated", "sum_P", "charge"], aggfunc="sum", fill_value=0)
    W.columns = [f"{a}_{b}" for a, b in W.columns]
    W = W.reset_index()
    n = sum(W[f"epochs_{c}"] for _, c in CAUSES)
    ch = sum(W[f"charge_{c}"] for _, c in CAUSES)
    tr = pd.DataFrame({k: W[k] for k in by})
    tr["epochs"] = n
    for _, c in CAUSES:
        tr[f"{c}_pct"] = 100 * W[f"epochs_{c}"] / n
        tr[f"{c}_epochs"] = W[f"epochs_{c}"]
        tr[f"{c}_escalated"] = W[f"escalated_{c}"]
        tr[f"mean_P_{c}"] = np.where(W[f"epochs_{c}"] > 0, W[f"sum_P_{c}"] / W[f"epochs_{c}"].where(W[f"epochs_{c}"] > 0), np.nan)
        tr[f"charge_{c}_pct"] = 100 * W[f"charge_{c}"] / ch
    rows = []
    for (D, f), g in tr.groupby(["deadline_s", "family"]):
        row = dict(deadline_s=D, family=f, traces=len(g), epochs=int(g.epochs.sum()))
        for _, c in CAUSES:
            m, lo, hi = tci(g[f"{c}_pct"])
            row.update({f"{c}_pct": m, f"{c}_lo": lo, f"{c}_hi": hi, f"{c}_epochs": int(g[f"{c}_epochs"].sum()), f"{c}_escalated": int(g[f"{c}_escalated"].sum())})
        for _, c in CAUSES:
            e = E[(E.deadline_s == D) & (E.family == f) & (E.cause == c)]
            row[f"mean_P_{c}"] = e.sum_P.sum() / e.epochs.sum() if e.epochs.sum() else np.nan
        for _, c in CAUSES:
            row[f"charge_{c}_pct"] = tci(g[f"charge_{c}_pct"])[0]
        b = B[B.deadline_s == D]
        row["selected"] = " ".join(b.prism_param if f == "PRISM" else b.screen_param)
        row["traces_same_setting"] = int(b.same_setting.sum())
        row["epochs_with_different_decisions"] = int(b.epochs_with_different_decisions.sum())
        rows.append(row)
    return pd.DataFrame(rows), tr


def main(run, out, prefix):
    plan, E, B, check, M, Wb = collect(run)
    S, tr = summarise(E, B)
    S.to_csv(os.path.join(out, f"{prefix}_fallback_by_cause.csv"), index=False, lineterminator="\n", float_format="%.6g")
    tr.to_csv(os.path.join(out, f"{prefix}_fallback_by_trace.csv"), index=False, lineterminator="\n", float_format="%.6g")
    B.to_csv(os.path.join(out, f"{prefix}_screen_binds.csv"), index=False, lineterminator="\n", float_format="%.6g")
    M.to_csv(os.path.join(out, f"{prefix}_memory_by_cause.csv"), index=False, lineterminator="\n", float_format="%.6g")
    Wb.to_csv(os.path.join(out, f"{prefix}_warm_bounds.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(S[["deadline_s", "family", "traces", "epochs", "feasible_pct", "latency_pct", "latency_lo", "latency_hi", "concurrency_pct", "latency_epochs", "latency_escalated",
             "concurrency_epochs", "concurrency_escalated", "mean_P_feasible", "mean_P_latency", "mean_P_concurrency", "charge_latency_pct"]].round(3).to_string(index=False))
    print(B.to_string(index=False))
    print(M.to_string(index=False))
    print(Wb.to_string(index=False))
    print(f"largest difference between these cause shares and the driver's recorded shares: {check:.3g}")
    return 0 if check < 1e-9 else 1


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sys.exit(main(a[0], a[1], o.get("prefix", "R3-T17b")))
