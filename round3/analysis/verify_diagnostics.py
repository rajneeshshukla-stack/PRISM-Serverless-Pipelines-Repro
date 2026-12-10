#!/usr/bin/env python3
"""Independent recomputation of the diagnostic tables of the held-out evaluation (PROTOCOL_v3, section 8; audit of cycle 1, F-03).

A second implementation of the computations of diagnostics.py, written from the protocol's definitions and the documented choices of that script,
importing nothing from diagnostics.py or confirmatory.py. Its own code: Erlang-B (by its recursion, not the closed form), the demand-phase rule,
terciles, the 5-minute epochs and 15-minute windows, the realised risk (Eqs. 4-7 at the realised arrivals), the fallback causes, the
Poisson-binomial counts of cold stages, the window causes and the trace-resampled intervals (2,000 draws, seed 20261210). Taken from the project as
model inputs, not recomputed: the configuration of the plan (driver.plan_cfg), the stage means per memory size (latency.stage_means), the warm and
cold miss probabilities per size (latency.miss_table) and the forecast quantile function (forecast.quantile_function).
  python verify_diagnostics.py <run dir> <tables dir> [--prefix=R3-D] [--forecasts=<dir>]
Compares every number of the eleven <prefix>_*.csv tables; they carry six significant digits, so agreement means a relative difference below 1e-5,
relative to the value itself (floor 1e-6 for values near zero). Until the end of cycle 2 the difference was divided by max(1, |value|), which is an
absolute tolerance for the many values below 1 here (probabilities); its self-test missed a change of 0.1% to a value of 0.0015."""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "prism-repro", "src")]
from prism_r3 import driver  # noqa: E402  (plan -> configuration)
from prism_repro.forecast import quantile_function  # noqa: E402  (model input)
from prism_repro.latency import miss_table, stage_means  # noqa: E402  (model inputs)

EDGES = [0, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 1e-1, 1.0]
DRAWS, SEED = 2000, 20261210
PH = ["steady", "scale-up", "burst onset", "burst continuation", "burst recovery"]


def erlang(P, a):
    """Erlang-B loss probability by the recursion B(k) = a B(k-1) / (k + a B(k-1)), B(0) = 1; 0 without load."""
    P, a = np.asarray(P, np.int64), np.asarray(a, float)
    B = np.ones(np.broadcast(P, a).shape)
    for k in range(1, int(P.max()) + 1):
        B = np.where(k <= P, a * B / (k + a * B), B)
    return np.where(a > 0, B, 0.0)


def pbinom(p):
    """Distribution of the number of successes of independent Bernoulli(p_j) per row (p: minutes x stages)."""
    out = np.zeros((p.shape[0], p.shape[1] + 1))
    out[:, 0] = 1.0
    for j in range(p.shape[1]):
        q = p[:, j:j + 1]
        out[:, 1:] = out[:, 1:] * (1 - q) + out[:, :-1] * q
        out[:, 0] = out[:, 0] * (1 - q[:, 0])
    return out


def phase(N, Ptot):
    out, burst = [], []
    for k in range(len(Ptot)):
        b = False
        for t in range(5 * k, 5 * k + 5):
            prev = N[max(0, t - 60):t]
            if len(prev) >= 15 and N[t] >= 1.5 * max(float(np.median(prev)), 1.0):
                b = True
        burst.append(b)
    for k in range(len(Ptot)):
        b0, b1, b2 = burst[k], k >= 1 and burst[k - 1], k >= 2 and burst[k - 2]
        if b0 and not b1:
            out.append("burst onset")
        elif b0 and b1:
            out.append("burst continuation")
        elif b1 or b2:
            out.append("burst recovery")
        elif k >= 1 and Ptot[k] >= 1.05 * max(Ptot[k - 1], 1):
            out.append("scale-up")
        else:
            out.append("steady")
    return np.array(out)


def thirds(x):
    lo, hi = np.quantile(x, [1 / 3, 2 / 3])
    return np.where(x <= lo, "low", np.where(x <= hi, "middle", "high"))


