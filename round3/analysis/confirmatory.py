#!/usr/bin/env python3
"""Statistics of PROTOCOL_v3, sections 6 and 7: paired comparisons, decisions, Holm sensitivity, frontiers.

  python round3/analysis/confirmatory.py <run dir> <out dir> [--prefix=R3-A] [--incomplete=yes]
It stops if a trace, a test week or the single code and plan version is missing (--incomplete=yes: development checks only).
A trace is left out only if <run dir>/excluded_traces.json lists it with the two failed attempts that PROTOCOL_v3, section 11 requires; it is then left
out for every method and named in the summary.
Reads the driver's outputs (selection.json, val.json, test_<scenario>.json of every trace) and writes CSV tables and one
JSON. Unit of analysis: the trace. A trace's value is the mean of its test weeks. Every interval is a two-sided 95% t
interval over traces unless the name says otherwise; a trace-level bootstrap is reported beside the primary intervals.
Definitions are frozen with the protocol; the script has no option that changes them."""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

COST_MARGIN, VIOL_MARGIN, ALPHA = 2.0, 0.5, 0.05            # percent, points, two-sided
PRIMARY = [("C1'", "QuantProv-q90"), ("C2'", "Reactive"), ("C3'", "MemAdapt-q90")]
SECONDARY = [("S1", "PRISM+screen"), ("S2", "PredHead+S")]
LEVELS = ["central", "lower", "upper", "base"]               # central is primary
TARGETS = [0.25, 0.5, 1.0, 1.5, 2.0]                         # violating-window rates (%) for matched-compliance costs
BOOT, BOOT_SEED = 10_000, 20261209


# ---- loading ----------------------------------------------------------------------------------------------------------
def load(run):
    plan = json.load(open(os.path.join(run, "plan.json"), encoding="utf-8"))
    seeds = sorted((d for d in os.listdir(run) if d.isdigit()), key=int)
    S = {int(s): json.load(open(os.path.join(run, s, "selection.json"), encoding="utf-8")) for s in seeds}
    T = {(int(s), sc): json.load(open(os.path.join(run, s, f"test_{sc}.json"), encoding="utf-8")) for s in seeds
         for sc in plan["scenarios"] if os.path.exists(os.path.join(run, s, f"test_{sc}.json"))}
    return plan, S, T


def exclusions(run):
    """Traces removed after two technical failures (PROTOCOL_v3, section 11): {seed: reason}."""
    p = os.path.join(run, "excluded_traces.json")
    if not os.path.exists(p):
        return {}
    X = json.load(open(p, encoding="utf-8"))
    for x in X:
        if len(x.get("failed_attempts", [])) < 2 or not x.get("reason"):
            raise SystemExit(f"exclusion of trace {x.get('seed')} does not document two failed attempts and a reason")
    return {int(x["seed"]): x["reason"] for x in X}


def completeness(plan, S, T, expected=None, excluded=()):
    seeds = sorted(S)
    want = [s for s in (expected or plan.get("seeds") or seeds) if s not in excluded]
    stamps = {(x["stamp"]["plan_sha256"], x["stamp"]["code_sha256"]) for x in list(S.values()) + list(T.values())}
    return dict(expected_traces=len(want), traces_found=len(seeds), missing_traces=sorted(set(want) - set(seeds)), excluded_traces=sorted(excluded),
                expected_test_weeks=len(want) * len(plan["scenarios"]), test_weeks_found=len(T),
                one_plan_and_code=len(stamps) == 1, stamps=sorted(map(list, stamps)))


def cost_of(r, level):
    return r["cost"] if level == "base" else r["cost_ext"][level]


def long_table(plan, S, T):
    """One row per trace, scenario, deadline and role."""
    rows = []
    for (seed, sc), t in T.items():
        for r in t["runs"]:
            for role in r["roles"]:
                kind, *rest = role.split("|")
                if kind == "selected":
                    fam, ds = rest[0], [rest[1]]
                elif kind == "reference":
                    fam, ds = rest[0], ([rest[1]] if len(rest) > 1 else list(r["outcome"]))
                else:                                  # a policy that reads the deadline counts only at the deadline it was run for
                    fam, ds = r["family"], ([f"{float(r['deadline']):g}"] if r.get("deadline") is not None else list(r["outcome"]))
                for d in ds:
                    o = r["outcome"][d]
                    rows.append(dict(kind=kind, name=fam, seed=seed, scenario=sc, deadline=float(d), family=r["family"], mem=r["mem"],
                                     param=r["param"], viol=100 * o["violating_window_rate"], attain=100 * o["record_attainment"],
                                     met=bool(o["slo_met"]), late=o["late_records"], worst=o["worst_window_attainment"],
                                     mean_latency=r["mean_latency"], provisioned=r["mean_provisioned"],
                                     orch_req=r["orchestration"]["requests"], orch_dur=r["orchestration"]["duration"],
                                     mem_ge_2048=sum(v for m, v in r["mem_share"].items() if int(m) >= 2048),
                                     **{lv: cost_of(r, lv) for lv in LEVELS},
                                     **({f"prism_{k}": v for k, v in r["prism"].items()} if "prism" in r else {})))
    return pd.DataFrame(rows)


