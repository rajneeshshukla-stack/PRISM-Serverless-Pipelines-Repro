"""Public copy (V42-D): paths relative to this repository; the article's Fig. 3 is drawn with height 2.30 in and legend band 0.34 in:
  python -I round3/analysis/article/make_fig3_risk.py <out_pdf> <out_png> <out_data_csv> 2.30 0.34

V41 article Fig. 3: predicted against simulated record-level deadline risk, and miss probability by the number of
cold stages (held-out evaluation under Configuration B, PRISM's selected runs). Derived figure drawn from stored
results only (round3/results/figures/R3-F3_risk_reliability.csv = data of the former Supplementary Fig. S7, removed in V42, and
round3/results/tables/R3-D_cold_start_strata.csv = data of Supplementary Table S23). No new experiment.

usage: python -I make_fig3_risk.py <out_pdf> <out_png> <out_data_csv> [height_in [legend_band_in]]
V42 (ART, round 1): optional figure height (default 2.75 in, the V41 layout); the same data, panels, series, intervals,
markers, colors and font sizes; only the figure height (and so the panel size) and the height of the legend band below the panels change. Inputs are read-only.
"""
import csv, hashlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # repository root
F_REL = os.path.join(REPO, "round3", "results", "figures", "R3-F3_risk_reliability.csv")
F_STR = os.path.join(REPO, "round3", "results", "tables", "R3-D_cold_start_strata.csv")

