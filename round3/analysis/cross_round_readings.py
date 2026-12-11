#!/usr/bin/env python3
"""Applies the reading rules of round3/protocol/reading_rules_cross_round.md (committed d907af0, before any run) mechanically to the verified sweep
tables R3X-T01 (activation lag) and R3X-T02 (start-up truncation), and writes the regime-table rows of rule (L8). Committed before any of those tables
existed. Nothing is recomputed here: the tables are produced by summarise_sweep.py and cross_level_pairs.py and verified by verify_sweep.py and
verify_cross_level.py (with their self-test) before this script is run.

Rule (1) of the start-up reading (comparable compliance) is classify() of startup_reading.py, imported unchanged: PRISM minus family <= +0.5 points
of violating windows (mean over traces). For (T2) the compliance class has three values: 'PRISM more' if PRISM minus family > +0.5 points,
'PRISM fewer' if < -0.5 points, 'comparable' otherwise; the cost class is 'below 0' / 'above 0' / 'includes 0' by the 95% interval.
Addendum 1 (reading_rules_cross_round_addendum_1.md, committed with this change, before any table): (L6') the value region per deadline, as rule (3)
of the R3-T16 reading (the both-deadline region is printed as a description); (L9) the conformal offset by lag from R3X-T01o_offset_by_lag.csv;
(L10) memory by lag from the means table; (L11) no matched-compliance cost (no frontier in the development plans).
  python cross_round_readings.py <tables dir>      (reads R3X-T01_{means,paired,cross_level}.csv, R3X-T01o_offset_by_lag.csv and R3X-T02_{...}.csv;
                                                    writes R3X-T01r_regime_rows.csv and R3X-T01_T02_readings.md)"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regime_table import fmt, pts  # noqa: E402
from startup_reading import classify  # noqa: E402

MARGIN, TARGET = 0.5, 2.0
TUNED = ["QuantProv-q90", "MemAdapt-q90", "Reactive"]
D2 = (14.5, 12.0)


def rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def costclass(r):
    lo, hi = float(r["cost_lo"]), float(r["cost_hi"])
    return "below 0" if hi < 0 else "above 0" if lo > 0 else "includes 0"


def compclass(r):
    d = float(r["viol_points"])
    return "PRISM more" if d > MARGIN else "PRISM fewer" if d < -MARGIN else "comparable"


def pair(P, factor, lv, D, comp):
    m = [r for r in P if r[factor] == lv and float(r["deadline_s"]) == D and r["comparator"] == comp]
    return m[0] if m else None


def mean(M, factor, lv, D, method):
    m = [r for r in M if r[factor] == lv and float(r["deadline_s"]) == D and r["method"] == method and r["kind"] in ("selected", "reference")]
    return m[0] if m else None


def pfmt(r):
    return f"{fmt(float(r['cost_pct']), float(r['cost_lo']), float(r['cost_hi']))}, {pts(float(r['viol_points']))} [{float(r['viol_lo']):+.2f}, {float(r['viol_hi']):+.2f}]"


def lag(t, out):
    P, M, X = (rows(os.path.join(t, f"R3X-T01_{k}.csv")) for k in ("paired", "means", "cross_level"))
    f = "lag_min"
    levels = sorted({r[f] for r in P}, key=float)
    o = ["## R3X-T01: activation lag (development traces 101-105, Configuration B, closed loop)", ""]
    # (L2)
    long = [lv for lv in levels if float(lv) > 2]
    res = {(lv, D): pair(P, f, lv, D, "Reactive") for lv in long for D in D2}
    below = all(r is not None and float(r["cost_hi"]) < 0 for r in res.values())
    comp = all(r is not None and float(r["viol_points"]) <= MARGIN for r in res.values())
    o.append("(L2) PRISM against Reactive at 5 and 10 min: " + ("reproduced at comparable compliance" if below and comp else
             "reproduced under Configuration B (cost below 0), not at comparable compliance everywhere" if below else "not reproduced"))
    for (lv, D), r in res.items():
        o.append(f"   {lv} min, {D:g} s: {pfmt(r)} -> {classify(r, MARGIN)[1]}")
    # (L3)
    o.append("(L3) Reactive's weeks meeting the target (of 20) at 2 / 5 / 10 min:")
    for D in D2:
        wk = [mean(M, f, lv, D, "Reactive") for lv in levels]
        w = [int(float(x["weeks_met"])) if x else None for x in wk]
        same = w[0] is not None and w[-1] is not None and w[-1] >= w[0]
        o.append(f"   {D:g} s: {' / '.join(str(x) for x in w)} -> " + ("the same direction as Table S30 (9, 13, 16 of 20)" if same else "it differs from Table S30 (9, 13, 16 of 20)"))
    # (L4)
    ph = {(lv, D): pair(P, f, lv, D, "PredHead+S") for lv in levels for D in D2}
    if all(r is not None and float(r["viol_hi"]) < 0 for r in ph.values()):
        c4 = "reproduced (PRISM's violating-window interval against PredHead+S below 0 at every lag and deadline)"
    elif all(r is not None and float(r["viol_points"]) <= 0 for r in ph.values()):
        c4 = "same direction, not distinguishable (every mean at most 0, some interval includes 0)"
    else:
        c4 = "not reproduced (PRISM violates more windows than PredHead+S at some lag and deadline)"
    o.append("(L4) PRISM against PredHead+S: " + c4)
    for (lv, D), r in ph.items():
        o.append(f"   {lv} min, {D:g} s: {pfmt(r)}")
    # (L5)
    own = [r for r in X if r["family"] == "PRISM"]
    ok = all(abs(float(r["cost_change_pct"])) <= 2.8 for r in own)
    o.append("(L5) PRISM's own cost at 5 and 10 min against 2 min: " + ("consistent with Table S30 (within +-2.8%)" if ok else "larger change than Table S30's 2.8%"))
    for r in own:
        o.append(f"   {r[f]} min, {float(r['deadline_s']):g} s: {fmt(float(r['cost_change_pct']), float(r['cost_lo']), float(r['cost_hi']))}, "
                 f"{pts(float(r['viol_change_points']))} [{float(r['viol_lo']):+.2f}, {float(r['viol_hi']):+.2f}]; weeks meeting the target {r['weeks_met']} (2 min: {r['weeks_met_base']}) of {r['weeks']}")
    # (L6') per deadline, as rule (3) of the R3-T16 reading; the both-deadline region only as a description
    def adds(lv, D):
        return all((r := pair(P, f, lv, D, fam)) is not None and float(r["cost_hi"]) < 0 and float(r["viol_points"]) <= MARGIN for fam in TUNED)
    reg_d = {D: [lv for lv in levels if adds(lv, D)] for D in D2}
    for D in D2:
        o.append(f"(L6') value region at {D:g} s (cheaper than each tuned family at comparable compliance): "
                 + (", ".join(f"{x} min" for x in reg_d[D]) if reg_d[D] else "none"))
    both = [lv for lv in levels if all(adds(lv, D) for D in D2)]
    o.append("(L6') at both deadlines together (description only): " + (", ".join(f"{x} min" for x in both) if both else "none")
             + ("; ER-608's conclusion changes" if any(reg_d.values()) else "; ER-608's conclusion does not change"))
    for lv in levels:
        for D in D2:
            o.append(f"   {lv} min, {D:g} s: " + "; ".join(f"{fam}: {classify(pair(P, f, lv, D, fam), MARGIN)[1]}" for fam in TUNED if pair(P, f, lv, D, fam)))
    # (L9) conformal offset by lag (addendum 1)
    ofp = os.path.join(t, "R3X-T01o_offset_by_lag.csv")
    if os.path.exists(ofp):
        O = rows(ofp)
        last = [r for r in O if r.get("diff_from_base")]
        r10 = max(last, key=lambda r: float(r["level"])) if last else None
        cls = ("more conservative at longer lags" if r10 and float(r10["diff_lo"]) > 0 else "less conservative at longer lags" if r10 and float(r10["diff_hi"]) < 0
               else "no change shown")
        o.append(f"(L9) conformal offset of the test weeks by lag: {cls}")
        for r in O:
            o.append(f"   {r['level']} min: {float(r['offset_mean']):.3f} [{float(r['offset_lo']):.3f}, {float(r['offset_hi']):.3f}]"
                     + (f"; difference from 2 min {float(r['diff_from_base']):+.3f} [{float(r['diff_lo']):+.3f}, {float(r['diff_hi']):+.3f}]" if r.get("diff_from_base") else ""))
    else:
        o.append("(L9) R3X-T01o_offset_by_lag.csv missing")
    # (L10) memory by lag (addendum 1)
    for D in D2:
        p0 = mean(M, f, levels[0], D, "PRISM")
        for lv in levels:
            pr, ma, qp = mean(M, f, lv, D, "PRISM"), mean(M, f, lv, D, "MemAdapt-q90"), mean(M, f, lv, D, "QuantProv-q90")
            same = (pr and p0 and abs(float(pr["memory_2048_or_more_pct"]) - float(p0["memory_2048_or_more_pct"])) <= 1.0
                    and all(mean(M, f, lv, D, fam) and mean(M, f, levels[0], D, fam)
                            and [x.split("@")[-1] for x in mean(M, f, lv, D, fam)["selected"].split()] == [x.split("@")[-1] for x in mean(M, f, levels[0], D, fam)["selected"].split()]
                            for fam in ("MemAdapt-q90", "QuantProv-q90")))
            o.append(f"(L10) {D:g} s, {lv} min: PRISM at 2048 MB or more in {float(pr['memory_2048_or_more_pct']):.2f}% of epochs; MemAdapt-q90 selected "
                     f"{ma['selected'] if ma else '-'}; QuantProv-q90 selected {qp['selected'] if qp else '-'}" + ("" if lv == levels[0] else
                     ("  -> RQ4 unchanged" if same else "  -> changed")))
    o.append("(L11) cost at matched compliance by lag: not computable (the development plans run no frontier); the selected-setting comparisons above stand in")
    # (L8) regime rows, as the R3-T27b rows
    reg = []
    for lv in levels:
        q = {D: pair(P, f, lv, D, "QuantProv-q90") for D in D2}
        r = {D: pair(P, f, lv, D, "Reactive") for D in D2}
        h = {D: pair(P, f, lv, D, "PredHead+S") for D in D2}
        wk = {D: mean(M, f, lv, D, "Reactive") for D in D2}
        od = {(D, m): mean(M, f, lv, D, f"On demand, {m} MB") for D in D2 for m in (1024, 2048)}
        reg.append(dict(row=f"L{lv}", condition=f"Activation lag {lv} min, Configuration B (closed loop)",
                        reviewer_condition="activation lag (Round-1 R1.3, R4.3, R5.M2, R7.5; Table S30 under Configuration A)", evidence="R3X-T01",
                        evidence_class="development (cross-round phase)",
                        prism_vs_q09_rule="; ".join(f"{D:g} s: {pfmt(q[D])}" for D in D2 if q[D]),
                        prism_vs_reactive="; ".join(f"{D:g} s: {pfmt(r[D])}" for D in D2 if r[D]),
                        other="PredHead+S: " + "; ".join(f"{D:g} s: {pfmt(h[D])}" for D in D2 if h[D]) + "; Reactive meets the target in "
                              + ", ".join(f"{int(float(wk[D]['weeks_met']))} of {int(float(wk[D]['weeks']))} weeks at {D:g} s" for D in D2 if wk[D])
                              + "; on-demand violating windows " + ", ".join(f"{m} MB {float(od[(D, m)]['violating_pct']):.2f}% at {D:g} s" for D in D2 for m in (1024, 2048) if od[(D, m)]),
                        reading="; ".join(f"{D:g} s vs {fam}: {classify(pair(P, f, lv, D, fam), MARGIN)[1]}" for D in D2 for fam in TUNED if pair(P, f, lv, D, fam))))
    with open(os.path.join(t, "R3X-T01r_regime_rows.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(reg[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(reg)
    o.append(f"(L8) {len(reg)} regime rows written to R3X-T01r_regime_rows.csv")
    out.extend(o + [""])


def trunc(t, out):
    P, M, X = (rows(os.path.join(t, f"R3X-T02_{k}.csv")) for k in ("paired", "means", "cross_level"))
    f = "truncation"
    o = ["## R3X-T02: declared start-up truncated at 10 s or not (development traces 101-105, Configuration B, closed loop)", "",
         "(T0) prespecified: P(start-up > 10 s) about 3.2% untruncated; mean 6.0 s against about 5.8 s truncated", "(T1) each family, untruncated minus truncated:"]
    for r in X:
        o.append(f"   {r['family']}, {float(r['deadline_s']):g} s: {fmt(float(r['cost_change_pct']), float(r['cost_lo']), float(r['cost_hi']))}, "
                 f"{pts(float(r['viol_change_points']))} [{float(r['viol_lo']):+.2f}, {float(r['viol_hi']):+.2f}]; weeks meeting the target {r['weeks_met']} (truncated {r['weeks_met_base']}) of {r['weeks']}")
    changed = []
    o.append("(T2) PRISM against each family, classes under the truncated and the untruncated form:")
    for D in D2:
        for fam in TUNED + ["PredHead+S"]:
            a, b = pair(P, f, "truncated", D, fam), pair(P, f, "untruncated", D, fam)
            if a is None or b is None:
                o.append(f"   {D:g} s vs {fam}: missing")
                continue
            ca, cb = (costclass(a), compclass(a)), (costclass(b), compclass(b))
            if ca != cb:
                changed.append(f"{D:g} s vs {fam}")
            o.append(f"   {D:g} s vs {fam}: truncated {pfmt(a)} [{ca[0]}, {ca[1]}]; untruncated {pfmt(b)} [{cb[0]}, {cb[1]}]" + ("  <- changes" if ca != cb else ""))
    o.append("(T2) " + ("the truncation does not change the comparison" if not changed else "it changes the reading at: " + "; ".join(changed)))
    o.append("(T3) on-demand violating windows (target 2%):")
    for D in D2:
        for m in (1024, 2048):
            v = {lv: mean(M, f, lv, D, f"On demand, {m} MB") for lv in ("truncated", "untruncated")}
            o.append(f"   {m} MB at {D:g} s: " + ", ".join(f"{lv} {float(x['violating_pct']):.2f}% ({'feasible' if float(x['violating_pct']) <= TARGET else 'not feasible'})"
                                                         for lv, x in v.items() if x))
    out.extend(o + [""])


if __name__ == "__main__":
    t = sys.argv[1]
    out = ["# Readings of the cross-round sweeps (rules of reading_rules_cross_round.md, d907af0; applied by cross_round_readings.py)", ""]
    lag(t, out)
    trunc(t, out)
    open(os.path.join(t, "R3X-T01_T02_readings.md"), "w", encoding="utf-8", newline="\n").write("\n".join(out))
    print("\n".join(out))