def boot(num, den, seeds):
    us = sorted(set(seeds.tolist()))
    pos = {s: i for i, s in enumerate(us)}
    ix = np.array([pos[s] for s in seeds])
    a, b = np.bincount(ix, num, len(us)), np.bincount(ix, den, len(us))
    if b.sum() == 0:
        return np.nan, np.nan, np.nan
    w = np.random.default_rng(SEED).integers(0, len(us), (DRAWS, len(us)))
    B = b[w].sum(1)
    r = a[w].sum(1)[B > 0] / B[B > 0]
    return a.sum() / b.sum(), float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def collect(run, fdir):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    base = driver.plan_cfg(plan)
    E, W, M = {}, {}, []
    add = lambda store, **kw: [store.setdefault(k, []).append(np.asarray(v)) for k, v in kw.items()]  # noqa: E731
    for sd in sorted((d for d in os.listdir(run) if d.isdigit()), key=int):
        fc = np.load(os.path.join(fdir, f"trace_{sd}.npz"))
        sels = [x for x in json.load(open(os.path.join(run, sd, "selection.json"), encoding="utf-8"))["selections"] if x["family"] == "PRISM"]
        for sc in plan["scenarios"]:
            Z = np.load(os.path.join(run, sd, f"test_{sc}.npz"))
            q, y = fc[f"fc|{sc}|test|q_cal"], fc[f"fc|{sc}|test|y"]
            for s in sels:
                D, eps = float(s["deadline"]), float(s["param"])
                cfg = base.with_(deadline=D)
                rid = f"PRISM|auto|{s['param']:g}|D{D:g}"
                g = lambda k: Z[f"{rid}|{k}"]  # noqa: E731
                P, mem, kap = g("P").astype(float), g("mem").astype(int), g("kappa").astype(float)
                arr, nod, cold, rec, late = (g(k).astype(float) for k in ("arrivals", "n_od", "cold", "records", f"late_{D:g}"))
                K = len(mem)
                mt = miss_table(cfg)
                N = rec.sum(1)
                mm = np.repeat(mem, 5)
                means = {m: np.asarray(stage_means(cfg, m), float) for m in set(mm.tolist())}
                d = np.stack([means[m] for m in mm])
                Pm, km = np.repeat(P, 5, 0), np.repeat(kap, 5)
                vw, rho = np.array([mt[m][0] for m in mm]), np.array([mt[m][1] for m in mm])
                f_rec, f_stage = erlang(Pm, N[:, None] * d / 60.0), erlang(Pm, arr * d / 60.0)
                pc = 1 - np.prod(1 - km[:, None] * f_rec, 1)
                v = (1 - pc) * vw + pc * rho
                e5 = lambda x: np.asarray(x, float).reshape(K, 5, *np.shape(x)[1:]).sum(1)  # noqa: E731
                n, l5, r5 = e5(N), e5(late), e5(rec)
                cov = np.array([quantile_function(q[k], np.array([0.895]))[0] for k in range(K)])
                warm = {m: mt[m][0] for m in cfg.mem_options}
                cause = np.full(K, "none", dtype=object)
                for k in np.flatnonzero(g("cause")):
                    allowed = cfg.mem_options if k % 12 == 0 else (int(mem[k - 1]),)
                    cause[k] = ("concurrency: no level of the capacity grid meets the budget" if min(warm[m] for m in allowed) <= eps else
                                "memory: the current size cannot, another size could" if min(warm.values()) <= eps else
                                "risk budget: below the warm risk of every size, which meets the 1% allowance" if min(warm.values()) < cfg.sla_eps else
                                "execution latency: every size exceeds the 1% allowance when warm")
                ph = phase(N, P.sum(1))
                add(E, seed=np.full(K, int(sd)), scenario=np.full(K, sc, dtype=object), deadline=np.full(K, D), eps=np.full(K, eps), mem=mem, records=n,
                    late=l5.sum(1), constraint=g("v_q_applied").astype(float), expected=g("v_mean_applied").astype(float),
                    realised=e5(N * v) / np.maximum(n, 1), warm_model=e5(N * vw) / np.maximum(n, 1), pmiss1=e5(N * rho) / np.maximum(n, 1), phase=ph,
                    load=thirds(n), capacity=thirds(P.sum(1)), cause=cause, free=g("free").astype(bool), raised=(P > g("P_opt")).any(1),
                    cost_opt=g("cost_opt").astype(float), cost_applied=g("cost_applied").astype(float), arr=e5(arr).sum(1), nod=e5(nod).sum(1),
                    pred_rec=e5(arr * f_rec).sum(1), pred_stage=e5(arr * f_stage).sum(1), pred_plan=(e5(arr) * g("f_mean_applied")).sum(1),
                    **{f"rec{c}": r5[:, c] for c in range(5)}, **{f"late{c}": l5[:, c] for c in range(5)})
                ps = np.where(arr > 0, cold / np.maximum(arr, 1), 0.0)
                ind = (pbinom(ps) * N[:, None]).sum(0)
                M.append(dict(deadline=D, **{f"obs{c}": float(rec[:, c].sum()) for c in range(5)}, **{f"ind{c}": float(ind[c]) for c in range(5)}))
                w15 = lambda x: np.asarray(x, float).reshape(-1, 15, *np.shape(x)[1:]).sum(1)  # noqa: E731
                nw, lw = w15(N), w15(late)
                bad = np.where(nw > 0, 1 - lw.sum(1) / np.maximum(nw, 1), 1.0) < 0.99 - 1e-12
                above = (y > cov).reshape(-1, 3).any(1)
                why = np.where(lw[:, 0] > 0.01 * nw, "warm latency alone exceeds 1%",
                               np.where(above, "cold starts, demand above the level the constraint covers", "cold starts, demand within that level"))
                add(W, seed=np.full(len(nw), int(sd)), scenario=np.full(len(nw), sc, dtype=object), deadline=np.full(len(nw), D), records=nw, late=lw.sum(1),
                    violating=bad, why=np.where(bad, why, ""), burst=np.isin(ph, PH[2:4]).reshape(-1, 3).any(1))
    cat = lambda S: {k: np.concatenate(v) for k, v in S.items()}  # noqa: E731
    return cat(E), cat(W), M


