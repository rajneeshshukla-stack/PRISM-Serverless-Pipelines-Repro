#!/usr/bin/env python3
"""Where the optimizer pays (R2-Maj-25; task C8): one row per condition the evaluation varied, mapped to the five conditions [reviewer request removed]
([reviewer text removed]),
with its evidence, evidence class, PRISM's cost and compliance against the tuned q0.9 rule and against reactive provisioning, and
the reading. Every number is read from a verified table in <tables dir>; the script computes nothing new, only ranges and selections of rows. A row
whose table does not exist yet is written as pending.
  python regime_table.py <tables dir> <out csv>"""
import os
import sys

import pandas as pd


def fmt(c, lo=None, hi=None, unit="%", nd=1):
    s = f"{c:+.{nd}f}{unit}"
    return s if lo is None else s + f" [{lo:+.{nd}f}, {hi:+.{nd}f}]"


def pts(v):
    return f"{v:+.2f} points"


def rng(xs, unit="%"):
    xs = list(xs)
    return f"{min(xs):+.1f}{unit} to {max(xs):+.1f}{unit}"


def worse(D, key, label):
    """Conditions in which PRISM was costlier than the q0.9 rule (interval above 0) and violated more than 0.5 points more windows (point estimate)."""
    q = D[(D.comparator == "QuantProv-q90") & (D.cost_lo > 0) & (D.viol_points > 0.5)]
    return "; ".join(f"{label}{getattr(x, key)} at {x.deadline_s:g} s: {fmt(x.cost_pct, x.cost_lo, x.cost_hi)}, {pts(x.viol_points)} [{x.viol_lo:+.2f}, {x.viol_hi:+.2f}]"
                     for x in q.itertuples())


def startup_other(Mq, Pq):
    """Post hoc (R3-T16q): the start-ups at which on-demand execution at 2048 MB meets the 2% target (every start-up up to that one), and the q0.9 rule's
    cost relative to it where both meet the target."""
    od, qq = Mq[Mq.method == "On demand, 2048 MB"], Mq[Mq.method == "QuantProv-q90"]
    lim = {}
    for d, g in od.groupby("deadline_s"):
        g = g.sort_values("startup_s")
        ok = (g.violating_pct <= 2.0).cummin()
        lim[d] = float(g.startup_s[ok].max())
    cc = Pq[(Pq.base == "QuantProv-q90") & (Pq.comparator == "On demand, 2048 MB")]
    vals = [float(r.cost_pct) for r in cc.itertuples() if r.startup_s <= lim[r.deadline_s]
            and float(qq[(qq.startup_s == r.startup_s) & (qq.deadline_s == r.deadline_s)].violating_pct.iloc[0]) <= 2.0]
    return (f"on-demand at 2048 MB meets the target up to {lim[12.0]:g} s (12 s) or {lim[14.5]:g} s (14.5 s); where both meet it, the q0.9 rule's partial "
            f"provisioning costs {rng(vals)} relative to it (post hoc)")


def startup_other_a(Mq, Pq):
    """Post hoc (R3-T16Aq), Configuration A at 14.5 s: the start-ups at which on-demand execution at 1024 MB, the cheapest size, meets the 2% target
    (every start-up up to that one), and the q0.9 rule's cost relative to it where both meet the target."""
    od = Mq[(Mq.method == "On demand, 1024 MB") & (Mq.deadline_s == 14.5)].sort_values("startup_s")
    qq = Mq[(Mq.method == "QuantProv-q90") & (Mq.deadline_s == 14.5)]
    ok = (od.violating_pct <= 2.0).cummin()
    lim = float(od.startup_s[ok].max())
    cc = Pq[(Pq.base == "QuantProv-q90") & (Pq.comparator == "On demand, 1024 MB") & (Pq.deadline_s == 14.5)]
    vals = [float(r.cost_pct) for r in cc.itertuples() if r.startup_s <= lim
            and float(qq[qq.startup_s == r.startup_s].violating_pct.iloc[0]) <= 2.0]
    one = f"{min(vals):+.1f}" == f"{max(vals):+.1f}"      # the range's ends agree to the decimal shown: one number, not "x% to x%"
    return (f"on-demand at 1024 MB meets the target up to {lim:g} s (14.5 s); where both meet it, the q0.9 rule's partial provisioning costs "
            + (f"{fmt(min(vals))} relative to it at each of these start-ups" if one else f"{rng(vals)} relative to it") + " (post hoc)")


