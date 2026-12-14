#!/usr/bin/env python3
"""Independent check of the proposed graphical abstract (R3-F6; edit register ER-002) and of its caption (ER-003).

What it checks, and from what (never from the summary tables that graphical_abstract.py read):
  drawn values   every value in the drawn-values file (<name>.csv), re-derived:
                   paired differences  R3-A1_per_trace.csv, selected rows: per-trace cost (%) and violating-window (points) differences of PRISM
                                       against QuantProv-q90 and Reactive, means and 95% t intervals over the 40 traces
                   frontiers (14.5 s)  R3-A1_test_frontier_per_trace.csv: mean cost and violating windows per family and setting
                   selected settings   R3-A1_per_trace.csv: means and 95% t intervals at 14.5 s
                   C1 (Round 2)        prism-repro/docs/reproducibility/tables/TR1_confirmatory_C1_C3.md, the Round-2 table (not R3-T10a)
                   contrast (C1')      the raw test outputs of the Configuration A run (confirmatory_A): per-trace means over the test weeks of
                                       cost_ext central and 100 x violating_window_rate of the selected runs, paired, 95% t intervals
                   1024 MB comparator  R3-A1_per_trace.csv, reference rows "QuantProv-q90, 1024 MB, a = 1": every window violated, every trace
  drawn texts    the text record (<name>_texts.txt): every value label formatted from the re-derived numbers and in row order (QuantProv-q90 at
                 14.5 s and 12 s, then Reactive), the deadline labels in that order, the strip's numbers, the off-axis note, the panel titles
                 (the frontier panel at 14.5 s), units, the sign note, the scope line and the article title (prism-repro/CITATION.cff)
  image          the PNG: 660 x 295 px, tagged >= 299.5 dpi, at most 45,000 bytes, and each family colour present exactly
  caption        every number and clause of ER-003 against these values, the start-up sweep (R3-T16_paired.csv: cost and violating windows), the
                 matched-rate table (R3-A1_matched_at_prism_rate.csv), the held-out run's test outputs (PRISM's memory in every test epoch; the
                 memory shares of PRISM's off-axis budgets), R3-A1_selections.csv (MemAdapt-q90), the run's environment record and the repository
                 (the Round-2 build's commit must exist; README maps it to TR1's original identifier)
It does not read the rendered marks' positions; the independent audit of cycle 4 checked them in the PDF's vector geometry.
Adapted for author decision AD-3 (commit identifiers dropped from the caption; pre-production phase, V38/11): the builds are verified against
the records, not against identifiers in the caption: every environment record of the held-out run names one clean commit on Windows 11, that
commit is 460e662 (pinned) and the commit of the tag protocol-v3-frozen, README.md names it for the frozen protocol, and README.md maps TR1's build to a commit of
the repository; the caption carries the build statement once, and any commit identifier it names must equal the verified build. ER-X08's clause
on smoothed headroom (PredHead+S) is re-derived from the per-trace table (required with --require-x08).
--selftest plants twenty-three errors in copies and requires each to be caught.
  python verify_graphical_abstract.py <tables dir> <figures dir> <held-out run dir> <Configuration A run dir> <TR1.md> <caption.txt>
         [--label=R3-F6] [--selftest] [--require-x08]"""
import copy
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats

T, FIG, RUN, RUN_A, TR1, CAP = sys.argv[1:7]
opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[7:] if a.startswith("--"))
NAME = opt.get("label", "R3-F6") + "_graphical_abstract_proposed"
REPO = os.path.abspath(os.path.join(os.path.dirname(TR1), "..", "..", "..", ".."))
REL = 1e-5        # relative, floor 1e-5 absolute: the per-trace tables re-derived from and the drawn CSV carry 6 significant digits (as verify_primary.py)
WORST = [0.0]
FAMCOL = {"PRISM": (0x25, 0x7d, 0xe0), "QuantProv-q90": (0xf4, 0x72, 0x30), "Reactive": (0x66, 0x66, 0x66)}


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
want = {}
for comp in ("QuantProv-q90", "Reactive"):
    for d in (14.5, 12.0):
        p = S[(S.name == "PRISM") & (S.deadline == d)].set_index("seed")
        c = S[(S.name == comp) & (S.deadline == d)].set_index("seed")
        assert len(p) == 40 and set(p.index) == set(c.index), (comp, d)
        c = c.loc[p.index]
        want[("paired", comp, d, "cost_pct")] = tint(100 * (p.central - c.central) / c.central)
        want[("paired", comp, d, "viol_points")] = tint(p.viol - c.viol)
SEC = {}
for d in (14.5, 12.0):
    p = S[(S.name == "PRISM") & (S.deadline == d)].set_index("seed")
    c = S[(S.name == "PredHead+S") & (S.deadline == d)].set_index("seed")
    assert len(p) == 40 and set(p.index) == set(c.index), ("PredHead+S", d)
    c = c.loc[p.index]
    SEC[(d, "cost_pct")] = tint(100 * (p.central - c.central) / c.central)
    SEC[(d, "viol_points")] = tint(p.viol - c.viol)
FT = pd.read_csv(os.path.join(T, "R3-A1_test_frontier_per_trace.csv"))
FT = FT[FT.deadline == 14.5]
frontier = {}
for (f, prm), g in FT.groupby(["family", "param"]):
    if f in FAMCOL:
        assert len(g) == 40, (f, prm)
        frontier[(f, float(prm))] = (g.cost.mean(), g.viol.mean())
for f in FAMCOL:
    g = S[(S.name == f) & (S.deadline == 14.5)]
    assert len(g) == 40, f
    want[("selected", f, 14.5, "cost_usd")] = tint(g.central)
    want[("selected", f, 14.5, "viol_pct")] = tint(g.viol)
tr1 = open(TR1, encoding="utf-8").read()
m = re.search(r"\| C1 \| PRISM vs QuantProv_q90 \| 25 \| ([+-][\d.]+) \| \[([+-]?[\d.]+), ([+-][\d.]+)\] \| [^|]+\| ([+-][\d.]+) \| "
              r"\[([+-][\d.]+), ([+-][\d.]+)\] \|", tr1)
assert m, "C1 row of TR1 not found"
C1 = dict(cost=tuple(float(x) for x in m.group(1, 2, 3)), viol=tuple(float(x) for x in m.group(4, 5, 6)))
build_tr1 = re.search(r"commit ([0-9a-f]{7})", tr1).group(1)
# contrast: C1' under Configuration A from the raw test outputs of confirmatory_A (selected runs, 14.5 s)
per = {}
for f in sorted(glob.glob(os.path.join(RUN_A, "*", "test_*.json"))):
    j = json.load(open(f, encoding="utf-8"))
    seed = os.path.basename(os.path.dirname(f))
    for r in j["runs"]:
        for fam in ("PRISM", "QuantProv-q90"):
            if f"selected|{fam}|14.5" in (r.get("roles") or []):
                per.setdefault((seed, fam), []).append((r["cost_ext"]["central"], 100 * r["outcome"]["14.5"]["violating_window_rate"]))
