#!/usr/bin/env python3
"""Prespecified diagnostics of PRISM's selected runs (PROTOCOL_v3, section 8).

  python round3/analysis/diagnostics.py <run dir> <out dir> [--prefix=R3-D] [--forecasts=<dir>] [--incomplete=yes]
R2-Maj-06 predicted against observed deadline risk; R2-Maj-07 causes of violating windows; R2-Maj-12 and R2-Min-11 fallback
causes; R2-Maj-21 Erlang-B by demand phase; R2-Min-10 what smoothing does to the optimiser's estimate.
Uses only the driver's outputs. Intervals resample whole traces (2,000 draws, fixed seed): epochs, windows and records of one
trace are not treated as independent.

Predicted risk of an epoch (5 minutes), three ways:
  constraint  v at the (1 - delta) scenario quantile for the applied capacity: the number the chance constraint bounds by eps
  expected    mean of v over the demand scenarios for the applied capacity
  realised    Eqs. (4)-(7) at each minute's realised arrivals, applied capacity and the controller's kappa, averaged over
              records: this removes forecast error and leaves the risk model's own error
Observed risk: late records / records among those entering the pipeline in the epoch.

Demand phase of an epoch, from arrivals and capacity only (never from overflow):
  a minute is a burst minute if its arrivals are at least 1.5 times the median of the previous 60 minutes;
  burst onset: holds a burst minute, the previous epoch does not;   burst continuation: so does the previous epoch;
  burst recovery: no burst minute, but one in either of the two previous epochs;
  scale-up: none of these, and total provisioned concurrency rose by at least 5% at the start of the epoch;
  steady: every other epoch."""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import confirmatory as C  # noqa: E402
from prism_r3 import driver, runs  # noqa: E402
from prism_repro.forecast import quantile_function  # noqa: E402
from prism_repro.latency import miss_table, poisson_binomial, stage_means  # noqa: E402
from prism_repro.risk import erlang_b  # noqa: E402

BINS = [0, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 1e-1, 1.0]
BOOT, SEED = 2000, 20261210
PHASES = ["steady", "scale-up", "burst onset", "burst continuation", "burst recovery"]
BURST, RISE = 1.5, 0.05


def phases(N, P):
    """Phase of each epoch. N: arrivals per minute (week); P: (K, S) provisioned per epoch."""
    med = pd.Series(N).rolling(60, min_periods=15).median().shift(1).to_numpy()
    burst = np.where(np.isfinite(med), N >= BURST * np.maximum(med, 1.0), False).reshape(-1, 5).any(1)
    tot = P.sum(1)
    b1 = np.concatenate([[False], burst[:-1]])
    b2 = np.concatenate([[False, False], burst[:-2]])
    up = np.concatenate([[False], tot[1:] >= (1 + RISE) * np.maximum(tot[:-1], 1)])
    return np.select([burst & ~b1, burst & b1, b1 | b2, up], ["burst onset", "burst continuation", "burst recovery", "scale-up"], "steady")


def cluster_ci(num, den, seeds):
    """Ratio of sums with a trace-resampled 95% interval. num, den: per-unit arrays; seeds: their traces."""
    u, idx = np.unique(seeds, return_inverse=True)
    a, b = np.bincount(idx, num, len(u)), np.bincount(idx, den, len(u))
    if b.sum() == 0:
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(SEED)
    w = rng.integers(0, len(u), (BOOT, len(u)))
    B = b[w].sum(1)
    r = a[w].sum(1)[B > 0] / B[B > 0]
    return a.sum() / b.sum(), float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def terciles(x):
    q = np.quantile(x, [1 / 3, 2 / 3])
    return np.select([x <= q[0], x <= q[1]], ["low", "middle"], "high")