# Configuration A burst row (9A): written after the R3-T19A reading (04_results/logs/R3-T19A_reading.log: bursts_reading.py at cf02819 and
# configuration_dependence.py at f273add, applied to the verified tables); no result numbers here, so verify_regime_table.py derives the same cells
BURSTS_A_OTHER = "no lead over the unsmoothed rules at any distance; smoothing changed no rule's violating windows distinguishably from zero"
BURSTS_A_READING = ("No difference from the q0.9 rule in cost or violating windows was shown in any scenario, and under irregular bursts every method, PRISM "
                    "included, missed the target; the lead and the premium that PRISM showed against that rule under Configuration B were not shown "
                    "under Configuration A.")                     # each configuration's result, no claim about their difference (audit of cycle 3, C3-03)


def main(tables, out):
    T = lambda n: pd.read_csv(os.path.join(tables, n)) if os.path.exists(os.path.join(tables, n)) else None  # noqa: E731
    rows = []

    def add(condition, named, evidence, cls, vs_q, vs_r, other, reading):
        rows.append(dict(condition=condition, reviewer_condition=named, evidence=evidence, evidence_class=cls, prism_vs_q09_rule=vs_q,
                         prism_vs_reactive=vs_r, other=other, reading=reading))

    # 1. the held-out evaluation (prespecified)
    P, M = T("R3-A_paired_primary.csv"), T("R3-A1_matched_at_prism_rate.csv")
    P = P[P.cost_level == "central"]
    g = lambda comp, d: P[(P.comparator == comp) & (P.deadline_s == d)].iloc[0]  # noqa: E731
    m = lambda comp, d: M[(M.comparator == comp) & (M.deadline_s == d) & (M.cost_level == "central")].iloc[0]  # noqa: E731
    add("Held-out evaluation: Configuration B, declared 6 s start-up", "reference point", "R3-A_paired_primary, R3-A1_matched_at_prism_rate", "prespecified",
        "; ".join(f"{d:g} s: {fmt(g('QuantProv-q90', d).cost_pct, g('QuantProv-q90', d).cost_lo, g('QuantProv-q90', d).cost_hi)}, {pts(g('QuantProv-q90', d).viol_points)}" for d in (14.5, 12.0)),
        "; ".join(f"{d:g} s: {fmt(g('Reactive', d).cost_pct, g('Reactive', d).cost_lo, g('Reactive', d).cost_hi)}, {pts(g('Reactive', d).viol_points)}" for d in (14.5, 12.0)),
        "at PRISM's own rate, the q0.9 rule's frontier: " + "; ".join(f"{d:g} s {fmt(m('QuantProv-q90', d).prism_minus_comparator_pct, m('QuantProv-q90', d).lo, m('QuantProv-q90', d).hi)}" for d in (14.5, 12.0)),
        "PRISM buys fewer violating windows at a higher cost than the q0.9 rule (a trade-off) and is cheaper than reactive provisioning; at its own compliance the rule costs within 2%.")
    # 2. varying cold-start costs: the start-up sweep
    S = T("R3-T16_paired.csv")
    q = S[S.comparator == "QuantProv-q90"]
    r = S[S.comparator == "Reactive"]
    add("Application start-up 0.5-8 s, Configuration B", "varying cold-start costs", "R3-T16 (with R3-T16q)", "development",
        "; ".join(f"{d:g} s: {rng(q[q.deadline_s == d].cost_pct)}" for d in (14.5, 12.0)),
        "; ".join(f"{d:g} s: {fmt(r[(r.deadline_s == d) & (r.startup_s == 0.5)].cost_pct.iloc[0])} at 0.5 s, {fmt(r[(r.deadline_s == d) & (r.startup_s == 8)].cost_pct.iloc[0])} at 8 s" for d in (14.5, 12.0)),
        startup_other(T("R3-T16q_means.csv"), T("R3-T16q_paired.csv")),
        "No start-up at which PRISM is cheaper than every tuned method; its advantage over reactive provisioning needs start-ups of at least 4.5-6 s.")
    # 2A. the same sweep under Configuration A (cycle 3; 14.5 s, the one deadline of its runs)
    SA = T("R3-T16A_paired.csv")
    if SA is None:
        add("Application start-up 0.5-8 s, Configuration A (14.5 s)", "varying cold-start costs", "R3-T16A", "development", "pending", "pending", "pending", "pending")
    else:
        qa = SA[(SA.comparator == "QuantProv-q90") & (SA.deadline_s == 14.5)]
        ra = SA[(SA.comparator == "Reactive") & (SA.deadline_s == 14.5)].set_index("startup_s")
        add("Application start-up 0.5-8 s, Configuration A (14.5 s)", "varying cold-start costs", "R3-T16A (with R3-T16Aq)", "development",
            f"14.5 s: {rng(qa.cost_pct)}",
            f"14.5 s: {fmt(ra.loc[0.5].cost_pct)} at 0.5 s, {fmt(ra.loc[8.0].cost_pct)} ({pts(ra.loc[8.0].viol_points)}) at 8 s",
            startup_other_a(T("R3-T16Aq_means.csv"), T("R3-T16Aq_paired.csv")),
            "No start-up at which PRISM is cheaper than every tuned method, as under Configuration B; at 14.5 s its lower cost than reactive provisioning from 3 s "
            "came with more violating windows, so it had no advantage over reactive provisioning at comparable compliance.")
    # 3. varying cold-start costs: the floor of the cold-hit estimate
    A, B = T("R3-T29_paired.csv"), T("R3-T29b_paired.csv")
    if A is not None and B is not None:
        a = A[A.comparator == "MemAdapt-q90"].set_index("deadline_s")
        b = B[B.comparator == "MemAdapt-q90"].set_index("deadline_s")
        add("Floor of PRISM's cold-hit estimate, 0.1 (default) or 0.001", "varying cold-start costs (as PRISM estimates them)", "R3-T29, R3-T29b", "development",
            "vs MemAdapt-q90, default floor: " + "; ".join(f"{d:g} s {fmt(a.loc[d].cost_pct)}" for d in (14.5, 12.0)) + "; floor 0.001: "
            + "; ".join(f"{d:g} s {fmt(b.loc[d].cost_pct, b.loc[d].cost_lo, b.loc[d].cost_hi)}, {pts(b.loc[d].viol_points)}" for d in (14.5, 12.0)),
            "not run", "", "Most of PRISM's premium over the quantile rule, and much of its extra compliance, come from the conservative floor of its cold-hit estimate.")
    # 4. changing execution characteristics: stage correlation and one ingredient at a time
    C = T("R3-T15_paired.csv")
    c = C[C.comparator == "QuantProv-q90"]
    # the stage correlation has no symbol in the texts (rho(m) is the miss probability given a cold start; audit of cycle 3, C3-04)
    add("Stage correlation 0-0.998", "changing execution characteristics", "R3-T15 (with R3-T08)", "development",
        "; ".join(f"{d:g} s: {rng(c[c.deadline_s == d].cost_pct)}" for d in (14.5, 12.0)), "",
        "1024 MB becomes infeasible at 14.5 s between correlations of 0.2 and 0.3; costlier with more violating windows: " + worse(C, "rho", "correlation "),
        "The correlation decides whether 1024 MB is feasible, not which method is cheaper: PRISM costs more than the q0.9 rule at every correlation, and "
        "without correlation (14.5 s), where it kept 1024 MB and the rule moved to the cheaper 2048 MB, it was also not more compliant.")
    I = T("R3-T17_paired.csv")
    i = I[(I.comparator == "QuantProv-q90") & I.ingredient.str.startswith("A+")]
    add("One ingredient of Configuration B at a time", "changing execution characteristics", "R3-T17", "development",
        "; ".join(f"{d:g} s: {rng(i[i.deadline_s == d].cost_pct)}" for d in (14.5, 12.0)), "",
        "the stage correlation alone makes 1024 MB infeasible at 14.5 s; costlier with more violating windows: " + worse(I, "ingredient", ""),
        "No ingredient makes PRISM cheaper than the q0.9 rule; with the measured scaling alone (14.5 s) PRISM kept 1024 MB, the rule moved to the cheaper "
        "2048 MB, and PRISM was costlier and less compliant.")
    # 5. heterogeneous stage performance: per-stage memory (the quantile rule only)
    H = T("R3-T13c_stage_memory_summary.csv")
    if H is None:
        add("Static memory per stage against one shared size", "heterogeneous stage performance", "R3-T13", "development", "pending", "pending", "pending", "pending")
    else:
        add("Static memory per stage against one shared size (the q0.9 rule with PRISM's smoothing)", "heterogeneous stage performance", "R3-T13", "development",
            "not compared (both arms use the q0.9 rule)", "",
            "; ".join(f"{h.deadline_s:g} s: per stage {h.per_stage} vs shared {h.shared}: {fmt(h.cost_pct, h.cost_lo, h.cost_hi)}, {pts(h.points)}" for h in H.itertuples()),
            "Sharing one size did not raise cost: the cheapest per-stage assignment within the same warm-miss allowance cost more at both deadlines "
            "(at 12 s with fewer violating windows, an interval including zero).")
    # 5b. heterogeneous stage performance: the restricted capacity family against the exact per-stage optimum (offline)
    K = T("R3-T09b_concurrency_search_summary.csv")
    km, kh = K[K.case == "as modelled"], K[K.case != "as modelled"]
    add("Exact per-stage capacity against the one-parameter family, on sampled decision epochs", "heterogeneous stage performance", "R3-T09", "exploratory (offline)",
        "not compared", "",
        f"median gap of the family as modelled: {km.gap_median_pct.min():.1f}% to {km.gap_median_pct.max():.1f}% over the budgets; with one stage three times slower to "
        f"start or three times as often cold: {kh.gap_median_pct.min():.1f}% to {kh.gap_median_pct.max():.1f}% (largest single epoch {kh.gap_max_pct.max():.1f}%)",
        "Where one stage differs from the others, a per-stage capacity search would lower the optimizer's estimated cost most (estimates on sampled epochs, not closed loop).")
    # 6. asymmetric resource constraints: not tested
    add("Per-stage concurrency caps or other asymmetric resource limits", "asymmetric resource constraints", "none", "not tested", "", "",
        "uniform per-stage caps of 60 and 40 environments were examined in the submitted Table S5 (fast simulator, Configuration A); caps that differ by stage were not",
        "Not tested in this revision; the tight-deadline runs constrain latency, not resources.")
    # 7. nonlinear billing incentives: billing levels of the held-out evaluation
    L = T("R3-A_billing_sensitivity.csv")
    l1 = L[L.comparator == "QuantProv-q90"]
    add("Billing model: published, lower, central and upper values", "nonlinear billing incentives (only the bounds of the extended billing model)",
        "R3-A_billing_sensitivity", "prespecified (secondary)",
        "; ".join(f"{x.deadline_s:g} s: {rng([x.cost_pct_lower, x.cost_pct_central, x.cost_pct_upper, x.cost_pct_base])}" for x in l1.itertuples()),
        "", f"decisions that change with the billing level: {int(L.billing_sensitive.sum())} of {len(L)}",
        "No primary decision depends on the billing level; tiered or discounted prices were not tested (next row).")
    add("Tiered or discounted prices (volume tiers, savings plans)", "nonlinear billing incentives", "none", "not tested", "", "", "",
        "Not tested: every run bills at the published per-unit prices.")
    # 8. tight deadlines
    D = T("R3-T17b_paired.csv")
    dq = D[D.comparator == "MemAdapt-q90"]
    add("Deadlines of 10, 9 and 8 s", "(latency limits)", "R3-T17b", "development",
        "vs MemAdapt-q90: " + "; ".join(f"{x.deadline_s:g} s {fmt(x.cost_pct)}, {pts(x.viol_points)}" for x in dq.itertuples()), "not run",
        "no method meets the target; at 8 and 9 s no size meets it even warm",
        "No method meets the target at these deadlines; the feasibility screen avoids raising capacity there but runs at the largest size.")
    # 9. workload shift: unseen bursts
    U = T("R3-T19b_bursts_paired.csv")
    u = U[(U.comparison == "PRISM vs QuantProv-q90") & (U.deadline_s == 14.5)]
    ur = U[(U.comparison == "PRISM vs Reactive") & (U.deadline_s == 14.5)]
    off = u[u.scenario.str.startswith("after_")]
    irr = u[u.scenario == "irregular"].iloc[0]
    add("Unseen bursts 15-240 min after a known spike, irregular, another day, Configuration B", "(workload shift)", "R3-T19", "development",
        f"14.5 s, offsets: {rng(off.cost_pct)}, {pts(off.viol_points.min())} to {pts(off.viol_points.max())}; irregular: {fmt(irr.cost_pct)}, {pts(irr.viol_points)}",
        f"14.5 s, irregular: {fmt(ur[ur.scenario == 'irregular'].cost_pct.iloc[0])}, {pts(ur[ur.scenario == 'irregular'].viol_points.iloc[0])}",
        "the lead does not depend on the distance from a known spike",
        "PRISM's small compliance lead, also present without a new burst (R3-T19), is largest under irregular bursts, where it costs 24-41% more.")
    # 9A. the same study under Configuration A (cycle 3; 14.5 s)
    UA = T("R3-T19A_b_bursts_paired.csv")
    if UA is None or BURSTS_A_READING == "pending":
        add("Unseen bursts 15-240 min after a known spike, irregular, another day, Configuration A", "(workload shift)", "R3-T19A", "development",
            "pending", "pending", "pending", "pending")
    else:
        ua = UA[(UA.comparison == "PRISM vs QuantProv-q90") & (UA.deadline_s == 14.5)]
        ura = UA[(UA.comparison == "PRISM vs Reactive") & (UA.deadline_s == 14.5)]
        offa = ua[ua.scenario.str.startswith("after_")]
        irra = ua[ua.scenario == "irregular"].iloc[0]
        add("Unseen bursts 15-240 min after a known spike, irregular, another day, Configuration A", "(workload shift)", "R3-T19A", "development",
            f"14.5 s, offsets: {rng(offa.cost_pct)}, {pts(offa.viol_points.min())} to {pts(offa.viol_points.max())}; irregular: {fmt(irra.cost_pct)}, {pts(irra.viol_points)}",
            f"14.5 s, irregular: {fmt(ura[ura.scenario == 'irregular'].cost_pct.iloc[0])}, {pts(ura[ura.scenario == 'irregular'].viol_points.iloc[0])}",
            BURSTS_A_OTHER, BURSTS_A_READING)
    # 10. real arrival patterns
    W = T("R3-T21_paired.csv")
    if W is not None:
        w = W[W.comparator == "QuantProv-q90"]
        wr = W[W.comparator == "Reactive"]
        add("Five production arrival series (Huawei), Configuration B", "(real arrivals)", "R3-T21", "post hoc",
            "; ".join(f"{x.deadline_s:g} s {fmt(x.cost_pct, x.cost_lo, x.cost_hi)}, {pts(x.viol_points)}" for x in w.itertuples()),
            "; ".join(f"{x.deadline_s:g} s {fmt(x.cost_pct, x.cost_lo, x.cost_hi)}" for x in wr.itertuples()), "only the arrivals are real",
            "No cost advantage over the calibrated rules on real arrival patterns.")
    # 10A. the same series under Configuration A (cycle 3)
    WA = T("R3-T21A_paired.csv")
    if WA is not None:
        wa = WA[WA.comparator == "QuantProv-q90"]
        wra = WA[WA.comparator == "Reactive"]
        add("Five production arrival series (Huawei), Configuration A", "(real arrivals)", "R3-T21A", "post hoc",
            "; ".join(f"{x.deadline_s:g} s {fmt(x.cost_pct, x.cost_lo, x.cost_hi)}, {pts(x.viol_points)}" for x in wa.itertuples()),
            "; ".join(f"{x.deadline_s:g} s {fmt(x.cost_pct, x.cost_lo, x.cost_hi)}" for x in wra.itertuples()), "only the arrivals are real",
            "No cost advantage over the calibrated rules on real arrival patterns; under Configuration A PRISM's cost was not distinguishable from the q0.9 "
            "rule's at either deadline (under Configuration B it was higher at 14.5 s).")
    # 11. memory adaptation within a run
    X = T("R3-T14b_memory_switching_summary.csv")
    if X is not None:
        x = X[(X.arm == "memory chosen hourly") & (X.t_sw_min == 0)]
        add("Memory chosen hourly, with modelled switching overheads", "(dynamic memory)", "R3-T14", "development", "", "",
            "vs holding 1024 MB, no overhead: " + "; ".join(f"budget {y.eps}: {fmt(y.cost_vs_1024_pct, y.cost_lo, y.cost_hi, nd=2)}, {pts(y.points_vs_1024)}" for y in x.itertuples()),
            "Holding one size is at least as cheap without any overhead: the break-even overhead is zero.")
    # 12. recalibration
    Y = T("R3-T18b_recalibration_matched.csv")
    if Y is not None:
        y = Y.dropna(subset=["recalibrated_minus_not_pct"])
        add("Online recalibration on and off, each tuned, Configuration B", "(model component)", "R3-T18", "development", "", "",
            "recalibrated minus not, matched rates: " + "; ".join(f"{d:g} s {rng(y[y.deadline_s == d].recalibrated_minus_not_pct)}" for d in (14.5, 12.0)),
            "Recalibration lowers the cost of strict targets at the tighter deadline and raises it at every matched rate at the looser one.")
    # 12A. the same study under Configuration A (cycle 3; 14.5 s)
    YA = T("R3-T18A_b_recalibration_matched.csv")
    if YA is not None:
        ya = YA.dropna(subset=["recalibrated_minus_not_pct"])
        add("Online recalibration on and off, each tuned, Configuration A (14.5 s)", "(model component)", "R3-T18A", "development", "", "",
            f"recalibrated minus not, matched rates: 14.5 s {rng(ya[ya.deadline_s == 14.5].recalibrated_minus_not_pct)}",
            "Under Configuration A recalibration lowered the cost at matched rates at 14.5 s, improving the attainable trade-off (the opposite of Configuration "
            "B there), and the submitted ablation's direction held in closed loop.")
    # 13. forecast tail
    Z = T("R3-T12_tail_extrapolation_B.csv")
    if Z is None:
        add("Forecast tail above q0.99 cut or three times longer", "(model component)", "R3-T12", "development", "pending", "pending", "pending", "pending")
    else:
        z = Z.groupby(["deadline_s", "tail"]).agg(cost=("closed_loop_cost_change_pct", "mean"), viol=("closed_loop_violating_change_points", "mean")).reset_index()
        add("Forecast tail above q0.99 cut or three times longer", "(model component)", "R3-T12", "development", "", "",
            "closed-loop change, mean over traces and scenarios: " + "; ".join(f"{t.deadline_s:g} s {t.tail}: {fmt(t.cost, nd=2)}, {pts(t.viol)}" for t in z.itertuples()),
            "The extrapolated tail does not change the results on these traces (rule: more than 2% or 0.5 points).")
    R = pd.DataFrame(rows)
    R.insert(0, "row", range(1, len(R) + 1))
    R.to_csv(out, index=False, lineterminator="\n", encoding="utf-8")
    print(f"{len(R)} rows written to {out}; pending: {int((R.reading == 'pending').sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
