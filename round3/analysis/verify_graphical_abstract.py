#!/usr/bin/env python3
"""Independent check of the proposed graphical abstract (R3-F6; edit register ER-002) and of its caption (ER-003).

Every drawn value is re-derived from per-trace tables, the Round-2 table or the raw test outputs, never from the summary tables that
graphical_abstract.py read:
  paired differences  R3-A1_per_trace.csv, selected rows: per-trace cost (%) and violating-window (points) differences of PRISM against
                      QuantProv-q90 and Reactive, means and 95% t intervals over the 40 traces
  frontiers (14.5 s)  R3-A1_test_frontier_per_trace.csv: mean cost and violating windows per family and setting over the 40 traces
  selected settings   R3-A1_per_trace.csv: means and 95% t intervals of PRISM's, QuantProv-q90's and Reactive's selections at 14.5 s
  C1 (Round 2)        prism-repro/docs/reproducibility/tables/TR1_confirmatory_C1_C3.md, the Round-2 table (not R3-T10a)
  1024 MB comparator  R3-A1_per_trace.csv, reference rows "QuantProv-q90, 1024 MB, a = 1": every window violated, every trace, both deadlines
  memory              the test outputs of the held-out run (read only): the memory of every PRISM epoch; R3-A1_selections.csv for MemAdapt-q90
The texts drawn (<name>_texts.txt) must contain each value as formatted from the re-derived numbers; the image must meet the specification
(660 x 295 px, tagged >= 299.5 dpi, PNG; over 45 KB is reported as a warning). Each number of the caption is checked against these values,
the start-up sweep (R3-T16_paired.csv), the matched-rate table (R3-A1_matched_at_prism_rate.csv) and the run's environment record.
--selftest plants six errors (a small relative change, a small change of a small value, swapped labels, a missing frontier setting, a wrong
caption number, a wrong caption build) and requires each to be caught.
  python verify_graphical_abstract.py <tables dir> <figures dir> <held-out run dir> <TR1.md> <caption.txt> [--label=R3-F6] [--selftest]"""
import copy
import glob
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats

T, FIG, RUN, TR1, CAP = sys.argv[1:6]
opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[6:] if a.startswith("--"))
NAME = opt.get("label", "R3-F6") + "_graphical_abstract_proposed"
REL = 1e-5        # relative, floor 1e-5 absolute: the per-trace tables re-derived from and the drawn CSV carry 6 significant digits (as verify_primary.py)
WORST = [0.0]


def tint(x):
    x = np.asarray(x, float)
    n = len(x)
    m, h = x.mean(), stats.t.ppf(0.975, n - 1) * x.std(ddof=1) / np.sqrt(n)
    return m, m - h, m + h


def close(a, b):
    d = abs(float(a) - float(b)) / max(abs(float(b)), 1.0)
    WORST[0] = max(WORST[0], d)
    return d <= REL


def sg(x, nd):
    return f"{x:+.{nd}f}".replace("-", "−")


# ------------------------------------------------------------------ independent values
PT = pd.read_csv(os.path.join(T, "R3-A1_per_trace.csv"))
S = PT[PT.kind == "selected"]
want = {}                                                    # (element, series, deadline, quantity) -> (value, lo, hi)
for comp in ("QuantProv-q90", "Reactive"):
    for d in (14.5, 12.0):
        p = S[(S.name == "PRISM") & (S.deadline == d)].set_index("seed")
        c = S[(S.name == comp) & (S.deadline == d)].set_index("seed")
        assert len(p) == 40 and set(p.index) == set(c.index), (comp, d)
        c = c.loc[p.index]
        want[("paired", comp, d, "cost_pct")] = tint(100 * (p.central - c.central) / c.central)
        want[("paired", comp, d, "viol_points")] = tint(p.viol - c.viol)
FT = pd.read_csv(os.path.join(T, "R3-A1_test_frontier_per_trace.csv"))
FT = FT[FT.deadline == 14.5]
frontier = {}
for (f, prm), g in FT.groupby(["family", "param"]):
    if f in ("PRISM", "QuantProv-q90", "Reactive"):
        assert len(g) == 40, (f, prm)
        frontier[(f, float(prm))] = (g.cost.mean(), g.viol.mean())