seeds = sorted({s for s, _ in per})
assert len(seeds) == 25 and all(len(per[(s, f)]) == 4 for s in seeds for f in ("PRISM", "QuantProv-q90")), (len(seeds), {k: len(v) for k, v in per.items()})
pa = np.array([np.mean([c for c, _ in per[(s, "PRISM")]]) for s in seeds])
qa = np.array([np.mean([c for c, _ in per[(s, "QuantProv-q90")]]) for s in seeds])
pv = np.array([np.mean([v for _, v in per[(s, "PRISM")]]) for s in seeds])
qv = np.array([np.mean([v for _, v in per[(s, "QuantProv-q90")]]) for s in seeds])
CON = dict(cost=tint(100 * (pa - qa) / qa), viol=tint(pv - qv))
ref = PT[(PT.kind == "reference") & (PT.name == "QuantProv-q90, 1024 MB, a = 1")]
# memory in the held-out test outputs: every PRISM epoch of the selected runs (npz), and the shares of PRISM's off-axis budgets (json)
mem_prism, share1024 = {}, {}
for f in sorted(glob.glob(os.path.join(RUN, "*", "test_*.npz"))):
    z = np.load(f, allow_pickle=False)
    for k in z.keys():
        if k.startswith("PRISM|") and k.endswith("|mem"):
            for v, n in zip(*np.unique(z[k], return_counts=True)):
                mem_prism[float(v)] = mem_prism.get(float(v), 0) + int(n)
nweeks = 0
for f in sorted(glob.glob(os.path.join(RUN, "*", "test_*.json"))):
    nweeks += 1
    for r in json.load(open(f, encoding="utf-8"))["runs"]:
        if r["run"] in ("PRISM|auto|0.05|D14.5", "PRISM|auto|0.08|D14.5"):
            share1024.setdefault(r["run"], []).append(float(r["mem_share"].get("1024", 0.0)))
OFFAX = sorted(k[1] for k, (c, v) in frontier.items() if k[0] == "PRISM" and v > 4.0)
SEL = pd.read_csv(os.path.join(T, "R3-A1_selections.csv"))
ma = SEL[SEL.family == "MemAdapt-q90"].set_index(["seed", "deadline_s"]).sort_index()
qp = SEL[SEL.family == "QuantProv-q90"].set_index(["seed", "deadline_s"]).sort_index()
T16 = pd.read_csv(os.path.join(T, "R3-T16_paired.csv"))
MR = pd.read_csv(os.path.join(T, "R3-A1_matched_at_prism_rate.csv"))
env = [json.load(open(e, encoding="utf-8")) for e in sorted(glob.glob(os.path.join(RUN, "environment_*.json")))]
cff = open(os.path.join(REPO, "prism-repro", "CITATION.cff"), encoding="utf-8").read()
TITLE = re.search(r"preferred-citation:\s*\n\s*type: article\s*\n\s*title: \"([^\"]+)\"", cff).group(1)
readme = open(os.path.join(REPO, "README.md"), encoding="utf-8").read()
TAG = subprocess.run(["git", "-C", REPO, "rev-parse", "protocol-v3-frozen^{commit}"], capture_output=True, text=True).stdout.strip()
FROZEN = "460e66228350191ab1cf8fb016f341f0bfde584c"   # the frozen protocol commit (RFC 3161 time-stamped manifest; README; Section V-E): pinned, not only resolved from the tag


def is_commit(h):
    r = subprocess.run(["git", "-C", REPO, "cat-file", "-t", h], capture_output=True, text=True)
    return r.stdout.strip() == "commit"


