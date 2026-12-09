#!/usr/bin/env python3
"""Independent recomputation of the configuration contrast (PROTOCOL_v3, section 9) from the raw test files.

Written after configuration_contrast.py had produced its tables, to check them; it imports nothing from confirmatory.py or configuration_contrast.py.
Per-trace means come from verify_primary.per_trace (raw selection and test files, each family's selected run found by its role). For every
comparison and deadline it recomputes PRISM's paired difference under A and under B on the traces both runs hold, the per-trace change B minus A,
95% t intervals and the difference and equivalence labels (2% of cost, 0.5 points of violating windows, decided by the 95% interval), and each
selected family's mean cost, violating windows and weeks meeting the target. Compares every number and label with <prefix>_paired_A_and_B.csv and
<prefix>_family_means_A_and_B.csv (six significant digits: agreement means a relative difference below 1e-5).
  python verify_contrast.py <run dir B> <run dir A> <tables dir> [--prefix=R3-A0]"""
import csv
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_primary import COMPS, per_trace, tci  # noqa: E402  (independent of confirmatory.py)

COST_M, VIOL_M = 2.0, 0.5


def label(lo, hi, m, more, fewer, same, not_same):
    d = more if lo > 0 else fewer if hi < 0 else "no difference shown"
    return d + (f"; {same}" if lo > -m and hi < m else f"; {not_same}")


def weeks_met(run, seeds):
    out = {}
    for s in seeds:
        for w in sorted(glob.glob(os.path.join(run, str(s), "test_*.json"))):
            for r in json.load(open(w, encoding="utf-8"))["runs"]:
                for role in r["roles"]:
                    if role.startswith("selected|"):
                        _, fam, D = role.split("|")
                        out[(fam, float(D))] = out.get((fam, float(D)), 0) + bool(r["outcome"][D]["slo_met"])
    return out


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    b, a, tables = sys.argv[1:4]
    pre = dict(x[2:].split("=", 1) for x in sys.argv[4:]).get("prefix", "R3-A0")
    (pb, XB), (pa, XA) = per_trace(b), per_trace(a)
    seeds = sorted({k[0] for k in XA} & {k[0] for k in XB})
    mine = {}
    for D in [float(d) for d in pb["deadlines"]]:
        for cid, comp in COMPS:
            got = {}
            for cfg, X in (("A", XA), ("B", XB)):
                if all((s, "PRISM", D) in X and (s, comp, D) in X for s in seeds):
                    got[cfg] = ([100 * (X[(s, "PRISM", D)][0]["central"] / X[(s, comp, D)][0]["central"] - 1) for s in seeds],
                                [X[(s, "PRISM", D)][1] - X[(s, comp, D)][1] for s in seeds])
            if len(got) < 2:
                continue
            r = {}
            for cfg in "AB":
                (m, lo, hi, _), (v, vl, vh, _) = tci(got[cfg][0]), tci(got[cfg][1])
                r.update({f"cost_pct_{cfg}": m, f"cost_lo_{cfg}": lo, f"cost_hi_{cfg}": hi, f"viol_points_{cfg}": v, f"viol_lo_{cfg}": vl, f"viol_hi_{cfg}": vh,
                          f"cost_call_{cfg}": label(lo, hi, COST_M, "PRISM costlier", "PRISM cheaper", "equivalent within 2%", "equivalence not shown"),
                          f"viol_call_{cfg}": label(vl, vh, VIOL_M, "PRISM violates more", "PRISM violates fewer", "similar compliance", "similar compliance not shown")})
            dc = [y - x for x, y in zip(got["A"][0], got["B"][0])]
            dv = [y - x for x, y in zip(got["A"][1], got["B"][1])]
            (m, lo, hi, _), (v, vl, vh, _) = tci(dc), tci(dv)
            r.update(cost_change_B_minus_A=m, cost_change_lo=lo, cost_change_hi=hi, viol_change_B_minus_A=v, viol_change_lo=vl, viol_change_hi=vh)
            r["calls_differ"] = str((r["cost_call_A"] != r["cost_call_B"]) or (r["viol_call_A"] != r["viol_call_B"]))
            mine[(cid, D)] = r
    worst, n, labels, bad = 0.0, 0, 0, 0
    rows = read(os.path.join(tables, f"{pre}_paired_A_and_B.csv"))
    assert len(rows) == len(mine), (len(rows), len(mine))
    for row in rows:
        k = (row["comparison"], float(row["deadline_s"]))
        assert int(row["traces"]) == len(seeds), (k, row["traces"])
        for f, v in mine[k].items():
            if isinstance(v, str):
                labels += 1
                if row[f] != v:
                    bad += 1
                    print("LABEL DIFFERENCE", k, f, row[f], "|", v)
                continue
            d = abs(float(row[f]) - v) / max(1.0, abs(v))
            worst, n = max(worst, d), n + 1
            if d > 1e-5:
                print("DIFFERENCE", k, f, row[f], v)
    WA, WB = weeks_met(a, seeds), weeks_met(b, seeds)
    fam = 0
    for row in read(os.path.join(tables, f"{pre}_family_means_A_and_B.csv")):
        if row["kind"] != "selected":
            continue
        X, W = (XA, WA) if row["configuration"] == "A" else (XB, WB)
        D, nm = float(row["deadline"]), row["name"]
        cost = sum(X[(s, nm, D)][0]["central"] for s in seeds) / len(seeds)
        viol = sum(X[(s, nm, D)][1] for s in seeds) / len(seeds)
        for f, v in (("cost", cost), ("viol", viol), ("weeks_met", W[(nm, D)]), ("traces", len(seeds))):
            d = abs(float(row[f]) - v) / max(1.0, abs(v))
            worst, n = max(worst, d), n + 1
            if d > 1e-5:
                print("FAMILY DIFFERENCE", row["configuration"], nm, D, f, row[f], v)
        fam += 1
    print(f"{len(seeds)} traces in both runs; {n} numbers ({len(mine)} comparison rows, {fam} family rows) compared with {pre}_*.csv; "
          f"largest relative difference {worst:.2e}; {labels} labels compared, {bad} differ")
    sys.exit(0 if worst <= 1e-5 and bad == 0 else 1)
