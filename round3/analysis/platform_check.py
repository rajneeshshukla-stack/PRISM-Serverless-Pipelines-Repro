#!/usr/bin/env python3
"""Two runs of one plan, on two platforms or with two versions of the forecasts, compared output by output (R2-Maj-22).

  python platform_check.py <run 1> <run 2> <out dir> --label=<file label>
Writes
  R3-T26a_<label>_outputs.csv    per stage and kind of output: how many values were compared, how many differ, the largest relative difference
  R3-T26b_<label>_outcomes.csv   per trace, deadline and family: selected setting, test cost and violating windows in both runs
  R3-T26c_<label>_paired.csv     every paired comparison with PRISM in both runs, and how far it moved
  R3-T26d_<label>_per_trace.csv  the same per trace: the protocol's tolerance (1 point of cost, 0.5 points of violating windows) applies to every
                                 primary comparison of every trace, and the check prints PASS or FAIL
Only traces present in both runs are compared."""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import confirmatory as C  # noqa: E402

SKIP = {"stamp", "seconds", "roles"}
ABSENT = object()


def flat(x, pre=""):
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in SKIP:
                yield from flat(v, f"{pre}.{k}" if pre else str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from flat(v, f"{pre}[{i}]")
    else:
        yield pre, x


class Tally(dict):
    def add(self, stage, kind, a, b):
        r = self.setdefault((stage, kind), dict(stage=stage, output=kind, values=0, differ=0, largest_relative_difference=0.0, missing=0))
        if a is ABSENT or b is ABSENT:
            r["missing"] += 1
            return
        if a is None or b is None:                           # a field that does not apply, e.g. the deadline of a rule that ignores it
            r["values"] += 1
            r["differ"] += int((a is None) != (b is None))
            return
        x, y = np.asarray(a), np.asarray(b)
        if x.shape != y.shape:
            r["missing"] += 1
            return
        r["values"] += x.size
        if x.dtype.kind in "fiub" and y.dtype.kind in "fiub":
            x, y = x.astype(float), y.astype(float)
            bad = ~((x == y) | (np.isnan(x) & np.isnan(y)))
            if bad.any():
                r["differ"] += int(bad.sum())
                r["largest_relative_difference"] = max(r["largest_relative_difference"], float(np.max(np.abs(x - y)[bad] / np.maximum(np.maximum(np.abs(x), np.abs(y))[bad], 1e-300))))
        else:
            r["differ"] += int(np.sum(x != y))


def by_run(path):
    return {r["run"]: r for r in json.load(open(path, encoding="utf-8"))["runs"]} if os.path.exists(path) else {}


def outputs(a, b, seeds, scenarios):
    T = Tally()
    for s in seeds:
        fa, fb = (os.path.join(d, "forecasts", f"trace_{s}.npz") for d in (a, b))
        if os.path.exists(fa) and os.path.exists(fb):
            x, y = np.load(fa), np.load(fb)
            for k in sorted((set(x.files) | set(y.files)) - {"meta"}):
                T.add("forecast", k.split("|")[-1] if k.startswith("fc|") else k.split("|")[0], x[k] if k in x.files else ABSENT, y[k] if k in y.files else ABSENT)
        for st, f in [("validation", "val")] + [("test", f"test_{sc}") for sc in scenarios]:
            A, B = (by_run(os.path.join(d, str(s), f + ".json")) for d in (a, b))
            T.add(st, "set of runs", sorted(A) == sorted(B), True)
            for r in sorted(set(A) & set(B)):
                u, v = dict(flat(A[r])), dict(flat(B[r]))
                for k in sorted(set(u) | set(v)):
                    T.add(st, k.split(".")[0].split("[")[0], u.get(k, ABSENT), v.get(k, ABSENT))
            za, zb = (os.path.join(d, str(s), f + ".npz") for d in (a, b))
            if os.path.exists(za) and os.path.exists(zb):
                x, y = np.load(za), np.load(zb)
                for k in sorted(set(x.files) & set(y.files)):
                    T.add(st, "per epoch or minute: " + k.split("|")[-1], x[k], y[k])
    return pd.DataFrame(T.values())


if __name__ == "__main__":
    a, b, out = sys.argv[1:4]
    label = dict(x[2:].split("=", 1) for x in sys.argv[4:]).get("label", "check")
    (plan, Sa, Ta), (_, Sb, Tb) = C.load(a), C.load(b)
    seeds = sorted(set(Sa) & set(Sb))
    scs = plan["scenarios"]
    O = outputs(a, b, seeds, scs)
    O.to_csv(os.path.join(out, f"R3-T26a_{label}_outputs.csv"), index=False, lineterminator="\n")
    P = [C.per_trace(C.long_table(plan, {s: S[s] for s in seeds}, {k: v for k, v in T.items() if k[0] in seeds})) for S, T in ((Sa, Ta), (Sb, Tb))]
    m = [p[p.kind == "selected"].set_index(["name", "deadline", "seed"])[["mem", "param", "central", "viol", "weeks_met"]] for p in P]
    J = m[0].join(m[1], lsuffix="_1", rsuffix="_2").reset_index()
    J["cost_change_pct"], J["viol_change_points"] = 100 * (J.central_2 / J.central_1 - 1), J.viol_2 - J.viol_1
    J.to_csv(os.path.join(out, f"R3-T26b_{label}_outcomes.csv"), index=False, lineterminator="\n", float_format="%.6g")
    ds = [float(d) for d in plan["deadlines"]]
    Q = [C.paired(p, ds, C.PRIMARY + C.SECONDARY, "central")[0] for p in P]
    k = ["comparison", "comparator", "deadline_s"]
    q = Q[0][k + ["traces", "cost_pct", "cost_lo", "cost_hi", "viol_points", "viol_lo", "viol_hi"]].merge(Q[1][k + ["cost_pct", "cost_lo", "cost_hi", "viol_points", "viol_lo", "viol_hi"]], on=k, suffixes=("_1", "_2"))
    q["cost_moved_points"], q["viol_moved_points"] = q.cost_pct_2 - q.cost_pct_1, q.viol_points_2 - q.viol_points_1
    q.to_csv(os.path.join(out, f"R3-T26c_{label}_paired.csv"), index=False, lineterminator="\n", float_format="%.6g")
    D = []
    for (cid, comp) in C.PRIMARY:
        for d in ds:
            got = []
            for p in P:
                s = p[(p.kind == "selected") & (p.deadline == d)]
                x, y = (s[s.name == n].set_index("seed").sort_index() for n in ("PRISM", comp))
                got.append((100 * (x.central / y.central - 1), x.viol - y.viol))
            for sd in seeds:
                D.append(dict(comparison=cid, comparator=comp, deadline_s=d, trace=sd, cost_pct_1=got[0][0].get(sd), cost_pct_2=got[1][0].get(sd),
                              viol_points_1=got[0][1].get(sd), viol_points_2=got[1][1].get(sd)))
    D = pd.DataFrame(D)
    D["cost_moved_points"], D["viol_moved_points"] = D.cost_pct_2 - D.cost_pct_1, D.viol_points_2 - D.viol_points_1
    D["within_tolerance"] = (D.cost_moved_points.abs() <= 1.0) & (D.viol_moved_points.abs() <= 0.5)
    D.to_csv(os.path.join(out, f"R3-T26d_{label}_per_trace.csv"), index=False, lineterminator="\n", float_format="%.6g")
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)
    print(f"{len(seeds)} traces, {len(O)} kinds of output, {int((O.differ > 0).sum())} with differences, {int(O.missing.sum())} missing")
    print(O[(O.differ > 0) | (O.missing > 0)].to_string(index=False))
    print(q.round(3).to_string(index=False))
    print(f"largest move of a primary or secondary comparison: {q.cost_moved_points.abs().max():.3f} points of cost, {q.viol_moved_points.abs().max():.3f} points of violating windows")
    identical = int((O.differ > 0).sum()) == 0 and int(O.missing.sum()) == 0
    print("Linux check:", "PASS (every output identical)" if identical else "PASS (within the tolerance on every trace)" if D.within_tolerance.all() else
          f"FAIL ({int((~D.within_tolerance).sum())} trace-comparisons outside the tolerance)")
