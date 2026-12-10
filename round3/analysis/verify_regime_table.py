#!/usr/bin/env python3
"""Check of the regime table R3-T27 (task C8; R2-Maj-25). Written separately from regime_table.py.
  1. For every row, the result numbers shown (numbers followed by % or 'points', and interval bounds in brackets), in the order shown across the three
     result columns, are derived again here from the verified tables by this script's own selections, and must match to the decimals shown; their
     count must match too. Numbers in labels (deadlines, budgets, sizes) are not results and are not compared.
  2. Each of the five conditions [reviewer request removed] appears, every row names an evidence class, and no row is pending.
It does not judge the readings or the descriptive text (the audit does).
  python verify_regime_table.py <R3-T27 csv> <tables dir>"""
import os
import re
import sys

import pandas as pd

NAMED = ["heterogeneous stage performance", "asymmetric resource constraints", "changing execution characteristics", "nonlinear billing incentives",
         "varying cold-start costs"]
RES = re.compile(r"\[([+\-]?\d+(?:\.\d+)?), ([+\-]?\d+(?:\.\d+)?)\]|(?<![\w.])([+\-]?\d+(?:\.\d+)?)(?=%| points)")


def shown(text):
    out = []
    for m in RES.finditer(text):
        out += [m.group(1), m.group(2)] if m.group(1) is not None else [m.group(3)]
    return out



def costlier_less_compliant(D):
    """Rows, in file order, where PRISM's cost interval against the q0.9 rule lies above 0 and its violating windows exceed the rule's by more than 0.5 points."""
    out = []
    for r in D.itertuples():
        if r.comparator == "QuantProv-q90" and r.cost_lo > 0 and r.viol_points > 0.5:
            out += [r.cost_pct, r.cost_lo, r.cost_hi, r.viol_points, r.viol_lo, r.viol_hi]
    return out