def per_trace(L):
    g = L.groupby(["kind", "name", "deadline", "seed"])
    P = g.agg(**{lv: (lv, "mean") for lv in LEVELS}, viol=("viol", "mean"), attain=("attain", "mean"), weeks=("viol", "size"),
              weeks_met=("met", "sum"), provisioned=("provisioned", "mean"), mem=("mem", "first"), param=("param", "first"),
              mem_ge_2048=("mem_ge_2048", "mean"), orch=("orch_dur", "mean"), orch_req=("orch_req", "mean")).reset_index()
    return P


# ---- inference ----------------------------------------------------------------------------------------------------------
def t_ci(x, conf=0.95):
    x = np.asarray(x, float)
    h = stats.t.ppf(0.5 + conf / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan
    return float(x.mean()), float(x.mean() - h), float(x.mean() + h)


def p_zero(x):
    x = np.asarray(x, float)
    if np.ptp(x) == 0:
        return 1.0 if x[0] == 0 else 0.0
    return float(stats.ttest_1samp(x, 0.0).pvalue)


def p_tost(x, m):
    """Two one-sided t tests against +-m: the larger p. Below ALPHA/2 exactly when the 95% interval lies inside +-m."""
    x = np.asarray(x, float)
    se = x.std(ddof=1) / np.sqrt(len(x))
    if se == 0:
        return 0.0 if abs(x[0]) < m else 1.0
    return float(max(stats.t.sf((x.mean() + m) / se, len(x) - 1), stats.t.cdf((x.mean() - m) / se, len(x) - 1)))


def boot_ci(x):
    rng = np.random.default_rng(BOOT_SEED)
    x = np.asarray(x, float)
    b = x[rng.integers(0, len(x), (BOOT, len(x)))].mean(1)
    return float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def cost_label(lo, hi):
    diff = "PRISM costlier" if lo > 0 else "PRISM cheaper" if hi < 0 else "no difference shown"
    return diff + ("; equivalent within 2%" if lo > -COST_MARGIN and hi < COST_MARGIN else "; equivalence not shown")


def viol_label(lo, hi):
    diff = "PRISM violates more" if lo > 0 else "PRISM violates fewer" if hi < 0 else "no difference shown"
    return diff + ("; similar compliance" if lo > -VIOL_MARGIN and hi < VIOL_MARGIN else "; similar compliance not shown")


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p, kind="stable")
    a = np.maximum.accumulate((len(p) - np.arange(len(p))) * p[o])
    out = np.empty(len(p))
    out[o] = np.minimum(a, 1.0)
    return out


def paired(P, deadlines, comps, level):
    rows, raw = [], {}
    sel = P[P.kind == "selected"]
    for d in deadlines:
        a = sel[(sel.name == "PRISM") & (sel.deadline == d)].set_index("seed").sort_index()
        for cid, comp in comps:
            b = sel[(sel.name == comp) & (sel.deadline == d)].set_index("seed").sort_index()
            if not len(b):
                continue
            assert list(a.index) == list(b.index), (cid, d)
            dc, dv = 100 * (a[level] / b[level] - 1), a.viol - b.viol
            raw[(cid, d)] = (dc.to_numpy(), dv.to_numpy())
            (mc, lo, hi), (mv, vl, vh) = t_ci(dc), t_ci(dv)
            bc, bv = boot_ci(dc), boot_ci(dv)
            similar = vl > -VIOL_MARGIN and vh < VIOL_MARGIN
            rows.append(dict(comparison=cid, comparator=comp, deadline_s=d, cost_level=level, traces=len(dc),
                             prism_cost=a[level].mean(), comparator_cost=b[level].mean(), cost_pct=mc, cost_lo=lo, cost_hi=hi,
                             cost_pct_of_means=100 * (a[level].mean() / b[level].mean() - 1), cost_boot_lo=bc[0], cost_boot_hi=bc[1],
                             cost_p=p_zero(dc), cost_equivalence_p=p_tost(dc, COST_MARGIN), cost_call=cost_label(lo, hi),
                             traces_cheaper=int((dc < 0).sum()), traces_costlier=int((dc > 0).sum()),
                             prism_viol=a.viol.mean(), comparator_viol=b.viol.mean(), viol_points=mv, viol_lo=vl, viol_hi=vh,
                             viol_boot_lo=bv[0], viol_boot_hi=bv[1], viol_p=p_zero(dv), viol_equivalence_p=p_tost(dv, VIOL_MARGIN),
                             viol_call=viol_label(vl, vh), traces_fewer=int((dv < -1e-9).sum()), traces_more=int((dv > 1e-9).sum()),
                             prism_weeks_met=int(a.weeks_met.sum()), comparator_weeks_met=int(b.weeks_met.sum()), weeks=int(a.weeks.sum()),
                             reading="similar compliance: costs can be compared" if similar else "similar compliance not shown: cost-compliance trade-off"))
    return pd.DataFrame(rows), raw