# categorical slots 1-3 of the validated default palette (all-pairs validated), the same hues and markers as
# Supplementary Fig. S7 so that the article figure and the supplementary figure read alike
SER = [("constraint", "constraint value (0.895 demand level)", "#257de0", "o"),
       ("expected", "mean over demand scenarios", "#f47230", "^"),
       ("realised", "model at realized arrivals", "#00b894", "D")]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def read(p):
    with open(p, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main():
    out_pdf, out_png, out_csv = sys.argv[1:4]
    height = float(sys.argv[4]) if len(sys.argv) > 4 else 2.75
    band = float(sys.argv[5]) if len(sys.argv) > 5 else 0.15 * 2.75
    rel, strata = read(F_REL), read(F_STR)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.edgecolor": "#bdbdbd",
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                         "axes.linewidth": 0.6, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, 3, figsize=(7.16, height), gridspec_kw={"width_ratios": [1, 1, 1.08]})
    rows_out = []
    for ax, d, ttl in ((axes[0], "14.5", "(a) Deadline 14.5 s"),
                       (axes[1], "12.0", "(b) Deadline 12 s")):
        ax.plot([1e-4, 0.2], [1e-4, 0.2], color="#bdbdbd", lw=0.8, zorder=1)
        for key, lab, col, mk in SER:
            pts = [r for r in rel if float(r["deadline_s"]) == float(d) and r["prediction"] == key]
            pts.sort(key=lambda r: float(r["predicted"]))
            x = [float(r["predicted"]) for r in pts]
            y = [float(r["observed"]) for r in pts]
            lo = [float(r["observed"]) - float(r["obs_lo"]) for r in pts]
            hi = [float(r["obs_hi"]) - float(r["observed"]) for r in pts]
            ax.errorbar(x, y, yerr=[lo, hi], color=col, lw=1.4, marker=mk, ms=4.2, mec="white", mew=0.7,
                        elinewidth=0.6, capsize=0, zorder=3)
            for r in pts:
                rows_out.append(["a" if d == "14.5" else "b", d, key, r["bin_lo"], r["bin_hi"], r["epochs"],
                                 r["records"], r["predicted"], r["observed"], r["obs_lo"], r["obs_hi"]])
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(1e-4, 0.2); ax.set_ylim(1e-4, 0.2)
        ax.set_xlabel("Predicted risk per record")
        ax.set_ylabel("Observed share of late records")
        ax.grid(True, which="major", color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.set_title(ttl, loc="left", fontsize=8, color=INK, fontweight="bold")
        ax.set_aspect("equal")
    # (c) miss probability by number of cold stages
    ax = axes[2]
    cats = ["0", "1", "2 or more"]
    shares = []
    xpos = {"14.5": -0.13, "12.0": 0.13}
    mk_d = {"14.5": "o", "12.0": "s"}
    for d in ("14.5", "12.0"):
        for i, c in enumerate(cats):
            r = [s for s in strata if float(s["deadline_s"]) == float(d) and s["stratum"] == "all"
                 and s["level"] == "all" and s["cold_stages"] == c]
            assert len(r) == 1
            r = r[0]
            x = i + xpos[d]
            obs, mod = float(r["observed_miss"]), float(r["model_miss"])
            ax.plot([x, x], [min(obs, mod), max(obs, mod)], color="#bdbdbd", lw=0.8, zorder=1)
            ax.plot([x], [mod], marker=mk_d[d], ms=5, mfc="white", mec=INK2, mew=1.0, ls="none", zorder=3)
            ax.plot([x], [obs], marker=mk_d[d], ms=5, mfc=INK, mec="white", mew=0.6, ls="none", zorder=4)
            rows_out.append(["c", d, c, "", "", "", r["records"], r["model_miss"], r["observed_miss"],
                             r["obs_lo"], r["obs_hi"]])
            if d == "14.5":
                shares.append(f"{float(r['share_pct']):.3g}%")
    ax.set_yscale("log"); ax.set_ylim(5e-5, 2.0); ax.set_xlim(-0.55, 2.55)
    ax.set_xticks(range(3)); ax.set_xticklabels([f"{c}\n({sh})" for c, sh in zip(["0", "1", "2 or more"], shares)])
    ax.set_xlabel("Cold stages per record (share)")
    ax.set_ylabel("Miss probability per record")
    ax.grid(True, axis="y", which="major", color=GRID, lw=0.5); ax.set_axisbelow(True)
    ax.set_title("(c) By cold stages", loc="left", fontsize=8, color=INK, fontweight="bold")
    h1 = [Line2D([], [], color=col, marker=mk, lw=1.4, ms=4.2, mec="white", label=lab) for _, lab, col, mk in SER]
    h1.append(Line2D([], [], color="#bdbdbd", lw=0.8, label="predicted = observed"))
    h2 = [Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5, label="observed, 14.5 s"),
          Line2D([], [], marker="s", ls="none", mfc=INK, mec="white", ms=5, label="observed, 12 s"),
          Line2D([], [], marker="o", ls="none", mfc="white", mec=INK2, ms=5, label="modeled (7), 14.5 s"),
          Line2D([], [], marker="s", ls="none", mfc="white", mec=INK2, ms=5, label="modeled (7), 12 s")]
    fig.legend(handles=h1, loc="lower left", bbox_to_anchor=(0.02, -0.01), ncol=2, frameon=False, fontsize=7,
               handlelength=2.2, columnspacing=1.2)
    fig.legend(handles=h2, loc="lower right", bbox_to_anchor=(0.995, -0.01), ncol=2, frameon=False, fontsize=7,
               columnspacing=0.8, handletextpad=0.3)
    fig.tight_layout(rect=(0, band / height, 1, 1), w_pad=1.2)
    md = {"Creator": "V42 copy of make_fig3_risk.py (derived from stored results)", "CreationDate": None, "ModDate": None}
    fig.savefig(out_pdf, metadata=md)
    fig.savefig(out_png, dpi=300)
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["panel", "deadline_s", "series_or_cold_stages", "bin_lo", "bin_hi", "epochs", "records",
                    "predicted_or_modeled", "observed", "obs_lo", "obs_hi"])
        w.writerows(rows_out)
        for p in (F_REL, F_STR):
            w.writerow(["# source", os.path.relpath(p, REPO).replace(os.sep, "/"), hashlib.sha256(open(p, "rb").read()).hexdigest()])
    print("ok", len(rows_out), "plotted values")


if __name__ == "__main__":
    main()
