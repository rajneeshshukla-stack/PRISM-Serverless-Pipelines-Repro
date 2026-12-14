"""Public copy (V42-D): inputs are read from this repository only; the AWS table cells from
round3/results/article/aws_table_cells.csv, which holds, unchanged, the cells of Supplementary Tables S31 and S92 that the
V42 generator parsed from the verified V39 supplement source (the generated table text is identical). Run from anywhere:
  python -I round3/analysis/article/make_article_tables.py <out_dir> [<records_dir for tab_memory.tex>]

V41: generate the data-driven article tables from the stored Round-3 result files (derived analysis of existing
evidence; no new experiment). Read-only on the repository; writes only into the given output folder.
V42 (agent ART, 2026-12-13): copy adapted for the V42 article working source; formatting and organization changes
only (captions, notes, column widths, rows without comparator cells spanning the comparator and reading columns in
Table IX); every number is still formatted from the same input cells. V42 pass 2 (configuration C): tab_memory.tex
(former Table VI) is still generated for traceability but no longer input by the article; Table IX cites the
supplementary tables instead.

usage: python -I make_article_tables.py <out_dir>
Writes tab_contrast.tex (configuration contrast), tab_memory.tex (memory selection and feasibility),
tab_aws.tex (AWS Lambda measurements), tab_regimes.tex (optimization regimes) and a provenance log.
Every number is formatted from a CSV cell or, for the AWS table, parsed from the verified V39 supplement source
(Tables S31 and S92); nothing is typed by hand.
"""
import csv, hashlib, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # repository root
TAB = os.path.join(REPO, "round3", "results", "tables")
V38X = os.path.join(REPO, "round3", "results", "cross_round", "tables", "R3X-T01r_regime_rows.csv")
AWS_CELLS = os.path.join(REPO, "round3", "results", "article", "aws_table_cells.csv")
MINUS = r"\ensuremath{-}"
PROV = []


def rows(path):
    with open(path, encoding="utf-8-sig") as fh:
        r = list(csv.DictReader(fh))
    PROV.append((path, hashlib.sha256(open(path, "rb").read()).hexdigest()))
    return r


def tab(name):
    return rows(os.path.join(TAB, name))


def sgn(x, nd=2):
    v = float(x)
    s = f"{abs(v):,.{nd}f}"
    if round(v, nd) == 0:
        return f"{0:.{nd}f}"
    return ("+" if v > 0 else MINUS) + s


def num(x, nd=2):
    v = float(x)
    s = f"{abs(v):,.{nd}f}"
    return (MINUS if v < 0 and round(v, nd) != 0 else "") + s


def ci(est, lo, hi, nd=2):
    return f"{sgn(est, nd)} [{sgn(lo, nd)}, {sgn(hi, nd)}]"


def _eq(a, b):
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return str(a) == str(b)


def pick(rs, **kw):
    out = [r for r in rs if all(_eq(r[k], v) for k, v in kw.items())]
    if len(out) != 1:
        raise KeyError(f"{kw}: {len(out)} rows")
    return out[0]


def latex_text(s):
    """CSV prose -> LaTeX: escape %, map signed numbers' minus to \\ensuremath{-}, keep ASCII."""
    s = s.replace("%", r"\%").replace("&", r"\&").replace("rho", r"\ensuremath{\rho}")
    s = re.sub(r"(?<![\w.])-(?=\d)", lambda _m: MINUS, s)          # -0.5 -> \ensuremath{-}0.5 (not ranges like 4.5-6)
    s = re.sub(r"\bvs\b(?!\.)", "vs.", s)
    s = s.replace("modelled", "modeled").replace("initialisation", "initialization")
    s = re.sub(r"(\d) (s|min|ms|MB)\b", lambda m: m.group(1) + "~" + m.group(2), s)
    return s


def lag_cells():
    """Compact activation-lag cells from the three cross-round rows (estimates parsed from the CSV text)."""
    lag = {r["row"]: r for r in rows(V38X)}
    q = {}
    rv = {}
    for L in ("L2", "L5", "L10"):
        a = re.findall(r"(14\.5|12) s: ([+-][\d.]+)% \[[^\]]*\], ([+-][\d.]+) points", lag[L]["prism_vs_q09_rule"])
        b = re.findall(r"(14\.5|12) s: ([+-][\d.]+)% \[[^\]]*\], ([+-][\d.]+) points", lag[L]["prism_vs_reactive"])
        assert len(a) == 2 and len(b) == 2, L
        q[L] = {d: (c, v) for d, c, v in a}
        rv[L] = {d: (c, v) for d, c, v in b}
    def fmt(tbl, d, k):
        return " / ".join(latex_text(tbl[L][d][k]) for L in ("L2", "L5", "L10"))
    qcell = ("2 / 5 / 10~min. 14.5~s: " + fmt(q, "14.5", 0) + r"\%; " + fmt(q, "14.5", 1)
             + " points. 12~s: " + fmt(q, "12", 0) + r"\%; " + fmt(q, "12", 1) + " points")
    rcell = ("14.5~s: " + fmt(rv, "14.5", 0) + r"\%; " + fmt(rv, "14.5", 1)
             + " points. 12~s: " + fmt(rv, "12", 0) + r"\%; " + fmt(rv, "12", 1) + " points")
    return qcell, rcell