def check(drawn, texts, caption, png, env_=None, readme_=None, tag_=None):
    env_ = env if env_ is None else env_
    readme_ = readme if readme_ is None else readme_
    tag_ = TAG if tag_ is None else tag_
    bad = []
    # 1. drawn values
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
    strip = {(r["series"], r["quantity"].split(" ")[0]): r for r in drawn if r["element"] == "C1 strip"}
    c1c, c1v = strip.get(("QuantProv-q90", "cost_pct")), strip.get(("QuantProv-q90", "viol_points"))
    if not (c1c and c1v):
        bad.append("C1 strip rows missing")
    else:
        if tuple(round(float(c1c[k]), 2) for k in ("value", "lo", "hi")) != C1["cost"]:
            bad.append(f"C1 cost {c1c['value']} against Round 2 {C1['cost']}")
        if tuple(round(float(c1v[k]), 3) for k in ("value", "lo", "hi")) != C1["viol"]:
            bad.append(f"C1 violating windows {c1v['value']} against Round 2 {C1['viol']}")
    for q, key in (("cost_pct", "cost"), ("viol_points", "viol")):
        r = strip.get(("QuantProv-q90, contrast", q))
        if not r or not all(close(r[k], CON[key][i]) for i, k in enumerate(("value", "lo", "hi"))):
            bad.append(f"contrast {q}: drawn {r and r['value']}, re-derived from the Configuration A test outputs {CON[key][0]:.6g}")
    if not (len(ref) == 80 and (ref.viol == 100).all()):
        bad.append("the 1024 MB comparator does not violate every window on every trace")
    # 2. drawn texts
    alltext = " ".join(texts)
    vals = [sg(want[("paired", c, d, "cost_pct")][0], 1) + "%" for c in ("QuantProv-q90", "Reactive") for d in (14.5, 12.0)]
    pts = [sg(want[("paired", c, d, "viol_points")][0], 2) for c in ("QuantProv-q90", "Reactive") for d in (14.5, 12.0)]
    seq = [t for t in texts if t in set(vals) | set(pts)]
    if seq != vals + pts:
        bad.append(f"value labels {seq}, expected in row order {vals + pts}")
    heads = [t for t in texts if t in ("vs QuantProv-q90 (quantile rule)", "vs reactive provisioning", "14.5 s", "12 s")]
    if heads != ["vs QuantProv-q90 (quantile rule)", "14.5 s", "12 s", "vs reactive provisioning", "14.5 s", "12 s"]:
        bad.append(f"row labels {heads}")
    for s in (f"{sg(C1['cost'][0], 2)}% [{sg(C1['cost'][1], 2)}, {sg(C1['cost'][2], 2)}]", f"violating windows {sg(round(C1['viol'][0], 2), 2)} points",
              f"{sg(CON['cost'][0], 2)}% [{sg(CON['cost'][1], 2)}, {sg(CON['cost'][2], 2)}]", f"violating windows {sg(CON['viol'][0], 2)} points",
              "Configuration A (assumed constants, independent stage times)", "25 traces", "25 new traces",
              "1024 MB comparator violates every window under Configuration B",
              f"PRISM ε {' and '.join(f'{p:g}' for p in OFFAX)}: {min(frontier[('PRISM', p)][1] for p in OFFAX):.0f}–"
              f"{max(frontier[('PRISM', p)][1] for p in OFFAX):.0f}% of windows violated (off axis)",
              "Cost against compliance, 14.5 s", "weekly cost (USD) against violating windows (%)", "Cost (%)", "Violating windows (points)",
              "below 0: PRISM cheaper, or fewer violating windows", "PRISM against each comparator", "2% target",
              "Prespecified held-out evaluation · Configuration B · 40 new traces · event-level simulator · 95% intervals"):
        if s not in alltext:
            bad.append(f"drawn texts lack '{s}'")
    if TITLE.replace("-", "–") not in alltext.replace("-", "–"):
        bad.append("the drawn title is not the article title of CITATION.cff")
    # 3. image
    im = Image.open(png)
    dpi = im.info.get("dpi", (0, 0))
    if im.size != (660, 295) or min(dpi) < 299.5 or im.format != "PNG" or os.path.getsize(png) > 45000:
        bad.append(f"image {im.size}, dpi {dpi}, format {im.format}, {os.path.getsize(png)} bytes")
    cols = {tuple(c) for c in np.asarray(im.convert("RGB")).reshape(-1, 3).tolist()}
    miss = [f for f, c in FAMCOL.items() if c not in cols]
    if miss:
        bad.append(f"family colours missing from the PNG: {miss}")
    # 4. caption
    cap = caption
    P = {k: v[0] for k, v in want.items()}
    for s in (f"{P[('paired', 'QuantProv-q90', 14.5, 'cost_pct')]:.1f}% more than", f"({P[('paired', 'QuantProv-q90', 12.0, 'cost_pct')]:.1f}% at 12 s)",
              f"{-P[('paired', 'QuantProv-q90', 14.5, 'viol_points')]:.2f} ({-P[('paired', 'QuantProv-q90', 12.0, 'viol_points')]:.2f}) points fewer",
              f"{-P[('paired', 'Reactive', 14.5, 'cost_pct')]:.1f}% ({-P[('paired', 'Reactive', 12.0, 'cost_pct')]:.1f}%) less than reactive",
              f"{-P[('paired', 'Reactive', 14.5, 'viol_points')]:.2f} points fewer violating windows",
              f"{sg(C1['cost'][0], 2)}%, {sg(C1['cost'][1], 2)}% to {sg(C1['cost'][2], 2)}%",
              f"{sg(C1['viol'][0], 2)} points, {sg(C1['viol'][1], 2)} to {sg(C1['viol'][2], 2)}",
              f"PRISM cost {CON['cost'][0]:.1f}% more ({CON['cost'][1]:.1f}% to {CON['cost'][2]:.1f}%) with {-CON['viol'][0]:.2f} points fewer violating windows",
              "40 new synthetic traces", "25 traces", "25 new traces", "billed as in Round 2",
              "every comparator's memory size selected on validation or, for MemAdapt-q90, by its rule",
              "selects a larger memory size at a small enough risk budget"):
        if s not in cap:
            bad.append(f"caption lacks '{s}'")
    v, lo, hi = want[("paired", "Reactive", 12.0, "viol_points")]
    if "(similar compliance at 12 s)" not in cap or not (-0.5 < lo and hi < 0.5):
        bad.append("caption: similar compliance at 12 s against reactive provisioning not stated or not supported")
    # start-up: cheaper than Reactive from 4.5 s (12 s) and 6 s (14.5 s), costlier below; at 12 s from 6 s more violating windows, at 14.5 s never
    r = T16[T16.comparator == "Reactive"]
    first = {d: min(r[(r.deadline_s == d) & (r.cost_hi < 0)].startup_s) for d in (12, 14.5)}
    costlier_below = all((r[(r.deadline_s == d) & (r.startup_s < first[d])].cost_lo > 0).all() for d in (12, 14.5))
    more12 = sorted(r[(r.deadline_s == 12) & (r.viol_lo > 0) & (r.startup_s >= first[12])].startup_s)
    later12 = sorted(r[(r.deadline_s == 12) & (r.startup_s >= 6)].startup_s)
    more145 = r[(r.deadline_s == 14.5) & (r.viol_lo > 0) & (r.startup_s >= first[14.5])]
    fewer_at_first12 = bool((r[(r.deadline_s == 12) & (r.startup_s == first[12])].viol_hi < 0).all())
    if not (first == {12: 4.5, 14.5: 6.0} and costlier_below and "showed this cost advantage only from start-ups of 4.5–6 s" in cap):
        bad.append(f"caption start-up clause (cost) against R3-T16: cheaper from {first}, costlier below: {costlier_below}")
    if not (more12 == later12 and more12 and min(more12) == 6 and fewer_at_first12 and more145.empty
            and "and at 12 s from 6 s with more violating windows" in cap):
        bad.append(f"caption start-up clause (violating windows) against R3-T16: more at 12 s at {more12}; at 14.5 s at {list(more145.startup_s)}")
    ok_mem = (set(mem_prism) == {2048.0} and len(ma) == 80 and (ma.memory_mb == 2048).all()
              and (ma.parameter.values == qp.loc[ma.index].parameter.values).all() and (qp.memory_mb == 2048).all())
    if not (ok_mem and "which, like PRISM, chose 2048 MB, and chose QuantProv-q90's settings" in cap):
        bad.append(f"caption memory clause: PRISM memories {mem_prism}; MemAdapt-q90 rows {len(ma)}")
    off_ok = (OFFAX == [0.05, 0.08] and all(len(share1024[k]) == nweeks == 160 for k in share1024) and len(share1024) == 2
              and all(np.mean(v) >= 0.95 for v in share1024.values()))
    lo_v, hi_v = (min(frontier[("PRISM", p)][1] for p in OFFAX), max(frontier[("PRISM", p)][1] for p in OFFAX)) if OFFAX else (0, 0)
    if not (off_ok and f"its two largest risk budgets (ε 0.05 and 0.08) stayed mostly at 1024 MB and violated {lo_v:.0f}–{hi_v:.0f}% of windows" in cap):
        bad.append(f"caption off-axis clause: budgets {OFFAX}, 1024 MB shares {({k: round(float(np.mean(v)), 4) for k, v in share1024.items()})}")
    mr = MR[(MR.deadline_s == 14.5) & (MR.comparator == "QuantProv-q90") & (MR.cost_level == "central")]
    if not (len(mr) == 1 and -2 < mr.iloc[0].lo and mr.iloc[0].hi < 2 and "within 2% of PRISM's" in cap):
        bad.append("caption: 'within 2%' not supported by R3-A1_matched_at_prism_rate.csv")
    sp = want[("selected", "PRISM", 14.5, "cost_usd")][0], want[("selected", "PRISM", 14.5, "viol_pct")][0]
    cheaper_less = [k for k, (c, v) in frontier.items() if k[0] == "PRISM" and v > sp[1] + 1e-9 and c < sp[0] - 0.005]
    if cheaper_less or "no cheaper, less compliant setting" not in cap:
        bad.append(f"caption: PRISM settings cheaper and less compliant: {cheaper_less}")
    # builds (AD-3): verified against the records; the caption's identifiers are optional and, if present, must match
    commits = {str(e.get("commit", "")) for e in env_}
    held = next(iter(commits)) if len(commits) == 1 else ""
    if not (env_ and re.fullmatch(r"[0-9a-f]{40}", held) and held == tag_ and held == FROZEN
            and all(e.get("dirty", "x") == "" and str(e.get("platform", "")).startswith("Windows-11") for e in env_)):
        bad.append(f"run environment: commits {sorted(c[:7] for c in commits)}, protocol-v3-frozen {tag_[:7]}; one clean build of the frozen "
                   f"protocol on Windows 11 required")
    fr = re.search(r"\| Frozen protocol of Round 3[^|]*\| ([0-9a-f]{7}), tag `protocol-v3-frozen`", readme_)
    if not (fr and held.startswith(fr.group(1))):
        bad.append(f"README.md does not name the held-out build {held[:7]} for the frozen protocol ({fr and fr.group(1)})")
    r2 = re.search(rf"\| ([0-9a-f]{{7}}) \({build_tr1}\) \|", readme_)
    r2 = r2.group(1) if r2 else ""
    if not (r2 and is_commit(r2)):
        bad.append(f"README.md does not map TR1's build {build_tr1} to a commit of the repository ({r2 or 'no row'})")
    st = re.findall(r"Held-out values from one build(?: \(commit ([0-9a-f]{7,40})\))? on Windows 11; C1 from the Round-2 build"
                    r"(?: \(commit ([0-9a-f]{7,40})\))?, whose stored test weeks this revision regenerated identically\.", cap)
    if len(st) != 1:
        bad.append(f"caption: build statement found {len(st)} times (required once)")
    else:
        h1, h2 = st[0]
        if h1 and not held.startswith(h1):
            bad.append(f"caption names the held-out build {h1}; the run environment records {held[:7]}")
        if h2 and not (r2 and (h2.startswith(r2) or r2.startswith(h2)) and is_commit(h2)):
            bad.append(f"caption names the Round-2 build {h2}; README.md maps TR1's {build_tr1} to {r2}")
    # ER-X08 (AD-3): smoothed headroom, re-derived from the per-trace table
    if "smoothed headroom (PredHead+S)" in cap or "require-x08" in opt:
        x08 = (f"smoothed headroom (PredHead+S), a prespecified secondary comparator, gave the same trade-off as the quantile rule (PRISM "
               f"{SEC[(14.5, 'cost_pct')][0]:.1f}% and {SEC[(12.0, 'cost_pct')][0]:.1f}% costlier, with {-SEC[(14.5, 'viol_points')][0]:.2f} and "
               f"{-SEC[(12.0, 'viol_points')][0]:.2f} points fewer violating windows)")
        same = all(SEC[(d, "cost_pct")][1] > 0 and SEC[(d, "viol_points")][2] < 0 and want[("paired", "QuantProv-q90", d, "cost_pct")][1] > 0
                   and want[("paired", "QuantProv-q90", d, "viol_points")][2] < 0 for d in (14.5, 12.0))
        if x08 not in cap or not same:
            bad.append(f"caption: ER-X08 clause not as re-derived ('{x08}'; same trade-off at both deadlines: {same})")
    return bad