def billing_table(Q):
    """A call is billing-sensitive if it differs between the central, lower, upper and published billing models."""
    rows = []
    for (c, comp, d), g in Q.groupby(["comparison", "comparator", "deadline_s"], sort=False):
        g = g.set_index("cost_level")
        rows.append(dict(comparison=c, comparator=comp, deadline_s=d, **{f"cost_pct_{lv}": g.cost_pct[lv] for lv in LEVELS}, **{f"call_{lv}": g.cost_call[lv] for lv in LEVELS},
                         billing_sensitive=g.cost_call.nunique() > 1))
    return pd.DataFrame(rows)


def holm_table(Q):
    """Family: the six primary comparisons (C1'-C3' at two deadlines), per endpoint; and both endpoints together.
    A difference is shown if p < 0.05; an equivalence (or similar compliance) if the larger one-sided p < 0.025, adjusted or not.
    The *_changes columns name every decision that the adjustment reverses."""
    H = Q[["comparison", "deadline_s", "cost_p", "viol_p", "cost_equivalence_p", "viol_equivalence_p"]].copy()
    for c in ("cost_p", "viol_p", "cost_equivalence_p", "viol_equivalence_p"):
        H[c + "_holm"] = holm(H[c])
    both = holm(np.concatenate([H.cost_p, H.viol_p]))
    H["cost_p_holm_both_endpoints"], H["viol_p_holm_both_endpoints"] = both[:len(H)], both[len(H):]
    for e in ("cost", "viol"):
        H[f"{e}_difference_shown"], H[f"{e}_difference_shown_holm"] = H[f"{e}_p"] < ALPHA, H[f"{e}_p_holm"] < ALPHA
        H[f"{e}_difference_shown_holm_both_endpoints"] = H[f"{e}_p_holm_both_endpoints"] < ALPHA
        H[f"{e}_equivalence_shown"], H[f"{e}_equivalence_shown_holm"] = H[f"{e}_equivalence_p"] < ALPHA / 2, H[f"{e}_equivalence_p_holm"] < ALPHA / 2
        H[f"{e}_decision_changes_with_holm"] = ((H[f"{e}_difference_shown"] != H[f"{e}_difference_shown_holm"]) | (H[f"{e}_equivalence_shown"] != H[f"{e}_equivalence_shown_holm"])
                                                | (H[f"{e}_difference_shown"] != H[f"{e}_difference_shown_holm_both_endpoints"]))
    return H


def simultaneous(raw):
    """Bonferroni intervals: joint 95% over the six comparisons, per endpoint."""
    conf = 1 - ALPHA / len(raw)
    out = []
    for (cid, d), (dc, dv) in raw.items():
        (m, lo, hi), (v, vl, vh) = t_ci(dc, conf), t_ci(dv, conf)
        out.append(dict(comparison=cid, deadline_s=d, confidence=conf, cost_pct=m, cost_lo=lo, cost_hi=hi, viol_points=v, viol_lo=vl, viol_hi=vh))
    return pd.DataFrame(out)


# ---- frontiers and cost at matched compliance ---------------------------------------------------------------------------
RATE_TOL = 1e-9    # percentage points; distinct rates differ by at least 100 / (4 x 672) = 0.0372 points


def envelope(pts):
    """Efficient points (violating rate ascending, cost strictly falling) of one trace's grid.
    A rate is a mean over test weeks of window counts, so two settings with the same number of violating windows can differ in the last bit
    of their mean; rates within RATE_TOL are one rate, and only the cheaper point is kept. (Correction D-1 of DEVIATIONS_v3.md: the frozen
    version compared the floats exactly, kept both points and could charge the costlier one at that rate.)"""
    keep, best = [], np.inf
    for v, c in sorted(pts):
        if keep and v - keep[-1][0] <= RATE_TOL:
            if c < keep[-1][1] - 1e-9:
                keep[-1] = (keep[-1][0], c)
                best = c
            continue
        if c < best - 1e-9:
            keep.append((v, c))
            best = c
    return keep