def collect(run, fdir, excluded=frozenset()):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    base = driver.plan_cfg(plan)
    E, W, M = [], [], []
    for sd in sorted((d for d in os.listdir(run) if d.isdigit() and int(d) not in excluded), key=int):
        tr = np.load(os.path.join(fdir, f"trace_{sd}.npz"))
        sel = json.load(open(os.path.join(run, sd, "selection.json"), encoding="utf-8"))["selections"]
        for sc in plan["scenarios"]:
            Z = np.load(os.path.join(run, sd, f"test_{sc}.npz"))
            q, y = tr[f"fc|{sc}|test|q_cal"], tr[f"fc|{sc}|test|y"]
            for s in (x for x in sel if x["family"] == "PRISM"):
                D, eps = float(s["deadline"]), float(s["param"])
                cfg = base.with_(deadline=D)
                rid = runs.run_id(dict(family="PRISM", param=s["param"], deadline=D))
                A = {k: Z[f"{rid}|{k}"] for k in ("P", "mem", "kappa", "cause", "free", "P_opt", "v_q", "v_q_applied", "v_mean_applied", "cost_opt",
                                                  "cost_applied", "f_mean_applied", "arrivals", "n_od", "cold", "records")}
                late = Z[f"{rid}|late_{D:g}"]
                mt = miss_table(cfg)
                K = len(A["P"])
                N = A["records"].sum(1).astype(float)                         # records entering per minute
                mem = np.repeat(A["mem"], 5)
                d = np.stack([stage_means(cfg, int(m)) for m in mem])
                P, kap = np.repeat(A["P"], 5, 0).astype(float), np.repeat(A["kappa"], 5).astype(float)
                vw, rho = np.array([mt[int(m)][0] for m in mem]), np.array([mt[int(m)][1] for m in mem])
                f_rec = erlang_b(P, N[:, None] * d / 60.0)                       # the optimiser's load: one rate for every stage
                f_stage = erlang_b(P, A["arrivals"] * d / 60.0)                  # each stage's own arrivals
                pc = 1 - np.prod(1 - kap[:, None] * f_rec, 1)
                v = (1 - pc) * vw + pc * rho
                ep = lambda x: np.asarray(x, float).reshape(K, 5, *np.shape(x)[1:]).sum(1)  # noqa: E731
                n, l5, r5 = ep(N), ep(late), ep(A["records"])
                ph = phases(N, A["P"].astype(float))
                cov = np.array([quantile_function(q[k], np.array([0.895]))[0] for k in range(K)])
                vwa = {m: mt[m][0] for m in cfg.mem_options}
                best = min(vwa.values())
                cause = np.array(["none"] * K, dtype=object)
                for k in np.flatnonzero(A["cause"]):
                    allowed = cfg.mem_options if k % 12 == 0 else (int(A["mem"][k - 1]),)
                    if min(vwa[m] for m in allowed) <= eps:
                        cause[k] = "concurrency: no level of the capacity grid meets the budget"
                    elif best <= eps:
                        cause[k] = "memory: the current size cannot, another size could"
                    elif best < cfg.sla_eps:
                        cause[k] = "risk budget: below the warm risk of every size, which meets the 1% allowance"
                    else:
                        cause[k] = "execution latency: every size exceeds the 1% allowance when warm"
                E.append(pd.DataFrame(dict(
                    seed=int(sd), scenario=sc, deadline=D, eps=eps, epoch=np.arange(K), mem=A["mem"], records=n, late=l5.sum(1),
                    constraint=A["v_q_applied"].astype(float), expected=A["v_mean_applied"].astype(float), realised=ep(N * v) / np.maximum(n, 1),
                    warm_model=ep(N * vw) / np.maximum(n, 1), phase=ph, load=terciles(n), capacity=terciles(A["P"].sum(1)), cause=cause,
                    free=A["free"], raised=np.any(A["P"] > A["P_opt"], 1), cost_opt=A["cost_opt"].astype(float), cost_applied=A["cost_applied"].astype(float),
                    over=y > cov, kappa=A["kappa"].astype(float),
                    **{f"rec{c}": r5[:, c] for c in range(5)}, **{f"late{c}": l5[:, c] for c in range(5)},
                    arr=ep(A["arrivals"]).sum(1), nod=ep(A["n_od"]).sum(1), ncold=ep(A["cold"]).sum(1),
                    pred_rec=ep(A["arrivals"] * f_rec).sum(1), pred_stage=ep(A["arrivals"] * f_stage).sum(1),
                    pred_plan=(ep(A["arrivals"]) * A["f_mean_applied"]).sum(1), pmiss1=ep(N * rho) / np.maximum(n, 1))))
                # expected numbers of cold stages if stages were independent within each minute
                ps = np.where(A["arrivals"] > 0, A["cold"] / np.maximum(A["arrivals"], 1), 0.0)
                pb = (poisson_binomial(ps) * N[:, None]).sum(0)
                M.append(dict(seed=int(sd), scenario=sc, deadline=D, **{f"obs{c}": float(A["records"][:, c].sum()) for c in range(5)}, **{f"ind{c}": float(pb[c]) for c in range(5)}))
                w3 = lambda x: np.asarray(x, float).reshape(-1, 15, *np.shape(x)[1:]).sum(1)  # noqa: E731
                nw, lw = w3(N), w3(late)
                bad = np.where(nw > 0, 1 - lw.sum(1) / np.maximum(nw, 1), 1.0) < 0.99 - 1e-12
                over3 = (y > cov).reshape(-1, 3).any(1)
                why = np.where(lw[:, 0] > 0.01 * nw, "warm latency alone exceeds 1%",
                               np.where(over3, "cold starts, demand above the level the constraint covers", "cold starts, demand within that level"))
                W.append(pd.DataFrame(dict(seed=int(sd), scenario=sc, deadline=D, window=np.arange(len(nw)), records=nw, late=lw.sum(1), late_warm=lw[:, 0],
                                           violating=bad, why=np.where(bad, why, ""), burst=np.isin(ph, PHASES[2:4]).reshape(-1, 3).any(1))))
    return plan, pd.concat(E, ignore_index=True), pd.concat(W, ignore_index=True), pd.DataFrame(M)