drawn = pd.read_csv(os.path.join(FIG, NAME + ".csv"), dtype=str, keep_default_na=False).to_dict("records")
texts = open(os.path.join(FIG, NAME + "_texts.txt"), encoding="utf-8").read().splitlines()
caption = open(CAP, encoding="utf-8").read()
png = os.path.join(FIG, NAME + ".png")
bad = check(drawn, texts, caption, png)
print(f"{NAME}: {len(drawn)} drawn values, {len(texts)} texts, caption {len(caption.split())} words; PRISM test-epoch memories {mem_prism}; "
      f"1024 MB share of PRISM's off-axis budgets over {nweeks} test weeks: {({k: round(float(np.mean(v)), 4) for k, v in share1024.items()})}")
print(f"contrast (Configuration A, 25 traces, 14.5 s) from the raw test outputs: cost {CON['cost'][0]:.4f}% [{CON['cost'][1]:.4f}, {CON['cost'][2]:.4f}], "
      f"violating windows {CON['viol'][0]:.4f} [{CON['viol'][1]:.4f}, {CON['viol'][2]:.4f}] points")
print(f"image {Image.open(png).size}, dpi {Image.open(png).info.get('dpi')}, {os.path.getsize(png)} bytes")
NAMES_IDS = bool(re.search(r"build \(commit [0-9a-f]{7}", caption))
HELD = sorted({str(e.get("commit"))[:7] for e in env})
print(f"builds: held-out {HELD} ({len(env)} environment records), protocol-v3-frozen {TAG[:7]}; "
      f"PRISM vs PredHead+S: cost {SEC[(14.5, 'cost_pct')][0]:.4f}% / {SEC[(12.0, 'cost_pct')][0]:.4f}%, violating windows "
      f"{SEC[(14.5, 'viol_points')][0]:.4f} / {SEC[(12.0, 'viol_points')][0]:.4f} points (14.5 s / 12 s); caption names commit identifiers: {NAMES_IDS}")