def cost_at(env, v):
    """Cost at violating rate v, linear between neighbouring efficient points. None below the lowest rate reached. At or
    above the cheapest point's rate the family's cheapest point already satisfies v, so its cost applies."""
    if v < env[0][0] - 1e-9:
        return None
    for (v0, c0), (v1, c1) in zip(env, env[1:]):
        if v <= v1:
            return c0 + (c1 - c0) * (v - v0) / (v1 - v0) if v1 > v0 else min(c0, c1)
    return env[-1][1]


def frontier_tables(L, P, deadlines, level="central"):
    F = L[L.kind.isin(["frontier"])]
    F = F.groupby(["family", "mem", "param", "deadline", "seed"], dropna=False).agg(cost=(level, "mean"), viol=("viol", "mean"), weeks=("viol", "size")).reset_index()
    M = F.groupby(["family", "mem", "param", "deadline"], dropna=False).agg(
        traces=("seed", "size"), cost=("cost", "mean"), cost_sd=("cost", "std"), viol=("viol", "mean"), viol_sd=("viol", "std")).reset_index()
    env = {(f, d, s): envelope(list(zip(g.viol, g.cost))) for (f, d, s), g in F.groupby(["family", "deadline", "seed"])}
    fams = [f for f in dict.fromkeys(F.family) if f != "PRISM"]
    seeds = sorted(F.seed.unique())
    fixed, own = [], []
    sel = P[(P.kind == "selected") & (P.name == "PRISM")].set_index(["deadline", "seed"])
    for d in deadlines:
        for f in fams:
            for v in TARGETS:
                q = [(cost_at(env[("PRISM", d, s)], v), cost_at(env[(f, d, s)], v)) for s in seeds]
                both = [(a, b) for a, b in q if a is not None and b is not None]
                row = dict(deadline_s=d, comparator=f, target_viol_pct=v, traces=len(seeds), prism_reaches=sum(a is not None for a, _ in q),
                           comparator_reaches=sum(b is not None for _, b in q), common_support=len(both))
                if len(both) >= 0.8 * len(seeds):
                    m, lo, hi = t_ci([100 * (a / b - 1) for a, b in both])
                    row.update(prism_minus_comparator_pct=m, lo=lo, hi=hi, prism_cost=np.mean([a for a, _ in both]), comparator_cost=np.mean([b for _, b in both]),
                               reading=cost_label(lo, hi))
                else:
                    row["reading"] = "no common operating region on at least 80% of traces: not compared"
                fixed.append(row)
            got = [(sel.loc[(d, s), level], cost_at(env[(f, d, s)], sel.loc[(d, s), "viol"]), sel.loc[(d, s), "viol"]) for s in seeds]
            ok = [(a, b, v) for a, b, v in got if b is not None]
            row = dict(deadline_s=d, comparator=f, traces=len(seeds), comparator_reaches_prism_rate=len(ok), prism_viol_pct=float(np.mean([g[2] for g in got])))
            if len(ok) >= 0.8 * len(seeds):
                m, lo, hi = t_ci([100 * (a / b - 1) for a, b, _ in ok])
                row.update(prism_minus_comparator_pct=m, lo=lo, hi=hi, reading=cost_label(lo, hi))
            else:
                row["reading"] = "comparator's grid does not reach PRISM's rate on at least 80% of traces: not compared"
            own.append(row)
    return F, M, pd.DataFrame(fixed), pd.DataFrame(own)


def selections(S):
    rows, front = [], []
    for seed, x in S.items():
        for s in x["selections"]:
            rows.append(dict(seed=seed, deadline_s=s["deadline"], family=s["family"], memory_mb=s["mem"], parameter=s["param"],
                             compliant_on_validation=s["compliant"], val_cost=s["val_cost"], val_viol_pct=100 * s["val_viol"],
                             values_added=" ".join(f"{e['param']:g}" for e in s["expansions"]), at_hard_limit=s["at_hard_limit"]))
            front += [dict(seed=seed, deadline_s=s["deadline"], family=s["family"], memory_mb=q["mem"], parameter=q["param"], val_cost=q["cost"],
                           val_viol_pct=100 * q["viol"], selected=q["mem"] == s["mem"] and q["param"] == s["param"]) for q in s["grid_rows"]]
    return pd.DataFrame(rows), pd.DataFrame(front)