def reliability(E):
    rows = []
    for D, g in E.groupby("deadline"):
        for kind in ("constraint", "expected", "realised"):
            b = np.clip(np.digitize(g[kind], BINS) - 1, 0, len(BINS) - 2)
            for i in range(len(BINS) - 1):
                x = g[b == i]
                if len(x):
                    o, lo, hi = cluster_ci(x.late, x.records, x.seed)
                    rows.append(dict(deadline_s=D, prediction=kind, bin_lo=BINS[i], bin_hi=BINS[i + 1], epochs=len(x), records=x.records.sum(),
                                     predicted=(x[kind] * x.records).sum() / x.records.sum(), observed=o, obs_lo=lo, obs_hi=hi))
            o, lo, hi = cluster_ci(g.late, g.records, g.seed)
            p = (g[kind] * g.records).sum() / g.records.sum()
            rows.append(dict(deadline_s=D, prediction=kind, bin_lo=0, bin_hi=1, epochs=len(g), records=g.records.sum(), predicted=p, observed=o, obs_lo=lo, obs_hi=hi,
                             calibration_error=float(sum(abs(r["predicted"] - r["observed"]) * r["records"] for r in rows if r["deadline_s"] == D and r["prediction"] == kind
                                                         and "calibration_error" not in r) / g.records.sum())))
    return pd.DataFrame(rows)