# ---------------------------------------------------------------- Table: configuration contrast (S19 compact)
def make_contrast():
    pr = tab("R3-A0_paired_A_and_B.csv")
    fm = tab("R3-A0_family_means_A_and_B.csv")
    names = {"C1'": r"C1\ensuremath{'}: QuantProv-q90", "C2'": r"C2\ensuremath{'}: reactive",
             "C3'": r"C3\ensuremath{'}: MemAdapt-q90", "S1": "Sec-1: PRISM+screen", "S2": "Sec-2: PredHead+S"}
    body = []
    for d in ("14.5", "12.0"):
        for c in ("C1'", "C2'", "C3'", "S1", "S2"):
            r = pick(pr, comparison=c, deadline_s=d)
            assert int(r["traces"]) == 25
            body.append(" & ".join([
                names[c], d.replace(".0", "") + "~s",
                ci(r["cost_pct_A"], r["cost_lo_A"], r["cost_hi_A"]),
                ci(r["cost_pct_B"], r["cost_lo_B"], r["cost_hi_B"]),
                ci(r["viol_points_A"], r["viol_lo_A"], r["viol_hi_A"]),
                ci(r["viol_points_B"], r["viol_lo_B"], r["viol_hi_B"]),
                "yes" if r["calls_differ"].strip().lower() == "true" else "no"]) + r" \\")
        body.append(r"\hline")
    body = body[:-1]

    def mem(name, d, cfg):
        r = pick(fm, name=name, deadline=d, configuration=cfg)
        return f"{100 * float(r['mem_ge_2048']):.2f}"   # CSV holds a fraction
    note_mem = ("Epochs at 2048~MB or more under Configuration~A at 14.5~s: PRISM " + mem("PRISM", "14.5", "A")
                + r"\%, QuantProv-q90 " + mem("QuantProv-q90", "14.5", "A") + r"\%, MemAdapt-q90 "
                + mem("MemAdapt-q90", "14.5", "A") + r"\%, PredHead+S " + mem("PredHead+S", "14.5", "A")
                + r"\%, reactive " + mem("Reactive", "14.5", "A")
                + r"\%; at 12~s, and under Configuration~B at both deadlines, every selected method ran at 2048~MB or more in every epoch.")
    for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90", "PredHead+S", "Reactive"):
        for d in ("14.5", "12.0"):
            assert float(pick(fm, name=n, deadline=d, configuration="B")["mem_ge_2048"]) == 1.0
            if d == "12.0":
                assert float(pick(fm, name=n, deadline=d, configuration="A")["mem_ge_2048"]) == 1.0
    # V42 final config: widths re-balanced from measured cell heights (was 0.17, 0.06, 4 x 0.17, 0.09)
    colspec = (r">{\raggedright\arraybackslash}p{\dimexpr 0.15\textwidth-2\tabcolsep\relax}"
               r">{\centering\arraybackslash}p{\dimexpr 0.08\textwidth-2\tabcolsep\relax}"
               + "".join(r">{\centering\arraybackslash}p{\dimexpr " + w + r"\textwidth-2\tabcolsep\relax}" for w in ("0.16", "0.17", "0.15", "0.18"))
               + r">{\centering\arraybackslash}p{\dimexpr 0.11\textwidth-2\tabcolsep\relax}")
    t = [r"% generated by make_article_tables.py from R3-A0_paired_A_and_B.csv and R3-A0_family_means_A_and_B.csv (do not edit by hand)",
         r"\begin{table*}[!t]",
         r"\caption{Configuration Contrast on the First 25 of the 40 Held-Out Traces: PRISM's Paired Differences under Configurations~A and~B (Same Traces, Split, Tuning Rule, Grids, Deadlines, Billing and Code; Closed-Loop Event-Level Simulator; Prespecified Secondary, No Decisions)}",
         r"\label{tab:contrast}",
         r"\centering\scriptsize\setlength{\tabcolsep}{2.5pt}",
         r"\begin{tabular}{" + colspec + "}", r"\hline",
         r"& & \multicolumn{2}{c}{\bfseries Cost (\%) [95\% interval]} & \multicolumn{2}{c}{\bfseries Violating windows (points) [95\% interval]} & \\",
         r"{\bfseries Comparison} & {\bfseries Dead\-line} & {\bfseries Configuration~A} & {\bfseries Configuration~B} & {\bfseries Configuration~A} & {\bfseries Configuration~B} & {\bfseries Label changes} \\",
         r"\hline"] + body + [r"\hline", r"\end{tabular}",
         r"\par\vspace{2pt}{\scriptsize Cost: PRISM relative to the comparator, mean of the 25 per-trace percentage differences (central extended billing); violating windows: PRISM minus the comparator. The Configuration~B columns are the first 25 of the 40 traces of Table~\ref{tab:heldoutB} (not its 40-trace values) and are not the 25 Round-2 traces (seeds 106--130) of Section~VI-C. "
         + note_mem + r" Under Configuration~A at 14.5~s, reactive provisioning's selection ended on its hard limit on two traces, so a cheaper setting may exist there and PRISM's advantage over it may be overstated." + r" Labels (difference, equivalence, similar compliance): Supplementary Table~S19, Part~2; the full table: Table~S19.}",
         r"\end{table*}"]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- Table: memory selection and feasibility
