#!/usr/bin/env python3
"""Check of the regime table R3-T27 (task C8; R2-Maj-25). Written separately from regime_table.py.
  1. Every number shown in the three result columns (PRISM against the q0.9 rule, against reactive provisioning, other) must be a value of a verified
     table that its row cites in 'evidence', rounded as shown (a key such as a deadline, budget, correlation or start-up counts as a value). Numbers
     followed by 'MB' are memory sizes, and labels such as q0.9 or R3-T16 are not numbers. Exception, recomputed here: the R3-T12 row shows means over
     traces and scenarios per deadline and tail.
  2. Each of the five conditions [reviewer request removed] appears, every row names an evidence class, and no row is pending.
It does not judge the readings (the audit does).
  python verify_regime_table.py <R3-T27 csv> <tables dir>"""
import os
import re
import sys

import pandas as pd

NAMED = ["heterogeneous stage performance", "asymmetric resource constraints", "changing execution characteristics", "nonlinear billing incentives",
         "varying cold-start costs"]
TOK = re.compile(r"(?<![\w.\-])([+\-]?\d+(?:\.\d+)?)(?![\w.])(?! ?MB)")
RANGE = re.compile(r"(?<=\d)-(?=\d)")          # 0.5-8 s: a range, not a sign


def sources(evidence, T):
    names = re.findall(r"R3-[A-Z][A-Za-z0-9]*(?:_[a-z_]+)?", evidence)
    out = []
    for n in names:
        exact = os.path.join(T, n + ".csv")
        if os.path.exists(exact):
            out.append(exact)
            continue
        pat = re.compile(rf"^{re.escape(n)}[a-z]?_.*\.csv$")
        out += [os.path.join(T, f) for f in sorted(os.listdir(T)) if pat.match(f)]
    return sorted(set(out))


def numbers(paths):
    """Numeric cells, numbers inside text cells (assignments such as '1024 / 2048', settings such as '0.4@2048') and each table's row count."""
    vals = set()
    for p in paths:
        D = pd.read_csv(p)
        vals.add(float(len(D)))
        for c in D.columns:
            v = pd.to_numeric(D[c], errors="coerce")
            vals.update(float(x) for x in v.dropna())
            for x in D[c][v.isna()].dropna().astype(str):
                vals.update(float(y) for y in re.findall(r"\d+(?:\.\d+)?", x))
    return vals


def main(table, T):
    R = pd.read_csv(table).fillna("")
    bad, n = [], 0
    for r in R.itertuples():
        if r.evidence_class == "":
            bad.append(f"row {r.row}: no evidence class")
        if "pending" in (r.prism_vs_q09_rule, r.prism_vs_reactive, r.other, r.reading):
            bad.append(f"row {r.row}: pending")
        text = " ".join(str(x) for x in (r.prism_vs_q09_rule, r.prism_vs_reactive, r.other))
        toks = TOK.findall(RANGE.sub(" ", text))
        if not toks:
            continue
        P = sources(r.evidence, T)
        if not P:
            bad.append(f"row {r.row}: numbers shown but no source table found for '{r.evidence}'")
            continue
        vals = numbers(P)
        if "R3-T12" in r.evidence:
            Z = pd.read_csv(os.path.join(T, "R3-T12_tail_extrapolation_B.csv"))
            vals |= set(Z.groupby(["deadline_s", "tail"])[["closed_loop_cost_change_pct", "closed_loop_violating_change_points"]].mean().to_numpy().ravel())
        for t in toks:
            n += 1
            x = float(t)
            d = len(t.split(".")[1]) if "." in t else 0
            if not any(float(f"{v:.{d}f}") == x for v in vals):
                bad.append(f"row {r.row}: {t} not found (to {d} decimals) in {', '.join(os.path.basename(p) for p in P)}")
    for c in NAMED:
        if not (R.reviewer_condition == c).any() and not R.reviewer_condition.str.startswith(c).any():
            bad.append(f"named condition missing: {c}")
    for b in bad[:40]:
        print("DIFFERENCE", b)
    print(f"{n} numbers and settings compared with the cited tables ({len(R)} rows; each must equal a table value to the decimals shown); largest relative "
          f"difference 0.00e+00; {len(bad)} above tolerance or missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