for f in ("PRISM", "QuantProv-q90", "Reactive"):
    g = S[(S.name == f) & (S.deadline == 14.5)]
    assert len(g) == 40, f
    want[("selected", f, 14.5, "cost_usd")] = tint(g.central)
    want[("selected", f, 14.5, "viol_pct")] = tint(g.viol)
tr1 = open(TR1, encoding="utf-8").read()
m = re.search(r"\| C1 \| PRISM vs QuantProv_q90 \| 25 \| ([+-][\d.]+) \| \[([+-]?[\d.]+), ([+-][\d.]+)\] \| [^|]+\| ([+-][\d.]+) \| "
              r"\[([+-][\d.]+), ([+-][\d.]+)\] \|", tr1)
assert m, "C1 row of TR1 not found"
C1 = dict(cost=tuple(float(x) for x in m.group(1, 2, 3)), viol=tuple(float(x) for x in m.group(4, 5, 6)))
ref = PT[(PT.kind == "reference") & (PT.name == "QuantProv-q90, 1024 MB, a = 1")]
mem_prism = {}
for f in sorted(glob.glob(os.path.join(RUN, "*", "test_*.npz"))):
    z = np.load(f, allow_pickle=False)
    for k in z.keys():
        if k.startswith("PRISM|") and k.endswith("|mem"):
            for v, n in zip(*np.unique(z[k], return_counts=True)):
                mem_prism[float(v)] = mem_prism.get(float(v), 0) + int(n)
SEL = pd.read_csv(os.path.join(T, "R3-A1_selections.csv"))
ma = SEL[SEL.family == "MemAdapt-q90"].set_index(["seed", "deadline_s"]).sort_index()
qp = SEL[SEL.family == "QuantProv-q90"].set_index(["seed", "deadline_s"]).sort_index()
T16 = pd.read_csv(os.path.join(T, "R3-T16_paired.csv"))
MR = pd.read_csv(os.path.join(T, "R3-A1_matched_at_prism_rate.csv"))
env = [json.load(open(e, encoding="utf-8")) for e in sorted(glob.glob(os.path.join(RUN, "environment_*.json")))]