for b in bad:
    print("DIFFERENCE:", b)
print(f"differences: {len(bad)}; largest relative difference of a drawn value {WORST[0]:.2e} (tolerance {REL:g}, floor 1e-5 absolute)")
rc = 1 if bad else 0
if "selftest" in opt:
    tmp = tempfile.mkdtemp(prefix="verify_ga_")
    im0 = Image.open(png)
    small = os.path.join(tmp, "small.png")
    im0.resize((659, 295)).save(small, dpi=(300, 300))
    nocol = os.path.join(tmp, "nocol.png")
    a = np.asarray(im0.convert("RGB")).copy()
    a[(a == FAMCOL["PRISM"]).all(-1)] = (0x24, 0x7d, 0xe0)
    Image.fromarray(a).save(nocol, dpi=(300, 300))

    def plant(i):
        d, t, c, g = copy.deepcopy(drawn), list(texts), caption, png
        e_, r_, tg_ = None, None, None
        ids = "C1 from the Round-2 build (commit e00bc4e)" in c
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
            c = (c.replace("C1 from the Round-2 build (commit e00bc4e)", "C1 from the Round-2 build (commit fd8b01a)") if ids
                 else c.replace("C1 from the Round-2 build,", "C1 from the Round-3 build,"))
        elif i == 6:
            c = c.replace("start-ups of 4.5–6 s", "start-ups of 4.5–8 s")
        elif i == 7:
            c = c.replace("and at 12 s from 6 s with more violating windows", "and at 12 s from 6 s with fewer violating windows")
        elif i == 8:
            c = c.replace(" at a small enough risk budget", "")
        elif i == 9:
            c = c.replace("violated 98–100% of windows", "violated 90–100% of windows")
        elif i == 10:
            c = c.replace("PRISM cost 6.3% more", "PRISM cost 6.2% more")
        elif i == 11:
            i1, i2 = t.index(sg(want[("paired", "QuantProv-q90", 14.5, "cost_pct")][0], 1) + "%"), t.index(sg(want[("paired", "QuantProv-q90", 12.0, "cost_pct")][0], 1) + "%")
            t[i1], t[i2] = t[i2], t[i1]
        elif i == 12:
            t = [x.replace("Cost against compliance, 14.5 s", "Cost against compliance, 12 s") for x in t]
        elif i == 13:
            t = [x.replace("+6.29% [+4.00, +8.58]", "+6.29% [+4.00, +8.68]") for x in t]
        elif i == 14:
            g = small
        elif i == 15:
            g = nocol
        elif i == 16:                                   # one environment record from another commit
            e_ = copy.deepcopy(env)
            e_[0]["commit"] = "a33e8a8" + e_[0]["commit"][7:]
        elif i == 17:                                   # a dirty build
            e_ = copy.deepcopy(env)
            e_[-1]["dirty"] = " M round3/prism_r3/driver.py"
        elif i == 18:                                   # not on Windows 11
            e_ = copy.deepcopy(env)
            e_[1]["platform"] = "Windows-10-10.0.19045-SP0"
        elif i == 19:                                   # README maps TR1's build to no commit of the repository
            r_ = re.sub(rf"\| [0-9a-f]{{7}} \({build_tr1}\) \|", f"| 0000000 ({build_tr1}) |", readme)
        elif i == 20:                                   # the tag points elsewhere
            tg_ = "a33e8a8" + TAG[7:]
        elif i == 21:                                   # a wrong identifier in the caption
            c = (c.replace("(commit 460e662)", "(commit a33e8a8)") if "(commit 460e662)" in c
                 else c.replace("Held-out values from one build on Windows 11", "Held-out values from one build (commit a33e8a8) on Windows 11"))
        elif i == 22:                                   # ER-X08: a wrong number (inserting the clause where the caption lacks it)
            if "smoothed headroom (PredHead+S)" in c:
                c = c.replace(f"(PRISM {SEC[(14.5, 'cost_pct')][0]:.1f}% and", f"(PRISM {SEC[(14.5, 'cost_pct')][0] + 0.1:.1f}% and")
            else:
                c = c.replace("(similar compliance at 12 s);", "(similar compliance at 12 s); smoothed headroom (PredHead+S), a prespecified secondary "
                              "comparator, gave the same trade-off as the quantile rule (PRISM 27.9% and 17.9% costlier, with 0.88 and 2.17 points "
                              "fewer violating windows);")
        return check(d, t, c, g, e_, r_, tg_)
    caught = [bool(plant(i)) for i in range(23)]
    print(f"self-test: {sum(caught)} of 23 planted errors caught {caught}")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    rc = rc or (0 if all(caught) else 1)
sys.exit(rc)