def expected(key, T):
    """Result numbers in display order, from this script's own selections."""
    rd = lambda n: pd.read_csv(os.path.join(T, n))  # noqa: E731
    one = lambda D, **k: D.loc[pd.concat([D[c] == v for c, v in k.items()], axis=1).all(axis=1)].iloc[0]  # noqa: E731
    lohi = lambda xs: [min(xs), max(xs)]  # noqa: E731
    out = []
    if key == "R3-A_paired_primary":
        P, M = rd("R3-A_paired_primary.csv"), rd("R3-A1_matched_at_prism_rate.csv")
        for comp in ("QuantProv-q90", "Reactive"):
            for d in (14.5, 12.0):
                r = one(P, comparator=comp, deadline_s=d, cost_level="central")
                out += [r.cost_pct, r.cost_lo, r.cost_hi, r.viol_points]
        for d in (14.5, 12.0):
            r = one(M, comparator="QuantProv-q90", deadline_s=d, cost_level="central")
            out += [r.prism_minus_comparator_pct, r.lo, r.hi]
    elif key == "R3-T16":
        S, Mq, Pq = rd("R3-T16_paired.csv"), rd("R3-T16q_means.csv"), rd("R3-T16q_paired.csv")
        for d in (14.5, 12.0):
            out += lohi(S[(S.comparator == "QuantProv-q90") & (S.deadline_s == d)].cost_pct.tolist())
        for d in (14.5, 12.0):
            out += [one(S, comparator="Reactive", deadline_s=d, startup_s=0.5).cost_pct, one(S, comparator="Reactive", deadline_s=d, startup_s=8.0).cost_pct]
        vals = []
        for d in (12.0, 14.5):
            for s in sorted(Mq.startup_s.unique()):
                od = one(Mq, method="On demand, 2048 MB", deadline_s=d, startup_s=s).violating_pct
                if od > 2.0:
                    break
                if one(Mq, method="QuantProv-q90", deadline_s=d, startup_s=s).violating_pct <= 2.0:
                    vals.append(one(Pq, base="QuantProv-q90", comparator="On demand, 2048 MB", deadline_s=d, startup_s=s).cost_pct)
        out += lohi(vals)
    elif key == "R3-T29":
        A, B = rd("R3-T29_paired.csv"), rd("R3-T29b_paired.csv")
        out += [one(A, comparator="MemAdapt-q90", deadline_s=d).cost_pct for d in (14.5, 12.0)]
        for d in (14.5, 12.0):
            r = one(B, comparator="MemAdapt-q90", deadline_s=d)
            out += [r.cost_pct, r.cost_lo, r.cost_hi, r.viol_points]
    elif key == "R3-T15":
        C = rd("R3-T15_paired.csv")
        for d in (14.5, 12.0):
            out += lohi(C[(C.comparator == "QuantProv-q90") & (C.deadline_s == d)].cost_pct.tolist())
        out += costlier_less_compliant(C)
    elif key == "R3-T17":
        I = rd("R3-T17_paired.csv")
        I = I[(I.comparator == "QuantProv-q90") & I.ingredient.isin(["A+correlation", "A+scaling", "A+startup"])]
        for d in (14.5, 12.0):
            out += lohi(I[I.deadline_s == d].cost_pct.tolist())
        out += costlier_less_compliant(I)
    elif key == "R3-T13":
        for r in rd("R3-T13c_stage_memory_summary.csv").itertuples():
            out += [r.cost_pct, r.cost_lo, r.cost_hi, r.points]
    elif key == "R3-T09":
        K = rd("R3-T09b_concurrency_search_summary.csv")
        a, b = K[K.case == "as modelled"], K[K.case != "as modelled"]
        out += lohi(a.gap_median_pct.tolist()) + lohi(b.gap_median_pct.tolist()) + [b.gap_max_pct.max()]
    elif key == "R3-A_billing_sensitivity":
        L = rd("R3-A_billing_sensitivity.csv")
        for r in L[L.comparator == "QuantProv-q90"].itertuples():
            out += lohi([r.cost_pct_lower, r.cost_pct_central, r.cost_pct_upper, r.cost_pct_base])
    elif key == "R3-T17b":
        D = rd("R3-T17b_paired.csv")
        for r in D[D.comparator == "MemAdapt-q90"].itertuples():
            out += [r.cost_pct, r.viol_points]
    elif key == "R3-T19":
        U = rd("R3-T19b_bursts_paired.csv")
        q = U[(U.comparison == "PRISM vs QuantProv-q90") & (U.deadline_s == 14.5)]
        off = q[q.scenario.str.startswith("after_")]
        irr = one(q, scenario="irregular")
        rr = one(U[U.deadline_s == 14.5], comparison="PRISM vs Reactive", scenario="irregular")
        out += lohi(off.cost_pct.tolist()) + lohi(off.viol_points.tolist()) + [irr.cost_pct, irr.viol_points, rr.cost_pct, rr.viol_points]
    elif key == "R3-T21":
        W = rd("R3-T21_paired.csv")
        for r in W[W.comparator == "QuantProv-q90"].itertuples():
            out += [r.cost_pct, r.cost_lo, r.cost_hi, r.viol_points]
        for r in W[W.comparator == "Reactive"].itertuples():
            out += [r.cost_pct, r.cost_lo, r.cost_hi]
    elif key == "R3-T14":
        X = rd("R3-T14b_memory_switching_summary.csv")
        for r in X[(X.arm == "memory chosen hourly") & (X.t_sw_min == 0)].itertuples():
            out += [r.cost_vs_1024_pct, r.cost_lo, r.cost_hi, r.points_vs_1024]
    elif key == "R3-T18":
        Y = rd("R3-T18b_recalibration_matched.csv").dropna(subset=["recalibrated_minus_not_pct"])
        for d in (14.5, 12.0):
            out += lohi(Y[Y.deadline_s == d].recalibrated_minus_not_pct.tolist())
    elif key == "R3-T16A":                   # cycle 3, Configuration A at 14.5 s
        S, Mq, Pq = rd("R3-T16A_paired.csv"), rd("R3-T16Aq_means.csv"), rd("R3-T16Aq_paired.csv")
        out += lohi(S[(S.comparator == "QuantProv-q90") & (S.deadline_s == 14.5)].cost_pct.tolist())
        r8 = one(S, comparator="Reactive", deadline_s=14.5, startup_s=8.0)
        out += [one(S, comparator="Reactive", deadline_s=14.5, startup_s=0.5).cost_pct, r8.cost_pct, r8.viol_points]
        vals = []
        for s_ in sorted(Mq[Mq.deadline_s == 14.5].startup_s.unique()):
            if one(Mq, method="On demand, 1024 MB", deadline_s=14.5, startup_s=s_).violating_pct > 2.0:
                break
            if one(Mq, method="QuantProv-q90", deadline_s=14.5, startup_s=s_).violating_pct <= 2.0:
                vals.append(one(Pq, base="QuantProv-q90", comparator="On demand, 1024 MB", deadline_s=14.5, startup_s=s_).cost_pct)
        out += lohi(vals) if round(min(vals), 1) != round(max(vals), 1) else [min(vals)]    # one number shown when the ends agree to 1 decimal
    elif key == "R3-T19A":
        U = rd("R3-T19A_b_bursts_paired.csv")
        q = U[(U.comparison == "PRISM vs QuantProv-q90") & (U.deadline_s == 14.5)]
        off = q[q.scenario.str.startswith("after_")]
        irr = one(q, scenario="irregular")
        rr = one(U[U.deadline_s == 14.5], comparison="PRISM vs Reactive", scenario="irregular")
        out += lohi(off.cost_pct.tolist()) + lohi(off.viol_points.tolist()) + [irr.cost_pct, irr.viol_points, rr.cost_pct, rr.viol_points]
    elif key == "R3-T21A":
        W = rd("R3-T21A_paired.csv")
        for r in W[W.comparator == "QuantProv-q90"].itertuples():
            out += [r.cost_pct, r.cost_lo, r.cost_hi, r.viol_points]
        for r in W[W.comparator == "Reactive"].itertuples():
            out += [r.cost_pct, r.cost_lo, r.cost_hi]
    elif key == "R3-T18A":
        Y = rd("R3-T18A_b_recalibration_matched.csv").dropna(subset=["recalibrated_minus_not_pct"])
        out += lohi(Y[Y.deadline_s == 14.5].recalibrated_minus_not_pct.tolist())
    elif key == "R3-T12":
        Z = rd("R3-T12_tail_extrapolation_B.csv")
        for d in sorted(Z.deadline_s.unique()):
            for t in sorted(Z["tail"].unique()):
                g = Z[(Z.deadline_s == d) & (Z["tail"] == t)]
                out += [g.closed_loop_cost_change_pct.mean(), g.closed_loop_violating_change_points.mean()]
    elif key != "none":
        raise KeyError(key)
    return [float(x) for x in out]