def check(drawn, texts, caption, png):
    bad = []
    # 1. completeness and values of the drawn CSV
    got = {}
    for r in drawn:
        got.setdefault((r["element"], r["series"], r["deadline_s"]), []).append(r)
    for (el, s, d, q), (v, lo, hi) in want.items():
        rows = [r for r in got.get((el, s, f"{d:g}"), []) if r["quantity"] == q]
        if len(rows) != 1:
            bad.append(f"{el} {s} {d:g} {q}: {len(rows)} drawn rows")
            continue
        r = rows[0]
        if not (close(r["value"], v) and close(r["lo"], lo) and close(r["hi"], hi)):
            bad.append(f"{el} {s} {d:g} {q}: drawn {r['value']} [{r['lo']}, {r['hi']}], re-derived {v:.6g} [{lo:.6g}, {hi:.6g}]")
    fr = [r for r in drawn if r["element"] == "frontier"]
    if len(fr) != len(frontier):
        bad.append(f"frontier: {len(fr)} drawn settings, {len(frontier)} in the per-trace table")
    for r in fr:
        prm = float(re.match(r"setting ([\d.e-]+):", r["quantity"]).group(1))
        key = (r["series"], prm)
        if key not in frontier:
            bad.append(f"frontier setting {key} not in the per-trace table")
            continue
        c, v = frontier[key]
        if not (close(r["value"], c) and close(r["lo"], v)):
            bad.append(f"frontier {key}: drawn {r['value']}, {r['lo']}; re-derived {c:.6g}, {v:.6g}")
        if ("not drawn" in r["quantity"]) != (v > 4.0):
            bad.append(f"frontier {key}: drawn flag disagrees with the 4% axis limit")
    c1 = [r for r in drawn if r["element"] == "C1 strip" and r["series"] == "QuantProv-q90"]
    cc = [r for r in c1 if r["quantity"].startswith("cost_pct")]
    cv = [r for r in c1 if r["quantity"].startswith("viol_points")]
    if len(cc) != 1 or len(cv) != 1:
        bad.append("C1 strip rows missing")
    else:
        if tuple(round(float(cc[0][k]), 2) for k in ("value", "lo", "hi")) != C1["cost"]:
            bad.append(f"C1 cost {cc[0]['value']} [{cc[0]['lo']}, {cc[0]['hi']}] against Round 2 {C1['cost']}")
        if tuple(round(float(cv[0][k]), 3) for k in ("value", "lo", "hi")) != C1["viol"]:
            bad.append(f"C1 violating windows {cv[0]['value']} against Round 2 {C1['viol']}")
    if not (len(ref) == 80 and (ref.viol == 100).all()):
        bad.append("the 1024 MB comparator does not violate every window on every trace")
    # 2. texts drawn
    T_ = set(texts)
    alltext = " ".join(texts)                                    # wrapped lines joined: phrases may span a line break
    for comp in ("QuantProv-q90", "Reactive"):
        for d in (14.5, 12.0):
            for q, fmt in (("cost_pct", lambda x: sg(x, 1) + "%"), ("viol_points", lambda x: sg(x, 2))):
                if fmt(want[("paired", comp, d, q)][0]) not in T_:
                    bad.append(f"text for {comp} {d:g} {q} ({fmt(want[('paired', comp, d, q)][0])}) not drawn")
    for s in (f"{sg(C1['cost'][0], 2)}% [{sg(C1['cost'][1], 2)}, {sg(C1['cost'][2], 2)}]",
              f"{sg(C1['viol'][0], 2)} points [{sg(C1['viol'][1], 2)}, {sg(C1['viol'][2], 2)}]",
              "Configuration A", "25 traces", "1024 MB comparator violates every window under Configuration B"):
        if s not in alltext:
            bad.append(f"drawn texts lack '{s}'")
    for s in ("Configuration B", "40 new traces", "Prespecified held-out evaluation", "PRISM", "QuantProv-q90", "Reactive", "2% target"):
        if s not in alltext:
            bad.append(f"no drawn text contains '{s}'")
    # 3. image specification
    im = Image.open(png)
    dpi = im.info.get("dpi", (0, 0))
    if im.size != (660, 295) or min(dpi) < 299.5 or im.format != "PNG":
        bad.append(f"image {im.size}, dpi {dpi}, format {im.format}")
    # 4. caption numbers
    cap = caption
    P = {k: v[0] for k, v in want.items()}
    for s in (f"{P[('paired', 'QuantProv-q90', 14.5, 'cost_pct')]:.1f}% more than", f"({P[('paired', 'QuantProv-q90', 12.0, 'cost_pct')]:.1f}% at 12 s)",
              f"{-P[('paired', 'QuantProv-q90', 14.5, 'viol_points')]:.2f} ({-P[('paired', 'QuantProv-q90', 12.0, 'viol_points')]:.2f}) points fewer",
              f"{-P[('paired', 'Reactive', 14.5, 'cost_pct')]:.1f}% ({-P[('paired', 'Reactive', 12.0, 'cost_pct')]:.1f}%) less than reactive",
              f"{-P[('paired', 'Reactive', 14.5, 'viol_points')]:.2f} points fewer violating windows",
              f"{sg(C1['cost'][0], 2)}%, {sg(C1['cost'][1], 2)}% to {sg(C1['cost'][2], 2)}%".replace("−", "−"),
              f"{sg(C1['viol'][0], 2)} points, {sg(C1['viol'][1], 2)} to {sg(C1['viol'][2], 2)}",
              "40 new synthetic traces", "25 traces", "commit 460e662", "commit fd8b01a"):
        if s not in cap:
            bad.append(f"caption lacks '{s}'")
    # similar compliance at 12 s against reactive provisioning: the interval lies within the +/-0.5-point margin
    v, lo, hi = want[("paired", "Reactive", 12.0, "viol_points")]
    if "similar compliance at 12 s" in cap and not (-0.5 < lo and hi < 0.5):
        bad.append("caption: similar compliance at 12 s not supported")
    # start-up: PRISM cheaper than Reactive from 4.5 s (12 s) and 6 s (14.5 s), costlier below
    r = T16[(T16.comparator == "Reactive")]
    first = {d: min(r[(r.deadline_s == d) & (r.cost_hi < 0)].startup_s) for d in (12, 14.5)}
    costlier_below = all((r[(r.deadline_s == d) & (r.startup_s < first[d])].cost_lo > 0).all() for d in (12, 14.5))
    if not (first == {12: 4.5, 14.5: 6.0} and costlier_below and "start-ups of 4.5–6 s" in cap):
        bad.append(f"caption start-up clause against R3-T16: cheaper from {first}, costlier below: {costlier_below}")
    # memory: PRISM 2048 MB in every test epoch; MemAdapt-q90 2048 MB with QuantProv-q90's parameters on all 80 trace-deadline pairs
    ok_mem = (set(mem_prism) == {2048.0} and len(ma) == 80 and (ma.memory_mb == 2048).all()
              and (ma.parameter.values == qp.loc[ma.index].parameter.values).all() and (qp.memory_mb == 2048).all())
    if not (ok_mem and "chose 2048 MB like PRISM and QuantProv-q90's settings" in cap):
        bad.append(f"caption memory clause: PRISM memories {mem_prism}; MemAdapt-q90 rows {len(ma)}")
    # matched rate at 14.5 s: QuantProv-q90's frontier within 2% of PRISM at PRISM's rate
    mr = MR[(MR.deadline_s == 14.5) & (MR.comparator == "QuantProv-q90") & (MR.cost_level == "central")]
    if not (len(mr) == 1 and -2 < mr.iloc[0].lo and mr.iloc[0].hi < 2 and "within 2% of PRISM's" in cap):
        bad.append("caption: 'within 2%' not supported by R3-A1_matched_at_prism_rate.csv")
    # no cheaper, less compliant PRISM setting at 14.5 s
    sp = want[("selected", "PRISM", 14.5, "cost_usd")][0], want[("selected", "PRISM", 14.5, "viol_pct")][0]
    cheaper_less = [k for k, (c, v) in frontier.items() if k[0] == "PRISM" and v > sp[1] + 1e-9 and c < sp[0] - 0.005]
    if cheaper_less or "no cheaper, less compliant setting" not in cap:
        bad.append(f"caption: PRISM settings cheaper and less compliant: {cheaper_less}")
    # build: the held-out run's environment records commit 460e662 and Windows
    if not (env and all("460e662" in json.dumps(e) and "Windows" in json.dumps(e) for e in env)):
        bad.append("run environment does not record commit 460e662 on Windows")
    return bad