def mask(T, m):
    return {k: v[m] for k, v in T.items()}


def tables(E, W, M):
    out = {}
    rel, stra, erl, ints = [], [], [], []
    for D in sorted(set(E["deadline"].tolist())):
        g = mask(E, E["deadline"] == D)
        R = g["records"]
        for kind in ("constraint", "expected", "realised"):
            b = np.clip(np.digitize(g[kind], EDGES) - 1, 0, len(EDGES) - 2)
            err, rows = 0.0, []
            for i in range(len(EDGES) - 1):
                m = b == i
                if m.any():
                    o, lo, hi = boot(g["late"][m], R[m], g["seed"][m])
                    pr = (g[kind][m] * R[m]).sum() / R[m].sum()
                    err += abs(pr - o) * R[m].sum()
                    rows.append(((D, kind, EDGES[i], EDGES[i + 1]), dict(epochs=int(m.sum()), records=R[m].sum(), predicted=pr, observed=o, obs_lo=lo, obs_hi=hi)))
            o, lo, hi = boot(g["late"], R, g["seed"])
            rows.append(((D, kind, 0, 1), dict(epochs=len(R), records=R.sum(), predicted=(g[kind] * R).sum() / R.sum(), observed=o, obs_lo=lo, obs_hi=hi,
                                               calibration_error=err / R.sum())))
            rel += rows
        for by in ("all", "load", "capacity", "mem", "phase"):
            levels = [("all", np.ones(len(R), bool))] if by == "all" else [(lv, g[by] == lv) for lv in sorted(set(g[by].tolist()), key=str)]
            for lv, m in levels:
                x = mask(g, m)
                for name, cs in (("0", [0]), ("1", [1]), ("2 or more", [2, 3, 4])):
                    r = sum(x[f"rec{c}"] for c in cs)
                    lt = sum(x[f"late{c}"] for c in cs)
                    if r.sum() == 0:
                        continue
                    o, lo, hi = boot(lt, r, x["seed"])
                    model = (x["warm_model"] * r).sum() / r.sum() if name == "0" else (x["pmiss1"] * r).sum() / r.sum()
                    stra.append(((D, by, str(lv), name), dict(records=r.sum(), share_pct=100 * r.sum() / x["records"].sum(), late=lt.sum(), observed_miss=o,
                                                              obs_lo=lo, obs_hi=hi, model_miss=model)))
                o, lo, hi = boot(x["late"], x["records"], x["seed"])
                stra.append(((D, by, str(lv), "any"), dict(records=x["records"].sum(), share_pct=100.0, late=x["late"].sum(), observed_miss=o, obs_lo=lo, obs_hi=hi,
                                                           model_miss=(x["realised"] * x["records"]).sum() / x["records"].sum())))
        for ph in PH + ["all"]:
            m = np.ones(len(R), bool) if ph == "all" else g["phase"] == ph
            if not m.any():
                continue
            x = mask(g, m)
            o, lo, hi = boot(x["nod"], x["arr"], x["seed"])
            row = dict(epochs=int(m.sum()), share_of_epochs_pct=100 * m.sum() / len(R), share_of_overflow_pct=100 * x["nod"].sum() / g["nod"].sum(),
                       observed_overflow_pct=100 * o, obs_lo=100 * lo, obs_hi=100 * hi)
            for k, nm in (("pred_rec", "record_rate"), ("pred_stage", "stage_arrivals"), ("pred_plan", "forecast")):
                r, rl, rh = boot(x[k] - x["nod"], x["nod"], x["seed"])
                ae = 100 * np.abs(x[k] - x["nod"]) / np.maximum(x["arr"], 1)
                row.update({f"{nm}_pct": 100 * x[k].sum() / x["arr"].sum(), f"{nm}_rel_error_pct": 100 * r, f"{nm}_rel_lo": 100 * rl, f"{nm}_rel_hi": 100 * rh,
                            f"{nm}_mean_abs_error_points": float((ae * x["arr"]).sum() / x["arr"].sum())})
            erl.append(((D, ph), row))
        one = np.ones(len(R))
        for what, num, den in (("fallback epochs, share", (g["cause"] != "none").astype(float), one),
                               ("smoothing raised the optimiser's capacity, share of epochs", g["raised"].astype(float), one),
                               ("estimated cost after smoothing, relative to the optimiser's", g["cost_applied"], g["cost_opt"])):
            r, lo, hi = boot(num, den, g["seed"])
            off = 1.0 if what.startswith("estimated") else 0.0
            ints.append(((D, what), dict(estimate_pct=100 * (r - off), lo_pct=100 * (lo - off), hi_pct=100 * (hi - off))))
        w = mask(W, W["deadline"] == D)
        v = mask(w, w["violating"])
        for why in sorted(set(v["why"].tolist())):
            r, lo, hi = boot((v["why"] == why).astype(float), np.ones(len(v["why"])), v["seed"])
            ints.append(((D, f"violating windows caused by: {why}"), dict(estimate_pct=100 * r, lo_pct=100 * lo, hi_pct=100 * hi)))
    out["reliability"], out["cold_start_strata"], out["erlang_b_by_phase"], out["intervals"] = rel, stra, erl, ints
    fc, fb = {}, {}
    for i in range(len(E["seed"])):
        k = (E["deadline"][i], E["scenario"][i], E["cause"][i])
        fc[k] = fc.get(k, 0) + 1
    tot = {}
    for (D, sc, _), c in fc.items():
        tot[(D, sc)] = tot.get((D, sc), 0) + c
    out["fallback_causes"] = [((D, sc, cs), dict(epochs=c, share_pct=100 * c / tot[(D, sc)])) for (D, sc, cs), c in fc.items()]
    for key in sorted(set(zip(E["deadline"].tolist(), E["seed"].tolist(), E["eps"].tolist()))):
        m = (E["deadline"] == key[0]) & (E["seed"] == key[1]) & (E["eps"] == key[2])
        fb[key] = dict(epochs=int(m.sum()), fallback=int((E["cause"][m] != "none").sum()), budget_sets_capacity_pct=100 * float(1 - E["free"][m].mean()),
                       mem_2048_or_more_pct=100 * float((E["mem"][m] >= 2048).mean()))
    out["fallback_by_trace"] = list(fb.items())
    sm = []
    for D in sorted(set(E["deadline"].tolist())):
        m = E["deadline"] == D
        a, b = E["cost_opt"][m].sum(), E["cost_applied"][m].sum()
        sm.append(((D,), dict(epochs=int(m.sum()), raised_pct=100 * float(E["raised"][m].mean()), estimated_cost_optimiser=a, estimated_cost_applied=b,
                               increase_pct=100 * (b / a - 1))))
    out["smoothing"] = sm
    Dmax = max(W["deadline"].tolist())
    wv = []
    for sc in sorted(set(W["scenario"].tolist())):
        r = W["records"][(W["deadline"] == Dmax) & (W["scenario"] == sc)]
        wv.append(((sc,), dict(windows=len(r), empty=int((r == 0).sum()), below_100_records=int((r < 100).sum()), fewest=r.min(), median=float(np.median(r)), most=r.max())))
    out["window_volume"] = wv
    vc, vt = {}, {}
    for i in np.flatnonzero(W["violating"]):
        k = (W["deadline"][i], W["scenario"][i], W["why"][i])
        vc[k] = vc.get(k, 0) + 1
        vt[k[:2]] = vt.get(k[:2], 0) + 1
    out["violating_window_causes"] = [(k, dict(windows=c, share_pct=100 * c / vt[k[:2]])) for k, c in vc.items()]
    lr = []
    for D in sorted(set(W["deadline"].tolist())):
        g = mask(W, W["deadline"] == D)
        bad = g["violating"]
        wk = {}
        for i in range(len(g["seed"])):
            k = (g["seed"][i], g["scenario"][i])
            a, b = wk.get(k, (0.0, 0.0))
            wk[k] = (a + g["late"][i], b + g["records"][i])
        lr.append(((D,), dict(weeks=len(g["seed"]) // 672, windows=len(g["seed"]), violating_pct=100 * bad.mean(), late_share_pct=100 * g["late"].sum() / g["records"].sum(),
                              late_records_in_violating_windows_pct=100 * g["late"][bad].sum() / max(g["late"].sum(), 1),
                              violating_windows_with_burst_pct=100 * g["burst"][bad].mean() if bad.any() else np.nan,
                              weeks_with_late_share_above_1pct=sum(1 for a, b in wk.values() if a / b > 0.01))))
    out["late_record_concentration"] = lr
    cs = []
    for D in sorted({m["deadline"] for m in M}):
        rows = [m for m in M if m["deadline"] == D]
        for c in range(5):
            o, i = sum(m[f"obs{c}"] for m in rows), sum(m[f"ind{c}"] for m in rows)
            cs.append(((D, c), dict(observed_records=o, if_stages_independent=i, ratio=o / i if i else np.nan)))
    out["cold_stages_per_record"] = cs
    return out