def strata(E):
    rows = []
    for D, g in E.groupby("deadline"):
        for by in ("all", "load", "capacity", "mem", "phase"):
            for lv, x in ([("all", g)] if by == "all" else g.groupby(by)):
                for name, cs in (("0", [0]), ("1", [1]), ("2 or more", [2, 3, 4])):
                    r, lt = x[[f"rec{c}" for c in cs]].sum(axis=1), x[[f"late{c}" for c in cs]].sum(axis=1)
                    if r.sum() == 0:
                        continue
                    o, lo, hi = cluster_ci(lt, r, x.seed)
                    model = (x.warm_model * r).sum() / r.sum() if name == "0" else (x.pmiss1 * r).sum() / r.sum()
                    rows.append(dict(deadline_s=D, stratum=by, level=lv, cold_stages=name, records=r.sum(), share_pct=100 * r.sum() / x.records.sum(),
                                     late=lt.sum(), observed_miss=o, obs_lo=lo, obs_hi=hi, model_miss=model))
                o, lo, hi = cluster_ci(x.late, x.records, x.seed)
                rows.append(dict(deadline_s=D, stratum=by, level=lv, cold_stages="any", records=x.records.sum(), share_pct=100.0, late=x.late.sum(), observed_miss=o, obs_lo=lo,
                                 obs_hi=hi, model_miss=(x.realised * x.records).sum() / x.records.sum()))
    return pd.DataFrame(rows)


def erlang(E):
    rows = []
    for D, g in list(E.groupby("deadline")):
        for ph in PHASES + ["all"]:
            x = g if ph == "all" else g[g.phase == ph]
            if not len(x):
                continue
            o, lo, hi = cluster_ci(x.nod, x.arr, x.seed)
            row = dict(deadline_s=D, phase=ph, epochs=len(x), share_of_epochs_pct=100 * len(x) / len(g), share_of_overflow_pct=100 * x.nod.sum() / g.nod.sum(),
                       observed_overflow_pct=100 * o, obs_lo=100 * lo, obs_hi=100 * hi)
            for k, nm in (("pred_rec", "record_rate"), ("pred_stage", "stage_arrivals"), ("pred_plan", "forecast")):
                r, rl, rh = cluster_ci(x[k] - x.nod, x.nod, x.seed)
                e = 100 * np.abs(x[k] - x.nod) / np.maximum(x["arr"], 1)
                row.update({f"{nm}_pct": 100 * x[k].sum() / x["arr"].sum(), f"{nm}_rel_error_pct": 100 * r, f"{nm}_rel_lo": 100 * rl, f"{nm}_rel_hi": 100 * rh,
                            f"{nm}_mean_abs_error_points": float(np.average(e, weights=x["arr"]))})
            rows.append(row)
    return pd.DataFrame(rows)


