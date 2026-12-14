"""V41 supplementary Fig. S1(b): protocol of the held-out evaluation under Configuration B, aligned with the Round-2
protocol under Configuration A (diagram; every statement taken from V39 Supplementary Table S1(b), article Sections V-A
and V-C, and Supplementary Section S1). No data are plotted.

usage: python -I make_figS1b_protocol.py <out_pdf> <out_png>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

INK, INK2 = "#191919", "#555555"
BLUE, GREEN, ORANGE, VIOLET = "#257de0", "#00b894", "#f47230", "#6a4ce2"


def seg(ax, x0, x1, y, h, col, text, fs=6.0):
    ax.add_patch(Rectangle((x0, y), x1 - x0, h, facecolor=col + "1f", edgecolor=col, lw=1.0))
    ax.text((x0 + x1) / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.15)


def box(ax, x, y, w, h, title, body):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
                                facecolor="#f5f5f2", edgecolor="#8c8c8c", lw=0.9))
    ax.text(x + 0.01, y + h - 0.025, title, ha="left", va="top", fontsize=6.6, fontweight="bold", color=INK)
    ax.text(x + 0.01, y + h - 0.085, body, ha="left", va="top", fontsize=5.9, color=INK2, linespacing=1.22)


def main():
    out_pdf, out_png = sys.argv[1:3]
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(7.16, 3.05))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    X0, X1 = 0.135, 0.972

    def dx(day):
        return X0 + (X1 - X0) * day / 28.0
    ax.text(0.01, 0.975, "Days 1–21 are identical in every scenario of a trace. The held-out evaluation uses 40 new traces;\n"
            "development traces 101–105 and the Round-2 traces 106–130 are not among them.",
            fontsize=6.1, color=INK, va="top")
    yA, yB, h = 0.745, 0.565, 0.12
    ax.text(0.01, yA + h / 2, "Round-2 C1–C3\n(Configuration A)", ha="left", va="center", fontsize=6.1, color=INK)
    seg(ax, dx(0), dx(14), yA, h, BLUE, "Training (days 1–14): forecaster fitted once, then frozen")
    seg(ax, dx(14), dx(21), yA, h, GREEN, "Validation (days 15–21):\ncommon rule; offset\nstarts at zero")
    seg(ax, dx(21), dx(28), yA, h, ORANGE, "Test (days 22–28): four\nscenarios (C3: stationary\nonly, 12 s); not for tuning", fs=5.6)
    ax.text(0.01, yB + h / 2, "Held-out C1′–C3′\n(Configuration B)", ha="left", va="center", fontsize=6.1, color=INK)
    seg(ax, dx(0), dx(11), yB, h, BLUE, "Training (days 1–11):\nforecaster fitted once, then frozen")
    seg(ax, dx(11), dx(14), yB, h, VIOLET, "Offset\nwarm-up\n(12–14)", fs=5.6)
    seg(ax, dx(14), dx(21), yB, h, GREEN, "Validation (15–21): common\nrule from the warmed offset;\nselections committed first", fs=5.6)
    seg(ax, dx(21), dx(28), yB, h, ORANGE, "Test (days 22–28):\nfour scenarios; never\nused for tuning")
    for d in (0, 7, 11, 14, 21, 28):
        ax.plot([dx(d), dx(d)], [yB - 0.012, yB], color=INK2, lw=0.6)
        ax.text(dx(d), yB - 0.018, f"day {d}", ha="center", va="top", fontsize=5.6, color=INK2)
    by, bh, bw, gap = 0.02, 0.43, 0.232, 0.0127
    xs = [0.01 + i * (bw + gap) for i in range(4)]
    box(ax, xs[0], by, bw, bh, "1  Configuration B",
        "stage times correlated (a property\nof the synthetic workload);\nmemory scaling measured on\nAWS Lambda (Table S31);\n"
        "start-up declared, mean 6 s,\ntruncated at 10 s (not measured;\nincludes the platform's measured\ninitialization of about 115 ms)")
    box(ax, xs[1], by, bw, bh, "2  Protocol fixed first",
        "frozen and time-stamped before\nthe 40 new traces existed\n(master seed 20261209);\ndeadlines 14.5 and 12 s;\n"
        "extended billing, central values;\ncomparators' memory selected\non validation (MemAdapt-q90:\nits own rule)")
    box(ax, xs[2], by, bw, bh, "3  Closed-loop runs",
        "event-level simulator in closed\nloop; the same arrivals, random\ndraws and prices for every\nmethod; each policy sees only\n"
        "the telemetry it could have\nseen; 160 test weeks per method\nand deadline; no trace excluded")
    box(ax, xs[3], by, bw, bh, "4  Analyses",
        "primary: C1′–C3′ (one family of\nsix; Holm as sensitivity);\nsecondary: Sec-1, Sec-2, costs\nat matched compliance, risk\n"
        "diagnostics, configuration\ncontrast (first 25 traces under\nConfiguration A); by scenario:\nexploratory")
    for i in range(3):
        ax.annotate("", xy=(xs[i + 1] - 0.0005, by + bh / 2), xytext=(xs[i] + bw + 0.0005, by + bh / 2),
                    arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.9, mutation_scale=7))
    md = {"Creator": "V41 make_figS1b_protocol.py (diagram from Table S1(b) and article Sections V-A, V-C)",
          "CreationDate": None, "ModDate": None}
    fig.savefig(out_pdf, metadata=md)
    fig.savefig(out_png, dpi=300)
    print("ok")


if __name__ == "__main__":
    main()
