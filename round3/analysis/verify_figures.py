#!/usr/bin/env python3
"""Independent check of the figure data (task E1). Every number in each figure's CSV is compared with the verified table it is drawn from, and
every row of that table that the figure is meant to show must be in the CSV (no row dropped, none added). Written separately from figures.py and
sweep_figures.py; it reads only the tables and the figure CSVs.
  R3-F1  frontier points <- R3-A_test_frontier_means (all settings of the drawn families; the 'drawn' flag recomputed from the axis rule:
         a point is drawn when its violating windows are at most max(4, 1.25 x the largest upper interval bound of the selected settings));
         selected settings <- R3-A_family_means (kind 'selected')
  R3-F2  paired differences <- R3-A_paired_primary and R3-A_paired_secondary at the central cost level
  R3-F3  reliability bins <- R3-D_reliability (every bin except one spanning the whole range)
  R3-F4  stage-correlation sweep <- R3-T15_means (kind 'selected', the methods drawn)
  R3-F5  start-up sweep <- R3-T16_means (kind 'selected' and 'reference', the methods drawn)
Figure CSVs keep six significant digits, so numbers must agree within a relative 1e-5 of the value itself (floor 1e-6 for values near zero;
R3-F3 holds probabilities, for which a tolerance relative to max(1, |value|), used until the end of cycle 2, is an absolute one).
  python verify_figures.py <figures dir> <tables dir>"""
import os
import sys

import pandas as pd

TOL = 1e-5


def key6(*xs):
    return tuple(float(f"{x:.6g}") if isinstance(x, float) else x for x in xs)


def main(F, T):
    bad, stats = [], {"n": 0, "worst": 0.0}

    def cmp(where, got, want):
        stats["n"] += 1
        if pd.isna(got) and pd.isna(want):
            return
        if pd.isna(got) or pd.isna(want):
            bad.append(f"{where}: {got} against {want}")
            return
        if isinstance(want, str) or isinstance(got, str) or isinstance(want, bool):
            if str(got) != str(want):
                bad.append(f"{where}: {got!r} against {want!r}")
            return
        d = abs(float(got) - float(want)) / max(abs(float(want)), 1e-6)   # relative; the floor only for values near zero
        stats["worst"] = max(stats["worst"], d)
        if d > TOL:
            bad.append(f"{where}: relative difference {d:.2e}")

    def rows_match(name, fig, tab, keys, pairs):
        """fig and tab hold the same set of keys; every pair (figure column, table column) agrees."""
        fk = {key6(*(getattr(r, k) for k in keys)): r for r in fig.itertuples(index=False)}
        tk = {key6(*(getattr(r, k) for k in keys)): r for r in tab.itertuples(index=False)}
        for k in sorted(set(tk) - set(fk), key=str):
            bad.append(f"{name}: row {k} of the table missing from the figure")
        for k in sorted(set(fk) - set(tk), key=str):
            bad.append(f"{name}: row {k} of the figure not in the table")
        if len(fk) != len(fig):
            bad.append(f"{name}: repeated rows in the figure ({len(fig)} rows, {len(fk)} keys)")
        for k in sorted(set(fk) & set(tk), key=str):
            for fc, tc in pairs:
                cmp(f"{name} {k} {fc}", getattr(fk[k], fc), getattr(tk[k], tc))

    rd = lambda d, n: pd.read_csv(os.path.join(d, n))  # noqa: E731
    # R3-F1
    f1, M, Q = rd(F, "R3-F1_cost_compliance_frontiers.csv"), rd(T, "R3-A_test_frontier_means.csv"), rd(T, "R3-A_family_means.csv")
    fams = sorted(f1.family.unique())
    sel = Q[(Q.kind == "selected") & Q.name.isin(fams)]
    xmax = {d: max(4.0, 1.25 * float(g.viol_hi.max())) for d, g in sel.groupby("deadline")}
    m = M[M.family.isin(fams)].rename(columns={"deadline": "deadline_s"}).copy()
    m["drawn"] = [bool(v <= xmax[d]) for v, d in zip(m.viol, m.deadline_s)]
    rows_match("R3-F1 frontier", f1[f1.kind == "frontier"], m, ["deadline_s", "family", "param"], [("cost", "cost"), ("viol", "viol"), ("drawn", "drawn")])
    s = sel.rename(columns={"deadline": "deadline_s", "name": "family"})
    rows_match("R3-F1 selected", f1[f1.kind == "selected"], s, ["deadline_s", "family"],
               [("cost", "central"), ("cost_lo", "central_lo"), ("cost_hi", "central_hi"), ("viol", "viol"), ("viol_lo", "viol_lo"), ("viol_hi", "viol_hi")])
    # R3-F2
    P = pd.concat([rd(T, "R3-A_paired_primary.csv"), rd(T, "R3-A_paired_secondary.csv")])
    P = P[P.cost_level == "central"]
    cols = ["cost_pct", "cost_lo", "cost_hi", "viol_points", "viol_lo", "viol_hi"]
    rows_match("R3-F2", rd(F, "R3-F2_paired_differences.csv"), P, ["comparison", "comparator", "deadline_s"], [(c, c) for c in cols])
    # R3-F3
    f3, R = rd(F, "R3-F3_risk_reliability.csv"), rd(T, "R3-D_reliability.csv")
    R = R[~((R.bin_lo <= 0) & (R.bin_hi >= 1))]
    num = [c for c in f3.columns if c not in ("deadline_s", "prediction", "bin_lo", "bin_hi")]
    rows_match("R3-F3", f3, R, ["deadline_s", "prediction", "bin_lo", "bin_hi"], [(c, c) for c in num])
    # R3-F4 and R3-F5
    cols = ["cost", "cost_lo", "cost_hi", "violating_pct", "viol_lo", "viol_hi", "memory_2048_or_more_pct", "selected"]
    f4, S15 = rd(F, "R3-F4_stage_correlation_sweep.csv"), rd(T, "R3-T15_means.csv")
    rows_match("R3-F4", f4, S15[(S15.kind == "selected") & S15.method.isin(f4.method.unique())], ["rho", "deadline_s", "method"], [(c, c) for c in cols])
    f5, S16 = rd(F, "R3-F5_startup_sweep.csv"), rd(T, "R3-T16_means.csv")
    want = pd.concat([S16[(S16.kind == k) & S16.method.isin(f5[f5.kind == k].method.unique())] for k in sorted(f5.kind.unique())])
    rows_match("R3-F5", f5, want, ["startup_s", "deadline_s", "method", "kind"], [(c, c) for c in cols])
    for b in bad[:40]:
        print("DIFFERENCE", b)
    print(f"{stats['n']} numbers and settings compared with the tables (R3-F1 to R3-F5); largest relative difference {stats['worst']:.2e}; "
          f"{len(bad)} above tolerance or missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
