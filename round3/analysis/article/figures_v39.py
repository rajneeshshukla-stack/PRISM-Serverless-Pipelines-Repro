#!/usr/bin/env python3
"""V39 rendering of R3-F1 (Fig. 2): figures.py of commit 5a50974 with larger text and the drawn note reworded; data unchanged.
Figures of the held-out evaluation: PNG (300 dpi), PDF, and the plotted data as CSV.
  python figures.py <tables dir> <out dir> [--prefix=R3-A] [--dprefix=R3-D] [--label=R3-F] [--note=<line under each title>]
F1 cost-compliance frontiers, F2 paired differences with the decision bands, F3 predicted against observed deadline risk.
Colours: validated categorical slots 1-3 (all pairs, light surface) and a neutral grey for the non-predictive rule; every series
also has its own marker and a direct label, so identity never rests on colour."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

INK, INK2, GRID, AXIS, BAND = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#efefef"
FAM = {"PRISM": ("#257de0", "o"), "QuantProv-q90": ("#f47230", "^"), "PredHead+S": ("#00b894", "D"), "Reactive": ("#666666", "s")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0, "axes.titlesize": 10,
                     "axes.titlecolor": INK, "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.dpi": 100, "savefig.dpi": 300,
                     "pdf.fonttype": 42, "legend.frameon": False, "legend.fontsize": 9})


def frame(ax):
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def save(fig, out, name, data):
    fig.savefig(os.path.join(out, name + ".png"), bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(out, name + ".pdf"), bbox_inches="tight", facecolor="white")
    data.to_csv(os.path.join(out, name + ".csv"), index=False, lineterminator="\n", float_format="%.6g")
    plt.close(fig)


def f1(T, out, p, label, note):
    M, Q = pd.read_csv(os.path.join(T, f"{p}_test_frontier_means.csv")), pd.read_csv(os.path.join(T, f"{p}_family_means.csv"))
    ds = sorted(M.deadline.unique(), reverse=True)
    fig, axes = plt.subplots(1, len(ds), figsize=(7.16, 3.0), sharey=False)
    rows, offs = [], []
    for ax, d in zip(np.atleast_1d(axes), ds):
        frame(ax)
        ax.axvline(2.0, color=AXIS, linewidth=0.8, zorder=1)
        ax.text(2.0, 0.99, " 2% target", transform=ax.get_xaxis_transform(), color=INK2, fontsize=8.5, va="top")
        sel = Q[(Q.kind == "selected") & Q.name.isin(list(FAM)) & (Q.deadline == d)]
        xmax = max(4.0, 1.25 * float(sel.viol_hi.max()))
        off = M[(M.deadline == d) & (M.viol > xmax) & M.family.isin(list(FAM))]
        offs += [f"{d:g} s, {f} {len(g)} setting{'s' if len(g) > 1 else ''} at {g.viol.min():.0f}\u2013{g.viol.max():.0f}%" for f, g in off.groupby("family")]
        for f, (c, m) in FAM.items():
            g = M[(M.family == f) & (M.deadline == d)].sort_values("param")
            rows += [dict(deadline_s=d, family=f, kind="frontier", param=r.param, cost=r.cost, viol=r.viol, drawn=bool(r.viol <= xmax)) for _, r in g.iterrows()]
            g = g[g.viol <= xmax]
            if not len(g):
                continue
            ax.plot(g.viol, g.cost, color=c, linewidth=2, marker=m, markersize=5, markeredgecolor="white", markeredgewidth=1, zorder=6 if f == "PRISM" else 3, solid_capstyle="round")  # V39 Round 3: PRISM drawn on top (review R3A-23)
            s = Q[(Q.kind == "selected") & (Q.name == f) & (Q.deadline == d)]
            for _, r in s.iterrows():
                ax.errorbar(r.viol, r.central, xerr=[[r.viol - r.viol_lo], [r.viol_hi - r.viol]], yerr=[[r.central - r.central_lo], [r.central_hi - r.central]],
                            color=c, linewidth=1, capsize=0, zorder=7 if f == "PRISM" else 4)
                ax.plot(r.viol, r.central, marker=m, markersize=9, linestyle="none", markerfacecolor="none", markeredgecolor=c, markeredgewidth=2, zorder=8 if f == "PRISM" else 5)  # hollow: coinciding settings stay visible
                rows.append(dict(deadline_s=d, family=f, kind="selected", cost=r.central, cost_lo=r.central_lo, cost_hi=r.central_hi, viol=r.viol, viol_lo=r.viol_lo, viol_hi=r.viol_hi))
        ax.set_title(f"Deadline {d:g} s")
        ax.set_xlabel("Violating windows (%)")
        ax.set_ylabel("Weekly cost (USD)")
        ax.set_xlim(0, xmax)
        inside = M[(M.deadline == d) & (M.viol <= xmax) & M.family.isin(list(FAM))]
        ax.set_ylim(0.95 * min(inside.cost.min(), sel.central_lo.min()), 1.03 * max(inside.cost.max(), sel.central_hi.max()))
    handles = [plt.Line2D([], [], color=c, marker=m, linewidth=2, markeredgecolor="white", label=f) for f, (c, m) in FAM.items()]
    handles.append(plt.Line2D([], [], color=INK2, marker="o", markersize=9, linestyle="none", markerfacecolor="white", markeredgewidth=2, label="selected setting, 95% intervals"))
    fig.subplots_adjust(bottom=0.27, wspace=0.3)
    fig.legend(handles=handles, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.01), fontsize=8.5, handlelength=1.8, columnspacing=1.2)
    a = Q[(Q.kind == "selected") & (Q.name == "MemAdapt-q90")].set_index("deadline")[["central", "viol"]]
    b = Q[(Q.kind == "selected") & (Q.name == "QuantProv-q90")].set_index("deadline")[["central", "viol"]]
    if len(a) and a.sort_index().equals(b.sort_index()):
        offs.append("MemAdapt-q90 selected the same settings as QuantProv-q90 at both deadlines and is not drawn separately")
    if offs:
        drawn = [o for o in offs if not o.startswith("MemAdapt")]  # V39: the MemAdapt-q90 note is in the article's caption
        if drawn:
            fig.text(0.0, -0.08, "Beyond the axes: " + "; ".join(drawn) + ".", color=INK2, fontsize=8.5, wrap=True)
    if note:
        fig.text(0.0, 1.02, note, color=INK2, fontsize=7)
    save(fig, out, f"{label}1_cost_compliance_frontiers", pd.DataFrame(rows))


def f2(T, out, p, label, note):
    P, S = pd.read_csv(os.path.join(T, f"{p}_paired_primary.csv")), pd.read_csv(os.path.join(T, f"{p}_paired_secondary.csv"))
    Q = pd.concat([P, S])
    Q = Q[Q.cost_level == "central"].copy()
    Q["row"] = Q.comparison + " " + Q.comparator + ", " + Q.deadline_s.map(lambda d: f"{d:g} s")
    order = [r for d in sorted(Q.deadline_s.unique(), reverse=True) for r in Q[Q.deadline_s == d].row]
    Q = Q.set_index("row").loc[order].reset_index()
    y = np.arange(len(Q))[::-1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.16, 0.28 * len(Q) + 1.0), sharey=True)
    for ax, (m, lo, hi, band, lab) in zip((a, b), (("cost_pct", "cost_lo", "cost_hi", 2.0, "Cost, PRISM relative to comparator (%)"),
                                                     ("viol_points", "viol_lo", "viol_hi", 0.5, "Violating windows, PRISM minus comparator (points)"))):
        frame(ax)
        ax.axvspan(-band, band, color=BAND, zorder=0)
        ax.axvline(0, color=AXIS, linewidth=0.8)
        ax.hlines(y, Q[lo], Q[hi], color="#257de0", linewidth=2)
        ax.plot(Q[m], y, "o", color="#257de0", markersize=5, markeredgecolor="white", markeredgewidth=1)
        ax.set_xlabel(lab)
        ax.text(band, 0.005, f" margin ±{band:g}", transform=ax.get_xaxis_transform(), color=INK2, fontsize=6.5, va="bottom")
    a.set_yticks(y)
    a.set_yticklabels(Q.row)
    a.tick_params(axis="y", length=0)
    a.set_title("Cost")
    b.set_title("Compliance")
    if note:
        fig.text(0.0, 1.0, note, color=INK2, fontsize=7)
    save(fig, out, f"{label}2_paired_differences", Q[["comparison", "comparator", "deadline_s", "cost_pct", "cost_lo", "cost_hi", "viol_points", "viol_lo", "viol_hi"]])


def f3(T, out, p, label, note):
    R = pd.read_csv(os.path.join(T, f"{p}_reliability.csv"))
    R = R[(R.bin_hi < 1) | (R.bin_lo > 0)]
    ds = sorted(R.deadline_s.unique(), reverse=True)
    S = {"constraint": ("#257de0", "o", "value the chance constraint bounds"), "expected": ("#f47230", "^", "mean over demand scenarios"),
         "realised": ("#00b894", "D", "model at realised arrivals")}
    fig, axes = plt.subplots(1, len(ds), figsize=(7.16, 3.0))
    for ax, d in zip(np.atleast_1d(axes), ds):
        frame(ax)
        g = R[R.deadline_s == d]
        lo, hi = 1e-4, 0.2
        ax.plot([lo, hi], [lo, hi], color=AXIS, linewidth=0.8, zorder=1)
        for k, (c, m, lab) in S.items():
            x = g[(g.prediction == k) & (g.records > 0)]
            ax.errorbar(x.predicted, x.observed, yerr=[x.observed - x.obs_lo, x.obs_hi - x.observed], color=c, linewidth=1, capsize=0, zorder=3)
            ax.plot(x.predicted, x.observed, marker=m, color=c, linewidth=2, markersize=5, markeredgecolor="white", markeredgewidth=1, label=lab, zorder=4)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_title(f"Deadline {d:g} s")
        ax.set_xlabel("Predicted risk per record")
        ax.set_ylabel("Observed share of late records")
        ax.annotate("predicted = observed", xy=(0.05, 0.05), xytext=(0.012, 0.11), color=INK2, fontsize=6.5, arrowprops=dict(arrowstyle="-", color=AXIS, linewidth=0.6))
    h, l = np.atleast_1d(axes)[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.07))
    if note:
        fig.text(0.0, 1.02, note, color=INK2, fontsize=7)
    save(fig, out, f"{label}3_risk_reliability", R)


if __name__ == "__main__":
    T, out = sys.argv[1:3]
    o = dict(a[2:].split("=", 1) for a in sys.argv[3:])
    os.makedirs(out, exist_ok=True)
    lab, note = o.get("label", "R3-F"), o.get("note", "")
    f1(T, out, o.get("prefix", "R3-A"), lab, note)
    f2(T, out, o.get("prefix", "R3-A"), lab, note)
    f3(T, out, o.get("dprefix", "R3-D"), lab, note)
    print("written to", out)