def main(run, out, prefix, incomplete=False):
    plan, S, T = load(run)
    ex = exclusions(run)
    S, T = {k: v for k, v in S.items() if k not in ex}, {k: v for k, v in T.items() if k[0] not in ex}
    comp = completeness(plan, S, T, excluded=ex)
    if not incomplete and (comp["missing_traces"] or comp["test_weeks_found"] != comp["expected_test_weeks"] or not comp["one_plan_and_code"]):
        raise SystemExit("not analysed, the run is incomplete: " + json.dumps({k: v for k, v in comp.items() if k != "stamps"}))
    os.makedirs(out, exist_ok=True)
    L = long_table(plan, S, T)
    P = per_trace(L)
    ds = [float(d) for d in plan["deadlines"]]
    tabs, js = {}, dict(run=os.path.basename(os.path.normpath(run)), completeness=comp, excluded={str(k): v for k, v in ex.items()},
                        margins=dict(cost_pct=COST_MARGIN, viol_points=VIOL_MARGIN))
    Q = []
    for lv in LEVELS:
        q, raw = paired(P, ds, PRIMARY, lv)
        Q.append(q)
        if lv == "central":
            tabs["paired_holm"], tabs["paired_simultaneous"] = holm_table(q), simultaneous(raw)
    tabs["paired_primary"] = pd.concat(Q, ignore_index=True)
    tabs["paired_secondary"] = pd.concat([paired(P, ds, SECONDARY, lv)[0] for lv in LEVELS], ignore_index=True)
    tabs["billing_sensitivity"] = billing_table(pd.concat([tabs["paired_primary"], tabs["paired_secondary"]], ignore_index=True))
    bysc = []
    for sc in plan["scenarios"]:
        q, _ = paired(per_trace(L[L.scenario == sc]), ds, PRIMARY + SECONDARY, "central")
        bysc.append(q.assign(scenario=sc))
    tabs["paired_by_scenario_exploratory"] = pd.concat(bysc, ignore_index=True)
    g = P[P.kind != "frontier"].groupby(["kind", "name", "deadline"])
    tabs["family_means"] = g.agg(traces=("seed", "size"), **{lv: (lv, "mean") for lv in LEVELS}, central_lo=("central", lambda x: t_ci(x)[1]),
                                 central_hi=("central", lambda x: t_ci(x)[2]), viol=("viol", "mean"), viol_lo=("viol", lambda x: t_ci(x)[1]),
                                 viol_hi=("viol", lambda x: t_ci(x)[2]), attain=("attain", "mean"), weeks_met=("weeks_met", "sum"), weeks=("weeks", "sum"),
                                 provisioned=("provisioned", "mean"), mem_ge_2048=("mem_ge_2048", "mean"), orchestration_duration=("orch", "mean"),
                                 orchestration_requests=("orch_req", "mean")).reset_index()
    tabs["per_trace"] = P[P.kind != "frontier"]
    tabs["selections"], tabs["validation_frontiers"] = selections(S)
    if (L.kind == "frontier").any():                       # every billing level, central first (PROTOCOL_v3, sections 5 and 7)
        parts = [(lv,) + frontier_tables(L, P, ds, lv) for lv in LEVELS]
        F, M = parts[0][1], parts[0][2]
        fixed = pd.concat([x[3].assign(cost_level=x[0]) for x in parts], ignore_index=True)
        own = pd.concat([x[4].assign(cost_level=x[0]) for x in parts], ignore_index=True)
        tabs.update(test_frontier_per_trace=F, test_frontier_means=M, matched_fixed_targets=fixed, matched_at_prism_rate=own)
    for n, df in tabs.items():
        df.to_csv(os.path.join(out, f"{prefix}_{n}.csv"), index=False, lineterminator="\n", float_format="%.6g")
    js["tables"] = {n: len(df) for n, df in tabs.items()}
    json.dump(js, open(os.path.join(out, f"{prefix}_summary.json"), "w", newline="\n"), indent=1)
    return comp, tabs


if __name__ == "__main__":
    opts = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--"))
    c, t = main(sys.argv[1], sys.argv[2], opts.get("prefix", "R3-A"), opts.get("incomplete") == "yes")
    print(json.dumps(c, indent=1))
    pd.set_option("display.width", 250, "display.max_columns", 60)
    q = t["paired_primary"]
    print(q[q.cost_level == "central"][["comparison", "comparator", "deadline_s", "cost_pct", "cost_lo", "cost_hi", "cost_call", "viol_points", "viol_lo",
                                        "viol_hi", "viol_call", "prism_weeks_met", "comparator_weeks_met", "weeks"]].to_string(index=False))