def main(run, out, prefix, fdir, incomplete=False):
    p0, S0, T0 = C.load(run)
    ex = C.exclusions(run)
    comp = C.completeness(p0, {k: v for k, v in S0.items() if k not in ex}, {k: v for k, v in T0.items() if k[0] not in ex}, excluded=ex)
    if not incomplete and (comp["missing_traces"] or comp["test_weeks_found"] != comp["expected_test_weeks"] or not comp["one_plan_and_code"]):
        raise SystemExit("not analysed, the run is incomplete: " + json.dumps({k: v for k, v in comp.items() if k != "stamps"}))
    os.makedirs(out, exist_ok=True)
    plan, E, W, M = collect(run, fdir, set(ex))
    T = dict(reliability=reliability(E), cold_start_strata=strata(E), erlang_b_by_phase=erlang(E))
    T["fallback_causes"] = E.groupby(["deadline", "scenario", "cause"]).size().rename("epochs").reset_index().assign(
        share_pct=lambda d: 100 * d.epochs / d.groupby(["deadline", "scenario"]).epochs.transform("sum"))
    T["fallback_by_trace"] = E.groupby(["deadline", "seed", "eps"]).agg(epochs=("cause", "size"), fallback=("cause", lambda c: int((c != "none").sum())),
                                                                         budget_sets_capacity_pct=("free", lambda f: 100 * float(1 - f.mean())),
                                                                         mem_2048_or_more_pct=("mem", lambda m: 100 * float((m >= 2048).mean()))).reset_index()
    T["smoothing"] = E.groupby("deadline").agg(epochs=("raised", "size"), raised_pct=("raised", lambda r: 100 * float(r.mean())),
                                                estimated_cost_optimiser=("cost_opt", "sum"), estimated_cost_applied=("cost_applied", "sum")).reset_index().assign(
        increase_pct=lambda d: 100 * (d.estimated_cost_applied / d.estimated_cost_optimiser - 1))
    rows = []                                                       # intervals that resample whole traces (PROTOCOL_v3, section 8)
    for D, g in E.groupby("deadline"):
        one = np.ones(len(g))
        for what, num, den in (("fallback epochs, share", (g.cause != "none").to_numpy(float), one), ("smoothing raised the optimiser's capacity, share of epochs", g.raised.to_numpy(float), one),
                               ("estimated cost after smoothing, relative to the optimiser's", g.cost_applied.to_numpy(float), g.cost_opt.to_numpy(float))):
            r, lo, hi = cluster_ci(num, den, g.seed.to_numpy())
            off = 1.0 if what.startswith("estimated") else 0.0
            rows.append(dict(deadline_s=D, quantity=what, estimate_pct=100 * (r - off), lo_pct=100 * (lo - off), hi_pct=100 * (hi - off)))
    for D, g in W.groupby("deadline"):
        v = g[g.violating]
        for why in sorted(v.why.unique()):
            r, lo, hi = cluster_ci((v.why == why).to_numpy(float), np.ones(len(v)), v.seed.to_numpy())
            rows.append(dict(deadline_s=D, quantity=f"violating windows caused by: {why}", estimate_pct=100 * r, lo_pct=100 * lo, hi_pct=100 * hi))
    T["intervals"] = pd.DataFrame(rows)
    # arrivals are the same for every policy and deadline: one deadline suffices for the volume of windows (R2-Min-12)
    w1 = W[W.deadline == W.deadline.max()]
    T["window_volume"] = w1.groupby("scenario").agg(windows=("records", "size"), empty=("records", lambda r: int((r == 0).sum())), below_100_records=("records", lambda r: int((r < 100).sum())),
                                                    fewest=("records", "min"), median=("records", "median"), most=("records", "max")).reset_index()
    v = W[W.violating]
    T["violating_window_causes"] = v.groupby(["deadline", "scenario", "why"]).size().rename("windows").reset_index().assign(
        share_pct=lambda d: 100 * d.windows / d.groupby(["deadline", "scenario"]).windows.transform("sum"))
    T["late_record_concentration"] = pd.DataFrame([dict(
        deadline_s=D, weeks=len(g) // 672, windows=len(g), violating_pct=100 * g.violating.mean(), late_share_pct=100 * g.late.sum() / g.records.sum(),
        late_records_in_violating_windows_pct=100 * g[g.violating].late.sum() / max(g.late.sum(), 1), violating_windows_with_burst_pct=100 * g[g.violating].burst.mean() if g.violating.any() else np.nan,
        weeks_with_late_share_above_1pct=int((g.groupby(["seed", "scenario"]).late.sum() / g.groupby(["seed", "scenario"]).records.sum() > 0.01).sum())) for D, g in W.groupby("deadline")])
    m = M.groupby("deadline")[[f"{a}{c}" for a in ("obs", "ind") for c in range(5)]].sum().reset_index()
    T["cold_stages_per_record"] = pd.DataFrame([dict(deadline_s=r.deadline, cold_stages=c, observed_records=r[f"obs{c}"], if_stages_independent=r[f"ind{c}"],
                                                     ratio=r[f"obs{c}"] / r[f"ind{c}"] if r[f"ind{c}"] else np.nan) for _, r in m.iterrows() for c in range(5)])
    for n, df in T.items():
        df.to_csv(os.path.join(out, f"{prefix}_{n}.csv"), index=False, lineterminator="\n", float_format="%.6g")
    return T


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--"))
    pd.set_option("display.width", 250, "display.max_columns", 40)
    for n, df in main(sys.argv[1], sys.argv[2], o.get("prefix", "R3-D"), o.get("forecasts", os.path.join(sys.argv[1], "forecasts")), o.get("incomplete") == "yes").items():
        print(f"\n## {n}\n{df.to_string(index=False)}")