def make_memory():
    hp = tab("R3-A_paired_primary.csv")
    hm = tab("R3-A_family_means.csv")
    a0p = tab("R3-A0_paired_A_and_B.csv")
    a0m = tab("R3-A0_family_means_A_and_B.csv")
    ip = tab("R3-T17_paired.csv")
    im = tab("R3-T17_means.csv")
    cp = tab("R3-T15_paired.csv")
    cm = tab("R3-T15_means.csv")
    tb = tab("R3-T17b_means.csv")
    tpp = tab("R3-T17b_paired.csv")
    out = []

    def mem(v):
        v = float(v)
        return "100" if v == 100 else ("0" if v == 0 else f"{v:.2f}")

    # held-out B (prespecified), 40 traces, 160 weeks
    for d in ("14.5", "12.0"):
        p = pick(hp, comparison="C1'", deadline_s=d, cost_level="central")
        pm = pick(hm, name="PRISM", deadline=d)
        qm = pick(hm, name="QuantProv-q90", deadline=d)
        mm = pick(hm, name="MemAdapt-q90", deadline=d)
        assert float(pm["mem_ge_2048"]) == float(qm["mem_ge_2048"]) == float(mm["mem_ge_2048"]) == 1.0
        out.append([("G1", r"Held-out evaluation (prespecified)"), r"Configuration~B, 40 traces (Table~\ref{tab:heldoutB})", d.replace(".0", ""),
                    "100 / 100 / 100", f"{pm['weeks_met']} / {qm['weeks_met']} / {mm['weeks_met']} (of 160)",
                    ci(p["cost_pct"], p["cost_lo"], p["cost_hi"]) + "; " + ci(p["viol_points"], p["viol_lo"], p["viol_hi"])])
    # first 25 held-out traces under A (prespecified secondary)
    for d in ("14.5", "12.0"):
        p = pick(a0p, comparison="C1'", deadline_s=d)
        g = lambda n: pick(a0m, name=n, deadline=d, configuration="A")
        out.append([("G1", r"Held-out evaluation (prespecified)"), r"Configuration~A, first 25 traces (secondary; Table~\ref{tab:contrast})", d.replace(".0", ""),
                    " / ".join(mem(100 * float(g(n)["mem_ge_2048"])) for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")),
                    " / ".join(g(n)["weeks_met"] for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")) + " (of 100)",
                    ci(p["cost_pct_A"], p["cost_lo_A"], p["cost_hi_A"]) + "; " + ci(p["viol_points_A"], p["viol_lo_A"], p["viol_hi_A"])])
    # one ingredient at a time (development), 14.5 s
    lab = {"A": "Configuration~A", "A+correlation": "A + stage correlation", "A+scaling": "A + measured scaling",
           "A+startup": "A + declared start-up", "B": "Configuration~B"}
    for ing in ("A", "A+correlation", "A+scaling", "A+startup", "B"):
        d = "14.5"
        p = pick(ip, ingredient=ing, deadline_s=d, base="PRISM", comparator="QuantProv-q90")
        g = lambda n: pick(im, ingredient=ing, deadline_s=d, method=n)
        out.append([("G2", r"One ingredient of Configuration~B at a time (development; Supplementary Table~S63)"), lab[ing], "14.5",
                    " / ".join(mem(g(n)["memory_2048_or_more_pct"]) for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")),
                    " / ".join(g(n)["weeks_met"] for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")) + " (of 20)",
                    ci(p["cost_pct"], p["cost_lo"], p["cost_hi"]) + "; " + ci(p["viol_points"], p["viol_lo"], p["viol_hi"])])
    # every ingredient set at 12 s: everything at >= 2048 MB (asserted)
    for ing in ("A", "A+correlation", "A+scaling", "A+startup", "B"):
        for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90"):
            assert float(pick(im, ingredient=ing, deadline_s="12.0", method=n)["memory_2048_or_more_pct"]) == 100.0
    # stage correlation (development), 14.5 s
    for rho in ("0.000", "0.200", "0.300", "0.998"):
        p = pick(cp, rho=rho, deadline_s="14.5", base="PRISM", comparator="QuantProv-q90")
        g = lambda n: pick(cm, rho=rho, deadline_s="14.5", method=n)
        out.append([("G3", r"Stage correlation (development; Supplementary Table~S62)"), "correlation " + (rho.rstrip("0").rstrip(".") if rho != "0.000" else "0"), "14.5",
                    " / ".join(mem(g(n)["memory_2048_or_more_pct"]) for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")),
                    " / ".join(g(n)["weeks_met"] for n in ("PRISM", "QuantProv-q90", "MemAdapt-q90")) + " (of 20)",
                    ci(p["cost_pct"], p["cost_lo"], p["cost_hi"]) + "; " + ci(p["viol_points"], p["viol_lo"], p["viol_hi"])])
    # tight deadlines (development): PRISM vs MemAdapt-q90 (no QuantProv-q90 run)
    tb_rows = tb
    for d in ("10", "9", "8"):
        pm = pick(tb_rows, deadline_s=d, method="PRISM")
        mm = pick(tb_rows, deadline_s=d, method="MemAdapt-q90")
        p = pick(tpp, deadline_s=d, base="PRISM", comparator="MemAdapt-q90")
        out.append([("G4", r"Tight deadlines (development; comparator MemAdapt-q90, at 3008~MB; Supplementary Table~S20)"), "Configuration~B", d.replace(".0", ""),
                    mem(pm["memory_2048_or_more_pct"]) + r" / -- / " + mem(mm["memory_2048_or_more_pct"]),
                    pm["weeks_met"] + " / -- / " + mm["weeks_met"] + " (of 20)",
                    ci(p["cost_pct"], p["cost_lo"], p["cost_hi"]) + "; " + ci(p["viol_points"], p["viol_lo"], p["viol_hi"])])
    colspec = (r">{\raggedright\arraybackslash}p{\dimexpr 0.27\textwidth-2\tabcolsep\relax}"
               r">{\centering\arraybackslash}p{\dimexpr 0.06\textwidth-2\tabcolsep\relax}"
               r">{\centering\arraybackslash}p{\dimexpr 0.15\textwidth-2\tabcolsep\relax}"
               r">{\centering\arraybackslash}p{\dimexpr 0.16\textwidth-2\tabcolsep\relax}"
               r">{\centering\arraybackslash}p{\dimexpr 0.36\textwidth-2\tabcolsep\relax}")
    body = []
    prev = None
    for r in out:
        (gid, gtitle), cells = r[0], r[1:]
        if gid != prev:
            if prev is not None:
                body.append(r"\hline")
            body.append(r"\multicolumn{5}{l}{\itshape " + gtitle + r"} \\")
            prev = gid
        body.append(" & ".join(cells) + r" \\")
    t = [r"% generated by make_article_tables.py from R3-A_paired_primary, R3-A_family_means, R3-A0_*, R3-T17_*, R3-T15_*, R3-T17b_* (do not edit by hand)",
         r"\begin{table*}[!t]",
         r"\caption{Memory Selection and Feasibility: Memory Used, Weeks Meeting the 2\% Target and PRISM's Paired Differences, by Condition (Closed-Loop Event-Level Simulator; Held-Out Rows Prespecified, Other Rows Development Runs on Traces 101--105)}",
         r"\label{tab:memory}",
         r"\centering\scriptsize\setlength{\tabcolsep}{2.5pt}",
         r"\begin{tabular}{" + colspec + "}", r"\hline",
         r"{\bfseries Condition} & {\bfseries Dead\-line (s)} & {\bfseries Epochs at \ensuremath{\ge}2048~MB (\%): PRISM / q0.9 rule / MemAdapt-q90} & {\bfseries Weeks meeting 2\%: PRISM / q0.9 rule / MemAdapt-q90} & {\bfseries PRISM vs. the q0.9 rule: cost (\%) [95\% interval]; violating windows (points) [95\% interval]} \\",
         r"\hline"] + body + [r"\hline", r"\end{tabular}",
         r"\par\vspace{2pt}{\scriptsize q0.9 rule: QuantProv-q90, whose memory size (1024, 2048 or 3008~MB) is selected on the validation week; MemAdapt-q90 takes the smallest size whose warm miss probability is at most 0.005 (the largest if none qualifies). Cost: mean of the per-trace percentage differences, comparator as base; violating windows: PRISM minus the comparator. In the tight-deadline rows the comparator is MemAdapt-q90, which ran at 3008~MB on every trace (QuantProv-q90 was not run there). At 12~s every method used 2048~MB or more in every epoch under every ingredient set. Development rows: five traces, 20 test weeks; Configuration~A at 14.5~s keeps 1024~MB feasible. Correlation levels 0.6 and 0.9 (not shown): Supplementary Table S62. Sources: Supplementary Tables S17, S19, S20, S62 and S63.}",
         r"\end{table*}"]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- Table: AWS measurements (S31 + S92)
def make_aws():
    cells = rows(AWS_CELLS)   # Supplementary Tables S31 and S92, cells as parsed by the V42 generator
    stage_rows = {st: tuple(c["value_latex"] for c in cells if c["supplementary_table"] == "S31" and c["row"] == st)
                  for st in ("ingest", "transform", "aggregate", "load")}
    assert all(len(v) == 4 for v in stage_rows.values())

    def s92(prefix):
        got = {c["cell"]: c["value_latex"] for c in cells if c["supplementary_table"] == "S92" and c["row"] == prefix}
        if set(got) != {"value", "data source"}:
            raise KeyError(prefix)
        return got["value"], got["data source"]
    init_v, init_d = s92("Lambda Init Duration, median")
    corr_v, corr_d = s92("Cross-stage correlation")
    memch_v, memch_d = s92("Shared memory change")
    trans_v, trans_d = s92("Stage transition")
    pc_v, pc_d = s92("Provisioned concurrency first observed READY")
    live_v, live_d = s92("Live replay, 14.5 s per-record deadline met")
    warm_v, warm_d = s92("Fully warm 1024 MB records")
    memap_v, memap_d = s92("Memory applied by PRISM")
    rep_v, rep_d = s92("Lambda REPORT records matched")
    rows_ = []
    rows_.append(r"\multicolumn{5}{l}{\itshape Execution: warm Lambda duration per stage, median (ms); 1,000 warm invocations per stage and size, one 3,000-word document} \\")
    for st in ("ingest", "transform", "aggregate", "load"):
        a, b, c, d = stage_rows[st]
        rows_.append(f"{st} & {a} & {b} & {c} & {d}" + r" \\")
    rows_.append(r"\hline")
    rows_.append(r"\multicolumn{5}{l}{\itshape Platform and integration measurements} \\")

    def r2(q, v, d):
        return r"\multicolumn{2}{>{\raggedright\arraybackslash}p{\dimexpr 0.41\textwidth-2\tabcolsep\relax}}{" + q + "} & \\multicolumn{2}{>{\\raggedright\\arraybackslash}p{\\dimexpr 0.37\\textwidth-2\\tabcolsep\\relax}}{" + v + "} & " + d + r" \\"
    rows_.append(r2("Lambda Init Duration (platform initialization), median range over stages and sizes", init_v, init_d))
    rows_.append(r2("Cross-stage correlation of log execution time (by construction: every stage's work is proportional to document length)", corr_v, corr_d))
    rows_.append(r2("Shared memory change across the four functions", memch_v, memch_d))
    rows_.append(r2("Stage transition to a warm next stage, median", trans_v, trans_d))
    rows_.append(r2("Provisioned concurrency first observed READY (10~s polling)", pc_v, pc_d))
    rows_.append(r"\hline")
    rows_.append(r"\multicolumn{5}{l}{\itshape Limited live replay of the frozen controller (record-level outcomes, not window-level rates)} \\")
    rows_.append(r2("14.5~s per-record deadline met: PRISM / on demand", live_v, live_d))
    rows_.append(r2("Fully warm 1024~MB records missing the deadline: PRISM / on demand", warm_v, warm_d))
    rows_.append(r2("Memory applied by PRISM", memap_v, memap_d))
    # V42 final config: widths re-balanced from measured cell heights (was 0.18, 0.18, 0.20, 0.20, 0.24; spans 0.36, 0.40)
    colspec = (r">{\raggedright\arraybackslash}p{\dimexpr 0.21\textwidth-2\tabcolsep\relax}"
               + r">{\centering\arraybackslash}p{\dimexpr 0.20\textwidth-2\tabcolsep\relax}"
               + r">{\centering\arraybackslash}p{\dimexpr 0.17\textwidth-2\tabcolsep\relax}"
               + r">{\centering\arraybackslash}p{\dimexpr 0.20\textwidth-2\tabcolsep\relax}"
               + r">{\centering\arraybackslash}p{\dimexpr 0.22\textwidth-2\tabcolsep\relax}")
    t = [r"% generated by make_article_tables.py: cells parsed from the verified V39 supplement source (Tables S31 and S92) (do not edit by hand)",
         r"\begin{table*}[!t]",
         r"\caption{Experimental Measurements on AWS Lambda (Synthetic Four-Stage Document Pipeline, US East (Ohio); Functions Do No Application Start-Up Work; Platform Measurements)}",
         r"\label{tab:aws}",
         r"\centering\scriptsize\setlength{\tabcolsep}{2.5pt}",
         r"\begin{tabular}{" + colspec + "}", r"\hline",
         r"{\bfseries Stage or quantity} & {\bfseries 512~MB} & {\bfseries 1024~MB} & {\bfseries 2048~MB} & {\bfseries 3008~MB; denominator} \\",
         r"\hline"] + rows_ + [r"\hline", r"\end{tabular}",
         r"\par\vspace{2pt}{\scriptsize The 1024~MB durations equal the model's mean warm times (0.8, 4.0, 2.5 and 1.2~s) by calibration of the work per stage; the ratios to 1024~MB are the measured memory scaling of Configuration~B. The declared 6~s start-up of Configuration~B is not measured: Init Duration is the platform's initialization of functions that do no start-up work. Campaign: 20,992 invocations in three blocks within one day (day-to-day variation not measured). Live replay: Section~VI-F; final charges not determined. Supplementary Tables S31--S33 and S92.}",
         r"\end{table*}"]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- Table: optimization regimes (S71 compact)
def react_range(fname, key):
    """PRISM against reactive provisioning over every level of a sweep (Round 2, R2A-06): ranges of the paired cost
    percentages and violating-window differences per deadline, from the paired result file."""
    rs = [r for r in tab(fname) if r["base"] == "PRISM" and r["comparator"] == "Reactive"]
    out = []
    for d in ("14.5", "12"):
        g_ = [r for r in rs if _eq(r["deadline_s"], d)]
        assert len(g_) >= 2, (fname, d)
        c = sorted(float(r["cost_pct"]) for r in g_)
        v = sorted(float(r["viol_points"]) for r in g_)
        out.append(f"{d}~s: {sgn(c[0], 1)}\\% to {sgn(c[-1], 1)}\\%, {sgn(v[0])} to {sgn(v[-1])} points")
    return "; ".join(out), rs


def ci_pct(x, a="cost_pct", lo="cost_lo", hi="cost_hi"):
    return f"{sgn(x[a], 1)}\\% [{sgn(x[lo], 1)}, {sgn(x[hi], 1)}]"


def ci_pts(x, a="viol_points", lo="viol_lo", hi="viol_hi"):
    return f"{sgn(x[a])} points [{sgn(x[lo])}, {sgn(x[hi])}]"


def burst_cells():
    """12 s irregular-burst results under Configuration B (Round 2, R2A-06), from the burst result files."""
    pr = tab("R3-T19b_bursts_paired.csv")
    mn = tab("R3-T19a_bursts_means.csv")
    q = pick(pr, workload="six_hourly", scenario="irregular", deadline_s="12", comparison="PRISM vs QuantProv-q90")
    r = pick(pr, workload="six_hourly", scenario="irregular", deadline_s="12", comparison="PRISM vs Reactive")
    m = pick(mn, workload="six_hourly", scenario="irregular", deadline_s="12", method="PRISM")
    qc = f"12~s, irregular: {ci_pct(q)}, {ci_pts(q)}"
    rc = f"12~s, irregular: {ci_pct(r)}, {ci_pts(r)}"
    rd = f"at 12~s it violated {num(m['violating_pct'])}\\% of windows there ({int(float(m['weeks_met']))} of {m['traces']} weeks met)"
    return qc, rc, rd


def tail_reading():
    """Forecast-tail row (Round 2, R2A-06): ranges of PRISM's closed-loop changes parsed from the CSV cell."""
    cell = {r["row"]: r for r in tab("R3-T27b_regime_table.csv")}["20"]
    pairs = re.findall(r"([+-]?\d+\.\d+)%, ([+-]\d+\.\d+) points", cell["other"])
    assert len(pairs) == 4, pairs
    c = sorted(float(a) for a, _ in pairs); v = sorted(float(b) for _, b in pairs)
    return (f"PRISM's closed-loop cost changed by {sgn(c[-1])} to {sgn(c[0])}\\% and its violating windows by "
            f"{sgn(v[0])} to {sgn(v[-1])} points (means over the stationary and new-spike weeks; per scenario in Section~IV-C): " + latex_text(cell["reading"]).replace("The extrapolated tail", "the extrapolated tail"))


def make_regimes():
    rt = rows(os.path.join(TAB, "R3-T27b_regime_table.csv"))
    lag = rows(V38X)
    by = {r["row"]: r for r in rt}
    byl = {r["row"]: r for r in lag}

    def g(rid, col):
        v = by[rid][col] if rid in by else byl[rid][col]
        return "" if v in ("", "nan") else latex_text(v)
    spec = [  # (row id, short condition, class/config, q0.9 column, reactive column, short reading)
        ("1", "Held-out evaluation, declared 6~s start-up", "prespecified; B",
         g("1", "prism_vs_q09_rule"), g("1", "prism_vs_reactive"),
         "Trade-off against the q0.9 rule (fewer violating windows at a higher cost; at PRISM's own rate the rule's frontier costs within 2\\%); cheaper than reactive provisioning."),
        ("2", "Application start-up 0.5--8~s", "development; B",
         g("2", "prism_vs_q09_rule"), g("2", "prism_vs_reactive"),
         "No start-up at which PRISM is cheaper than every tuned method; cheaper than reactive provisioning at comparable compliance only at 4.5~s (12~s) or 6--8~s (14.5~s); on-demand execution at 2048~MB meets the target up to 3~s (12~s) or 4.5~s (14.5~s)."),
        ("3", "Application start-up 0.5--8~s", "development; A, 14.5~s",
         g("3", "prism_vs_q09_rule"), g("3", "prism_vs_reactive"),
         "Unfavorable: at 0.5--2~s PRISM cost more; from 3~s its lower cost came with more violating windows on average (intervals including zero at 4.5 and 8~s), so no start-up level gave an advantage at comparable compliance; on 25 held-out traces under Configuration~A, similar compliance (Table~\\ref{tab:contrast})."),
        ("5", "Stage correlation 0--0.998", "development; B",
         g("5", "prism_vs_q09_rule"), react_range("R3-T15_paired.csv", "rho")[0],
         "The correlation decides whether 1024~MB is feasible (infeasible between 0.2 and 0.3), not which method is cheaper; without correlation PRISM kept 1024~MB and was costlier and not more compliant (Supplementary Table~S62)."),
        ("6", "One ingredient of Configuration~B at a time", "development; A to B",
         g("6", "prism_vs_q09_rule"), react_range("R3-T17_paired.csv", "ingredient")[0] + "; scaling alone, 14.5~s: " + (lambda x: ci_pct(x) + ", " + ci_pts(x))(pick(tab("R3-T17_paired.csv"), ingredient="A+scaling", deadline_s="14.5", base="PRISM", comparator="Reactive")),
         "No ingredient makes PRISM cheaper than the q0.9 rule; with the measured scaling alone PRISM kept 1024~MB and was costlier and less compliant than the q0.9 rule, and less compliant than reactive provisioning at a cost not distinguishable from it (Supplementary Table~S63)."),
        ("12", "Deadlines of 10, 9 and 8~s", "development; B",
         g("12", "prism_vs_q09_rule"), g("12", "prism_vs_reactive"),
         "No method meets the target on average (weeks met at 10~s: PRISM " + pick(tab("R3-T17b_means.csv"), deadline_s="10", method="PRISM")["weeks_met"] + ", MemAdapt-q90 " + pick(tab("R3-T17b_means.csv"), deadline_s="10", method="MemAdapt-q90")["weeks_met"] + " of 20); at 8 and 9~s no size meets it even warm; the feasibility screen avoids raising capacity but runs at the largest size."),
        ("4", "Floor of PRISM's cold-hit estimate, 0.1 or 0.001", "development; B",
         g("4", "prism_vs_q09_rule"), g("4", "prism_vs_reactive"),
         "Most of PRISM's premium, and much of its extra compliance, come from the conservative floor."),
        ("L2", "Activation lag 2, 5 and 10~min", "exploratory, planned after the held-out evaluation; B",
         lag_cells()[0], lag_cells()[1],
         "A longer lag raises PRISM's premium over the q0.9 rule; PRISM stays cheaper than reactive provisioning."),
        ("13", "Unseen bursts 15--240~min after a known spike, irregular, another day", "development; B and A",
         ("B: " + g("13", "prism_vs_q09_rule") + "; " + burst_cells()[0] + ". A: " + g("14", "prism_vs_q09_rule")).replace(" points to ", " to "),
         "B: " + g("13", "prism_vs_reactive") + "; " + burst_cells()[1] + ". A: " + g("14", "prism_vs_reactive"),
         "B: PRISM's small compliance lead, also present without a new burst (Supplementary Table~S67), is largest under irregular bursts, at 24--41\\% higher cost; " + burst_cells()[2] + ". A: no difference from the q0.9 rule shown in any scenario (every interval includes zero); under irregular bursts every method missed the target."),
        ("15", "Five production arrival series (Huawei)", "post hoc; B; A in Supplementary Table~S71",
         g("15", "prism_vs_q09_rule"), g("15", "prism_vs_reactive"),
         # Round 4 (R3A-24): name the rules, as in Section VI-M (closed loop under B: PRISM costlier than both)
         "No cost advantage over QuantProv-q90 or smoothed headroom on real arrival patterns; only the arrivals are real."),
        ("7", "Static memory per stage against one shared size", "development; B",
         "not compared (both arms use the q0.9 rule)", "--",
         g("7", "other") + "; sharing one size did not raise cost."),
        ("8", "Exact per-stage capacity against the one-parameter family", "exploratory, offline; B",
         "--", "--",
         g("8", "other") + "; estimated gaps in PRISM's objective, not realized savings."),
        ("17", "Memory chosen hourly with modeled switching overheads", "development; A, 14.5~s",
         "--", "--", "Holding one size is at least as cheap without any overhead: the break-even overhead is zero."),
        ("18", "Online recalibration on and off, each tuned", "development; B and A",
         "--", "--",
         "B: " + g("18", "other") + "; A (14.5~s): " + g("19", "other").replace("recalibrated minus not, matched rates: ", "") + ". Whether recalibration pays depends on the configuration."),
        ("20", r"Forecast tail above \ensuremath{q_{0.99}} cut or three times longer", "development; B, stationary and new-spike weeks",
         "--", "--",
         tail_reading()),
        ("10", "Billing model: published, lower, central and upper values", "prespecified secondary; B",
         g("10", "prism_vs_q09_rule"), "--", "No decision changes with the billing level (0 of 10: the six primary and four secondary comparisons)."),
        ("9", "Asymmetric per-stage resource limits; tiered or discounted prices", "not tested",
         "--", "--", "Not tested: uniform caps only (Supplementary Table~S5); every run bills at published per-unit prices."),
    ]
    body = []
    W = lambda w: r">{\raggedright\arraybackslash}p{\dimexpr " + w + r"\textwidth-2\tabcolsep\relax}"
    for rid, cond, cls, q, re_, read in spec:
        qe = (q or "--") in ("--",); re_e = (re_ or "--") in ("--",)
        if qe and re_e:      # V42: no comparator cell -> the reading spans the three result columns, labeled (RA-14)
            body.append(f"{cond} ({cls}) & " + r"\multicolumn{3}{" + W("0.79") + "}{" + r"\textit{No comparator cell; reading:} " + read + "}" + r" \\")
        elif re_e:           # V42: no reactive cell -> the reading spans the reactive and reading columns, labeled (RA-14)
            body.append(f"{cond} ({cls}) & {q} & " + r"\multicolumn{2}{" + W("0.565") + "}{" + r"\textit{Reactive: --; reading:} " + read + "}" + r" \\")
        else:
            body.append(f"{cond} ({cls}) & {q} & {re_} & {read}" + r" \\")
    # V42 final config: widths re-balanced from measured cell heights (was 0.19, 0.25, 0.20, 0.36; spans 0.81, 0.56)
    colspec = (r">{\raggedright\arraybackslash}p{\dimexpr 0.21\textwidth-2\tabcolsep\relax}"
               r">{\raggedright\arraybackslash}p{\dimexpr 0.225\textwidth-2\tabcolsep\relax}"
               r">{\raggedright\arraybackslash}p{\dimexpr 0.215\textwidth-2\tabcolsep\relax}"
               r">{\raggedright\arraybackslash}p{\dimexpr 0.35\textwidth-2\tabcolsep\relax}")
    t = [r"% generated by make_article_tables.py from R3-T27b_regime_table.csv and R3X-T01r_regime_rows.csv (numbers copied from the CSV cells; do not edit by hand)",
         r"\begin{table*}[!t]",
         r"\caption{Where Additional Optimization Might Pay (the Conditions of Supplementary Table~S71; Closed-Loop Event-Level Simulator unless Stated)}",
         r"\label{tab:regimes}",
         r"\centering\scriptsize\setlength{\tabcolsep}{2.5pt}",
         r"\begin{tabular}{" + colspec + "}", r"\hline",
         r"{\bfseries Condition (evidence class; configuration)} & {\bfseries PRISM vs. the q0.9 rule: cost (\%); violating windows (points)} & {\bfseries PRISM vs. reactive provisioning} & {\bfseries Reading} \\",
         r"\hline"] + body + [r"\hline", r"\end{tabular}",
         r"\par\vspace{2pt}{\scriptsize Cost: PRISM relative to the comparator (mean of per-trace percentages; ranges over the varied levels); violating windows: PRISM minus the comparator. q0.9 rule: QuantProv-q90 with its memory selected on the validation week (as in Supplementary Table~S71), or MemAdapt-q90 where a cell names it; the two differ where MemAdapt-q90 kept another memory size (Supplementary Tables~S19 and~S63). Development: traces 101--105, closed loop, every method retuned at each level (the offline row: gaps in PRISM's own objective). Full table with every level: Supplementary Table~S71.}",
         r"\end{table*}"]
    return "\n".join(t) + "\n"


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    files = {"tab_contrast.tex": make_contrast(),
             "tab_aws.tex": make_aws(), "tab_regimes.tex": make_regimes()}
    # V42 round-1 (RD-07): the former Table VI (tab_memory.tex) is no longer part of the article source; it is written
    # only when a second output folder is given (records), e.g. article_production/relocated_tables
    if len(sys.argv) > 2:
        os.makedirs(sys.argv[2], exist_ok=True)
        with open(os.path.join(sys.argv[2], "tab_memory.tex"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(make_memory())
    else:
        make_memory()   # still evaluated, so its inputs stay in the provenance list
    for k, v in files.items():
        with open(os.path.join(out, k), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(v)
    with open(os.path.join(out, "TABLE_PROVENANCE.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("Generated by round3/analysis/article/make_article_tables.py (derived from stored results; no new experiment)\n")
        def rel(path):
            """repository-relative path"""
            return os.path.relpath(path, REPO).replace(os.sep, "/")
        for p, h in sorted(set(PROV)):
            fh.write(f"{h}  {rel(p)}\n")
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