def main(table, T):
    R = pd.read_csv(table).fillna("")
    bad, n, worst = [], 0, 0.0
    for r in R.itertuples():
        if r.evidence_class == "":
            bad.append(f"row {r.row}: no evidence class")
        if "pending" in (r.prism_vs_q09_rule, r.prism_vs_reactive, r.other, r.reading):
            bad.append(f"row {r.row}: pending")
        got = shown(" ; ".join(str(x) for x in (r.prism_vs_q09_rule, r.prism_vs_reactive, r.other)))
        key = re.match(r"(R3-[A-Za-z0-9_]+|none)", r.evidence).group(1)
        try:
            want = expected(key, T)
        except (KeyError, IndexError) as e:
            bad.append(f"row {r.row}: no derivation for '{r.evidence}' ({e})")
            continue
        if len(got) != len(want):
            bad.append(f"row {r.row}: {len(got)} result numbers shown, {len(want)} derived")
        for i, (g, w) in enumerate(zip(got, want)):
            n += 1
            dec = len(g.split(".")[1]) if "." in g else 0
            ulp = abs(w - float(g)) * 10 ** dec            # the difference in units of the last decimal shown
            worst = max(worst, ulp)
            if float(f"{w:.{dec}f}") != float(g):
                bad.append(f"row {r.row}, result {i + 1}: shown {g}, derived {w:.{dec + 2}f}")
    for c in NAMED:
        if not R.reviewer_condition.str.startswith(c).any():
            bad.append(f"named condition missing: {c}")
    for b in bad[:40]:
        print("DIFFERENCE", b)
    print(f"{n} numbers and settings compared with values derived again from the cited tables ({len(R)} rows; each must equal its derived value rounded to the "
          f"decimals shown); largest difference {worst:.3f} of the last decimal shown (rounding allows 0.500); {len(bad)} above tolerance or missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
