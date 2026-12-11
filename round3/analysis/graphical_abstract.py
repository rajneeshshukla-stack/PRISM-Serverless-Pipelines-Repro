#!/usr/bin/env python3
"""Proposed graphical abstract (edit register ER-002): a working figure for the authors, not the submitted image.

Specification (IEEE Author Center, "Developing a Graphical Abstract", as recorded for the Round-2 image in V26/_tools/ga_v26.py):
PNG, 660 x 295 px, at least 300 dpi, under 45 KB recommended, uploaded under the file name "gagraphic". Drawn in pixels (1 pt = 100/72 px),
saved at exactly 660 x 295 px, tagged 300 dpi and reduced to a 64-colour palette; a vector PDF of the same layout is written for restyling.

Drawn only from prespecified closed-loop event-level results, every value read from its table and asserted before drawing:
  left    PRISM against QuantProv-q90 (C1') and reactive provisioning (C2') at 14.5 s and 12 s: means of per-trace differences in cost (%) and
          violating windows (points) with 95% t intervals; held-out evaluation, Configuration B, 40 traces (R3-A1_paired_primary.csv)
  right   cost-compliance frontiers at 14.5 s of PRISM, QuantProv-q90 and reactive provisioning, validation-selected settings marked
          (R3-A1_test_frontier_means.csv, R3-A1_family_means.csv; the frontiers of Fig. R3-F1, left panel, without PredHead+S)
  bottom  the Round-2 comparison C1 under Configuration A, 25 traces, at the Round-2 cost model (R3-T10a_C1_C3_extended_billing.csv, base level),
          and why it was not rerun as it stands (R3-A1_per_trace.csv: its 1024 MB comparator violates every window under Configuration B)
Colours: the categorical slots of figures.py (PRISM blue, QuantProv-q90 orange, reactive grey); every series also has its own marker and a
direct label, so identity never rests on colour. The drawn values are written to <label>_graphical_abstract_proposed.csv.

usage: python graphical_abstract.py <tables dir> <out dir> [--label=R3-F6]"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
from PIL import Image, ImageFont  # noqa: E402

T, OUT = sys.argv[1], sys.argv[2]
opt = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--"))
NAME = opt.get("label", "R3-F6") + "_graphical_abstract_proposed"
W, H, DPI = 660, 295, 100
PX = 72.0 / DPI                                   # points per pixel
INK, INK2, AXIS, GRID, BAND, STRIP = "#191919", "#5c5c5c", "#b5b5b5", "#e7e7e7", "#efefef", "#1e1e1c"
FAM = {"PRISM": ("#257de0", "o"), "QuantProv-q90": ("#f47230", "^"), "Reactive": ("#666666", "s")}
TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
REG, BOLD = os.path.join(TTF, "DejaVuSans.ttf"), os.path.join(TTF, "DejaVuSans-Bold.ttf")
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.edgecolor": AXIS, "pdf.fonttype": 42})
TITLE = ("Joint Cost–SLA Provisioning of Concurrency and Memory for Serverless Data Pipelines: "
         "A Chance-Constrained Formulation and a Simulation Study under Workload Shift")
SCOPE = "Prespecified held-out evaluation · Configuration B · 40 new traces · event-level simulator · 95% intervals"
XMAX = 4.0                                        # frontier panel: violating windows (%) shown, as in Fig. R3-F1
drawn = []                                        # every drawn value: element, series, deadline, quantity, value, lo, hi, source


def keep(element, series, deadline, quantity, value, lo, hi, source):
    drawn.append(dict(element=element, series=series, deadline_s=deadline, quantity=quantity, value=value, lo=lo, hi=hi, source=source))


# ------------------------------------------------------------------ values, asserted against their tables
P = pd.read_csv(os.path.join(T, "R3-A1_paired_primary.csv"))
ROWS = [("QuantProv-q90", 14.5), ("QuantProv-q90", 12.0), ("Reactive", 14.5), ("Reactive", 12.0)]
paired = {}
for comp, d in ROWS:
    r = P[(P.comparator == comp) & (P.deadline_s == d) & (P.cost_level == "central")]
    assert len(r) == 1, (comp, d)
    r = r.iloc[0]
    assert r.comparison == {"QuantProv-q90": "C1'", "Reactive": "C2'"}[comp] and int(r.traces) == 40 and r.cost_level == "central", r
    assert r.cost_lo <= r.cost_pct <= r.cost_hi and r.viol_lo <= r.viol_points <= r.viol_hi, r
    paired[(comp, d)] = r
    keep("paired", comp, d, "cost_pct", r.cost_pct, r.cost_lo, r.cost_hi, "R3-A1_paired_primary.csv")
    keep("paired", comp, d, "viol_points", r.viol_points, r.viol_lo, r.viol_hi, "R3-A1_paired_primary.csv")

M = pd.read_csv(os.path.join(T, "R3-A1_test_frontier_means.csv"))
Q = pd.read_csv(os.path.join(T, "R3-A1_family_means.csv"))
front, sel = {}, {}
for f in FAM:
    g = M[(M.family == f) & (M.deadline == 14.5)].sort_values("param")
    assert len(g) and (g.traces == 40).all(), f
    for _, r in g.iterrows():
        keep("frontier", f, 14.5, f"setting {r.param:g}: cost_usd, viol_pct" + ("" if r.viol <= XMAX else " (beyond the axis, not drawn)"),
             r.cost, r.viol, "", "R3-A1_test_frontier_means.csv")
    front[f] = g[g.viol <= XMAX]
    s = Q[(Q.kind == "selected") & (Q.name == f) & (Q.deadline == 14.5)]
    assert len(s) == 1 and int(s.iloc[0].traces) == 40, f
    s = s.iloc[0]
    sel[f] = s
    keep("selected", f, 14.5, "cost_usd", s.central, s.central_lo, s.central_hi, "R3-A1_family_means.csv")
    keep("selected", f, 14.5, "viol_pct", s.viol, s.viol_lo, s.viol_hi, "R3-A1_family_means.csv")
# the selected settings are chosen per trace on validation, so their mean need not coincide with one frontier setting (it does for PRISM)

C = pd.read_csv(os.path.join(T, "R3-T10a_C1_C3_extended_billing.csv"))
c1 = C[(C.comparison == "C1") & (C.cost_level == "base")]
assert len(c1) == 1 and int(c1.iloc[0].traces) == 25 and c1.iloc[0].comparator == "QuantProv-q90"
c1 = c1.iloc[0]
keep("C1 strip", "QuantProv-q90", 14.5, "cost_pct (Configuration A, Round-2 cost model)", c1.mean_of_trace_percentages, c1.lo, c1.hi, "R3-T10a_C1_C3_extended_billing.csv")
keep("C1 strip", "QuantProv-q90", 14.5, "viol_points (Configuration A)", c1.viol_points, c1.viol_lo, c1.viol_hi, "R3-T10a_C1_C3_extended_billing.csv")
PT = pd.read_csv(os.path.join(T, "R3-A1_per_trace.csv"))
ref = PT[(PT.kind == "reference") & (PT.name == "QuantProv-q90, 1024 MB, a = 1")]
assert len(ref) == 80 and (ref.viol == 100).all(), "the 1024 MB comparator does not violate every window"
keep("C1 strip", "QuantProv-q90, 1024 MB, a = 1", "12 and 14.5", "viol_pct, every trace (Configuration B)", 100.0, ref.viol.min(), ref.viol.max(), "R3-A1_per_trace.csv")


def sgn(x, nd):
    return f"{x:+.{nd}f}".replace("-", "−")


STRIP_TXT = (f"Round 2, Configuration A (assumed constants, independent stage times; 25 traces): PRISM vs QuantProv-q90 (C1), cost "
             f"{sgn(c1.mean_of_trace_percentages, 2)}% [{sgn(c1.lo, 2)}, {sgn(c1.hi, 2)}], violating windows {sgn(c1.viol_points, 2)} points "
             f"[{sgn(c1.viol_lo, 2)}, {sgn(c1.viol_hi, 2)}]. Not rerun as it stands: its 1024 MB comparator violates every window under "
             f"Configuration B.")
assert "+0.30% [−1.42, +2.01]" in STRIP_TXT and "−0.11 points [−0.27, +0.06]" in STRIP_TXT, STRIP_TXT


# ------------------------------------------------------------------ layout helpers (pixel coordinates, y from the top)
def wrap(text, ttf, px, width):
    f = ImageFont.truetype(ttf, px)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines, max(f.getlength(ln) for ln in lines)


def width(text, px, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, px).getlength(text)


fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor="#ffffff")
bg = fig.add_axes([0, 0, 1, 1], zorder=-1)
bg.axis("off")
bg.set_xlim(0, W)
bg.set_ylim(H, 0)


TEXTS = []                                        # every text drawn, in drawing order, written to <name>_texts.txt


def text(x, y, s, px, bold=False, color=INK, ha="left", va="top", box=False):
    TEXTS.append(s)
    fig.text(x / W, 1 - y / H, s, fontsize=px * PX, fontweight="bold" if bold else "normal", color=color, ha=ha, va=va,
             bbox=dict(facecolor="#ffffff", edgecolor="none", pad=0.6) if box else None)


def atext(ax, x, y, s, px, **kw):
    TEXTS.append(s)
    ax.text(x, y, s, fontsize=px * PX, **kw)


def axes_px(x0, y0, x1, y1):
    return fig.add_axes([x0 / W, 1 - y1 / H, (x1 - x0) / W, (y1 - y0) / H])


L, R = 10, 650
tl, _ = wrap(TITLE, BOLD, 13, R - L)
assert len(tl) == 2, tl
y = 5
for ln in tl:
    text(L, y, ln, 13, bold=True)
    y += 16
y += 2
sl, sw = wrap(SCOPE, REG, 11, R - L)
assert len(sl) == 1, sl
text(L, y, SCOPE, 11, color=INK2)
y_panel = y + 19

st, _ = wrap(STRIP_TXT, REG, 11, R - L - 14)
strip_h = 7 + 14 * len(st)
y_strip = H - 4 - strip_h
bg.add_patch(FancyBboxPatch((L, y_strip), R - L, strip_h, boxstyle="round,pad=0,rounding_size=4", fc=STRIP, ec="none"))
for i, ln in enumerate(st):
    text(L + 7, y_strip + 4 + 14 * i, ln, 11, color="#ffffff")
bottom = y_strip - 5

# ------------------------------------------------------------------ left: paired differences, one row per comparator and deadline
# columns: deadline label | cost axis | cost value | violating-windows axis | value; a header line names each comparator
XD, XC0, XC1, XCV, XV0, XV1, XVV = L, 50, 138, 186, 200, 290, 334
text(L, y_panel, "PRISM against each comparator", 12, bold=True)
y_col = y_panel + 17
text((XC0 + XCV) / 2 + 4, y_col, "Cost (%)", 10.5, color=INK2, ha="center")
text((XV0 + XVV) / 2 + 4, y_col, "Violating windows (points)", 10.5, color=INK2, ha="center")
ROW, HEAD = 17, 15
ys, y = {}, y_col + 16
for comp, label in (("QuantProv-q90", "vs QuantProv-q90 (quantile rule)"), ("Reactive", "vs reactive provisioning")):
    text(L, y, label, 10.5, bold=True, box=True)
    y += HEAD
    for d in (14.5, 12.0):
        ys[(comp, d)] = y + ROW / 2
        text(XD, ys[(comp, d)], f"{d:g} s", 10.5, color=INK2, va="center")
        y += ROW
    y += 3
ay0, ay1 = y_col + 16, y - 3
x_tick_y = ay1 + 2
for x0, x1, xv, key, lo_k, hi_k, lim, margin, ticks, fmt in (
        (XC0, XC1, XCV, "cost_pct", "cost_lo", "cost_hi", (-40, 34), 2.0, [-30, 0, 30], lambda v: f"{sgn(v, 1)}%"),
        (XV0, XV1, XVV, "viol_points", "viol_lo", "viol_hi", (-2.1, 0.6), 0.5, [-2, -1, 0], lambda v: sgn(v, 2))):
    ax = axes_px(x0, ay0, x1, ay1)
    ax.set_xlim(*lim)
    ax.set_ylim(ay1, ay0)                                     # data y in pixels, top down
    ax.axvspan(-margin, margin, color=BAND, zorder=0, linewidth=0)
    ax.axvline(0, color=AXIS, linewidth=1.0 * PX, zorder=1)
    for (comp, d), yy in ys.items():
        r = paired[(comp, d)]
        c, m = FAM[comp]
        ax.plot([r[lo_k], r[hi_k]], [yy, yy], color=c, linewidth=2.4 * PX, solid_capstyle="butt", zorder=2)
        ax.plot([r[key]], [yy], marker=m, markersize=7.5 * PX, color=c, markeredgecolor="#ffffff", markeredgewidth=0.9 * PX, zorder=3)
        text(xv, yy, fmt(r[key]), 10.5, ha="right", va="center")
    ax.set_yticks([])
    ax.set_xticks(ticks)
    TEXTS.extend(f"{t:g}".replace("-", "−") for t in ticks)
    ax.set_xticklabels([f"{t:g}".replace("-", "−") for t in ticks], fontsize=9.5 * PX, color=INK2)
    ax.tick_params(axis="x", length=0, pad=1.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.patch.set_alpha(0)
text(L, bottom, "below 0: PRISM cheaper, or fewer violating windows", 9.5, color=INK2, va="bottom")

# ------------------------------------------------------------------ right: frontiers at 14.5 s
XF0, XF1 = 362, R
text(XF0, y_panel, "Cost against compliance, 14.5 s", 12, bold=True)
text(XF0, y_col, "weekly cost (USD) against violating windows (%)", 10.5, color=INK2)
fx0, fx1, fy0, fy1 = XF0 + 30, R - 4, y_col + 18, bottom - 12
ax = axes_px(fx0, fy0, fx1, fy1)
ax.set_xlim(0, XMAX)
ax.set_ylim(950, 2800)
ax.grid(True, color=GRID, linewidth=0.8 * PX)
ax.set_axisbelow(True)
ax.axvline(2.0, color=AXIS, linewidth=1.0 * PX, zorder=1)
atext(ax, 2.05, 2770, "2% target", 9.5, color=INK2, va="top", ha="left")
ax.plot([2.86], [2560], marker="o", markersize=8 * PX, markerfacecolor="none", markeredgecolor=INK2, markeredgewidth=1.4 * PX)
atext(ax, 2.98, 2560, "selected on\nvalidation", 9.5, color=INK2, va="center", ha="left", linespacing=0.95)
for f in ("Reactive", "QuantProv-q90", "PRISM"):                 # PRISM drawn last, on top of the overlapping quantile frontier
    c, m = FAM[f]
    g = front[f]
    ax.plot(g.viol, g.cost, color=c, linewidth=2 * PX, marker=m, markersize=4.5 * PX, markeredgecolor="#ffffff", markeredgewidth=0.5 * PX,
            zorder=3, solid_capstyle="round")
    s = sel[f]
    ax.plot([s.viol], [s.central], marker="o", markersize=11 * PX, markerfacecolor="none", markeredgecolor=c, markeredgewidth=1.8 * PX, zorder=4)
for f, (lx, ly) in {"PRISM": (0.72, 1440), "QuantProv-q90": (2.25, 1270), "Reactive": (2.6, 2010)}.items():
    atext(ax, lx, ly, f, 10.5, color=INK, ha="left", va="center")
ax.set_xticks([0, 1, 2, 3, 4])
TEXTS.extend(["0", "1", "2", "3", "4", "1,000", "1,500", "2,000", "2,500"])
ax.set_xticklabels(["0", "1", "2", "3", "4"], fontsize=9.5 * PX, color=INK2)
ax.set_yticks([1000, 1500, 2000, 2500])
ax.set_yticklabels(["1,000", "1,500", "2,000", "2,500"], fontsize=9.5 * PX, color=INK2)
ax.tick_params(length=0, pad=1.5)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(AXIS)

# ------------------------------------------------------------------ write
os.makedirs(OUT, exist_ok=True)
raw = os.path.join(OUT, NAME + "_rgb.png")
fig.savefig(raw, dpi=DPI, facecolor="#ffffff")
fig.savefig(os.path.join(OUT, NAME + ".pdf"), dpi=DPI, facecolor="#ffffff")
plt.close(fig)
im = Image.open(raw).convert("RGB")
assert im.size == (W, H), im.size
os.remove(raw)
q = im.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
png = os.path.join(OUT, NAME + ".png")
q.save(png, dpi=(300, 300), optimize=True)
with open(os.path.join(OUT, NAME + ".csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(drawn[0]), lineterminator="\n")
    w.writeheader()
    for r in drawn:
        w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
open(os.path.join(OUT, NAME + "_texts.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(t.replace("\n", " ") for t in TEXTS) + "\n")
chk = Image.open(png)
print(f"{NAME}.png: {chk.size[0]} x {chk.size[1]} px, dpi {tuple(round(v) for v in chk.info.get('dpi'))}, {os.path.getsize(png)} bytes, mode {chk.mode}")
print(f"title lines {len(tl)}, scope width {sw:.0f} px, strip lines {len(st)}; {len(drawn)} drawn values -> {NAME}.csv")