drawn = pd.read_csv(os.path.join(FIG, NAME + ".csv"), dtype=str, keep_default_na=False).to_dict("records")
texts = open(os.path.join(FIG, NAME + "_texts.txt"), encoding="utf-8").read().splitlines()
caption = open(CAP, encoding="utf-8").read()
png = os.path.join(FIG, NAME + ".png")
bad = check(drawn, texts, caption, png)
size = os.path.getsize(png)
print(f"{NAME}: {len(drawn)} drawn values, {len(texts)} texts, caption {len(caption.split())} words; PRISM test-epoch memories {mem_prism}")
print(f"image {Image.open(png).size}, dpi {Image.open(png).info.get('dpi')}, {size} bytes" + ("" if size <= 45000 else " (WARNING: over 45 KB)"))
for b in bad:
    print("DIFFERENCE:", b)
print(f"differences: {len(bad)}; largest relative difference of a drawn value {WORST[0]:.2e} (tolerance {REL:g}, floor 1e-5 absolute)")
rc = 1 if bad else 0
if "selftest" in opt:
    def plant(i):
        d, t, c = copy.deepcopy(drawn), list(texts), caption
        if i == 0:
            r = next(r for r in d if r["element"] == "paired" and r["quantity"] == "cost_pct")
            r["value"] = f"{float(r['value']) * (1 + 1e-4):.6g}"
        elif i == 1:
            r = next(r for r in d if r["element"] == "paired" and r["series"] == "Reactive" and r["deadline_s"] == "12" and r["quantity"] == "viol_points")
            r["value"] = f"{float(r['value']) + 1e-4:.6g}"
        elif i == 2:
            for r in d:
                if r["element"] == "paired":
                    r["series"] = {"Reactive": "QuantProv-q90", "QuantProv-q90": "Reactive"}[r["series"]]
        elif i == 3:
            d.remove(next(r for r in d if r["element"] == "frontier"))
        elif i == 4:
            c = c.replace("27.1% more than", "27.2% more than")
        elif i == 5:
            c = c.replace("commit fd8b01a", "commit 460e662")
        return check(d, t, c, png)
    caught = [bool(plant(i)) for i in range(6)]
    print(f"self-test: {sum(caught)} of 6 planted errors caught {caught}")
    rc = rc or (0 if all(caught) else 1)
sys.exit(rc)
