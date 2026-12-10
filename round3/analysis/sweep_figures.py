#!/usr/bin/env python3
"""Sweep figures: cost and violating windows against the factor a sweep varies, one line per tuned method, one column per deadline.
  python sweep_figures.py <means.csv of summarise_sweep.py> <factor column> <x label> <out stem> [--note=...] [--log] [--ref=<reference method> ...] [--vmax=<%>]
PNG (300 dpi), PDF and the plotted data as CSV. Colours: validated categorical slots 1-3 and a neutral grey; every series also has its own marker.
--ref adds a reference method of the table (e.g. "On demand, 2048 MB") as a dark dashed line with crosses and no band; --vmax caps the violating-window
axis, and every plotted mean above the cap is written at the top edge with its value, so no point is hidden."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import AXIS, FAM, INK, INK2, frame, save  # noqa: E402,F401

# MemAdapt-q90 first, wide, so that where it coincides with QuantProv-q90 (both at 2048 MB) it shows as a halo around that line
STYLE = {"MemAdapt-q90": ("#00b894", "D"), "PRISM": FAM["PRISM"], "QuantProv-q90": FAM["QuantProv-q90"], "Reactive": FAM["Reactive"]}
WIDE = {"MemAdapt-q90": (5, 8)}

if __name__ == "__main__":
    means, factor, xlab, stem = sys.argv[1:5]
    o = dict(a[2:].split("=", 1) for a in sys.argv[5:] if "=" in a)
    logx = "--log" in sys.argv
    refs = [a.split("=", 1)[1] for a in sys.argv[5:] if a.startswith("--ref=")]
    vmax = float(o["vmax"]) if "vmax" in o else None
    A = pd.read_csv(means)
    M = A[(A.kind == "selected") & A.method.isin(list(STYLE))].sort_values(factor)
    Rf = A[(A.kind == "reference") & A.method.isin(refs)].sort_values(factor)
    missing = [r for r in refs if r not in set(Rf.method)]
    if missing:
        sys.exit(f"reference method(s) not in the table: {missing}")
    ds = sorted(M.deadline_s.unique(), reverse=True)
    fig, axes = plt.subplots(2, len(ds), figsize=(7.16, 4.8), squeeze=False, sharex=True)
    for j, d in enumerate(ds):
        for i, (y, lo, hi, lab) in enumerate((("cost", "cost_lo", "cost_hi", "Weekly cost (USD)"), ("violating_pct", "viol_lo", "viol_hi", "Violating windows (%)"))):
            ax = axes[i][j]
            frame(ax)
            if i == 1:
                ax.axhline(2.0, color=AXIS, linewidth=0.8)
                ax.text(1.01, 2.0, "2%\ntarget", transform=ax.get_yaxis_transform(), ha="left", va="center", color=INK2, fontsize=6.5, clip_on=False)
            for m, (c, mk) in STYLE.items():
                g = M[(M.method == m) & (M.deadline_s == d)]
                if not len(g):
                    continue
                low = np.maximum(g[lo], 0.0) if i == 1 else g[lo]          # a rate is not negative: t intervals over few traces are clipped at 0 for display
                ax.fill_between(g[factor], low, g[hi], color=c, alpha=0.10, linewidth=0)
                lw, ms = WIDE.get(m, (2, 5))
                ax.plot(g[factor], g[y], color=c, marker=mk, linewidth=lw, markersize=ms, markeredgecolor="white", markeredgewidth=1, label=m)
            for r in refs:
                g = Rf[(Rf.method == r) & (Rf.deadline_s == d)]
                ax.plot(g[factor], g[y], color=INK, linestyle=(0, (4, 2)), marker="x", linewidth=1.2, markersize=5, label=r)
            if i == 1 and vmax is not None:
                ax.set_ylim(0, vmax)
                shown = pd.concat([M[M.deadline_s == d], Rf[Rf.deadline_s == d]])
                for _, p in shown[shown[y] > vmax].iterrows():
                    ax.annotate(f"{p[y]:.1f}%", (p[factor], vmax), xytext=(0, -2), textcoords="offset points", ha="center", va="top", color=INK2, fontsize=6.5)
            if logx:
                ax.set_xscale("log")
            if i == 0:
                ax.set_title(f"Deadline {d:g} s")
            if j == 0:
                ax.set_ylabel(lab)
            if i == 1:
                ax.set_xlabel(xlab)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=len(l), bbox_to_anchor=(0.5, -0.05))
    if o.get("note"):
        fig.text(0.0, 1.01, o["note"], color=INK2, fontsize=7)
    cols = [factor, "deadline_s", "method"] + (["kind"] if refs else []) + ["cost", "cost_lo", "cost_hi", "violating_pct", "viol_lo", "viol_hi", "memory_2048_or_more_pct", "selected"]
    save(fig, os.path.dirname(stem) or ".", os.path.basename(stem), pd.concat([M, Rf])[cols])   # without --ref the data file is as before (R3-F4)
    print("written", stem)