KEYS = {"reliability": ("deadline_s", "prediction", "bin_lo", "bin_hi"), "cold_start_strata": ("deadline_s", "stratum", "level", "cold_stages"),
        "erlang_b_by_phase": ("deadline_s", "phase"), "intervals": ("deadline_s", "quantity"), "fallback_causes": ("deadline", "scenario", "cause"),
        "fallback_by_trace": ("deadline", "seed", "eps"), "smoothing": ("deadline",), "window_volume": ("scenario",),
        "violating_window_causes": ("deadline", "scenario", "why"), "late_record_concentration": ("deadline_s",), "cold_stages_per_record": ("deadline_s", "cold_stages")}


def norm(x):
    try:
        f = float(x)
        return f"{f:.6g}"
    except (TypeError, ValueError):
        return str(x)


if __name__ == "__main__":
    run, tabdir = sys.argv[1:3]
    o = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--"))
    pre = o.get("prefix", "R3-D")
    E, W, M = collect(run, o.get("forecasts", os.path.join(run, "forecasts")))
    mine = tables(E, W, M)
    worst, n, bad, missing = 0.0, 0, 0, 0
    report = []
    for name, rows in mine.items():
        with open(os.path.join(tabdir, f"{pre}_{name}.csv"), encoding="utf-8") as fh:
            T = list(csv.DictReader(fh))
        idx = {tuple(norm(r[k]) for k in KEYS[name]): r for r in T}
        tw, tn = 0.0, 0
        for k, vals in rows:
            r = idx.get(tuple(norm(x) for x in k))
            if r is None:
                missing += 1
                print("MISSING ROW", name, k)
                continue
            for f, v in vals.items():
                if r.get(f, "") == "" and (v is None or (isinstance(v, float) and np.isnan(v))):
                    continue
                e = abs(float(r[f]) - float(v)) / max(abs(float(v)), 1e-6)   # relative; the floor only for values near zero (most values here are probabilities)
                tw, tn = max(tw, e), tn + 1
                if e > 1e-5:
                    bad += 1
                    if bad <= 25:
                        print("DIFF", name, k, f, r[f], v)
        extra = len(T) - len(rows)
        report.append(f"  {name}: {len(rows)} rows ({'+' if extra > 0 else ''}{extra} in the table not recomputed), {tn} numbers, largest relative difference {tw:.2e}")
        worst, n = max(worst, tw), n + tn
    print("\n".join(report))
    print(f"{len(set(E['seed'].tolist()))} traces; {n} numbers compared with {pre}_*.csv over 11 tables; largest relative difference {worst:.2e}; "
          f"{bad} above 1e-5; {missing} rows not found")
    sys.exit(0 if bad == 0 and missing == 0 else 1)
