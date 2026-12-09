#!/usr/bin/env python3
"""Recompute the published AWS aggregates from the sanitized CSV files only (R2-Maj-04, R2-Min-02, R2-Maj-26).
  python aws_sanitized_verify.py <csv dir> <out dir>
Writes R3-T01_live_replay_intervals.csv, R3-T02_aws_verification.csv and a JSON with every number. Each verification row
gives the value printed in the submitted paper and the value recomputed here. The paired test is a descriptive
diagnostic: the two arms replayed the same documents one after the other, not at random, and records of one replay are
not independent in time."""
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd
from scipy import optimize, stats

D, OUT = sys.argv[1:3]
os.makedirs(OUT, exist_ok=True)
R = pd.read_csv(os.path.join(D, "replay_records.csv"))
S = pd.read_csv(os.path.join(D, "replay_stages.csv"))
C = pd.read_csv(os.path.join(D, "calibration_invocations.csv"))
ST = ["ingest", "transform", "aggregate", "load"]


def cp(k, n, a=0.05):
    return (0.0 if k == 0 else float(stats.beta.ppf(a / 2, k, n - k + 1)), 1.0 if k == n else float(stats.beta.ppf(1 - a / 2, k + 1, n - k)))


def tango(b, c, n, a=0.05):
    """Tango score interval for the difference of paired proportions (b - c) / n."""
    z = stats.norm.ppf(1 - a / 2)

    def f(d):
        A, B, E = 2 * n, -b - c + (2 * n - b + c) * d, -c * d * (1 - d)
        q = (np.sqrt(max(B * B - 4 * A * E, 0)) - B) / (2 * A)
        v = n * (2 * q + d * (1 - d))
        return (b - c - n * d) / np.sqrt(v) if v > 0 else np.inf * np.sign(b - c - n * d)
    return tuple(optimize.brentq(lambda d: f(d) - s * z, *iv) for s, iv in ((1, (-0.5, (b - c) / n)), (-1, ((b - c) / n, 0.5))))


res, ver = {}, []
half_up = lambda v, q="0.1": f"{Decimal(str(round(float(v), 6))).quantize(Decimal(q), ROUND_HALF_UP):,}"  # noqa: E731  (tables round ties up)


def check(item, where, printed, value, fmt="{:.2f}"):
    got = fmt.format(value) if not isinstance(value, str) else value
    ver.append(dict(item=item, submitted_location=where, printed=printed, recomputed=got, agrees=got == printed))


# ---- live replay: attainment, pairing, warm misses ----
arms, rows = {"PRISM": None, "on-demand": None}, []
for a in arms:
    x = R[R.arm == a]
    k, n = int(x.met_14_5_s.sum()), len(x)
    lo, hi = cp(k, n)
    w = x[x.cold_stages == 0]
    m, nw = int((w.met_14_5_s == 0).sum()), len(w)
    wlo, whi = cp(m, nw)
    arms[a] = dict(met=k, records=n, attainment_pct=100 * k / n, ci_pct=(100 * lo, 100 * hi), warm_records=nw, warm_missed=m,
                   warm_miss_pct=100 * m / nw, warm_ci_pct=(100 * wlo, 100 * whi))
    rows.append(dict(arm=a, records=n, met_14_5_s=k, attainment_pct=round(100 * k / n, 2), ci95_lo_pct=round(100 * lo, 2),
                     ci95_hi_pct=round(100 * hi, 2), fully_warm_records=nw, fully_warm_missed=m, warm_miss_pct=round(100 * m / nw, 2),
                     warm_ci95_lo_pct=round(100 * wlo, 2), warm_ci95_hi_pct=round(100 * whi, 2)))
P = R.pivot(index="record", columns="arm", values="met_14_5_s")
same_docs = R.pivot(index="record", columns="arm", values="document_words")
assert (same_docs["PRISM"] == same_docs["on-demand"]).all() and len(P) == 323
both, only_prism_missed = int(((P.PRISM == 1) & (P["on-demand"] == 1)).sum()), int(((P.PRISM == 0) & (P["on-demand"] == 1)).sum())
only_od_missed, neither = int(((P.PRISM == 1) & (P["on-demand"] == 0)).sum()), int(((P.PRISM == 0) & (P["on-demand"] == 0)).sum())
b, c = only_od_missed, only_prism_missed
p = float(stats.binomtest(min(b, c), b + c, 0.5).pvalue) if b + c else 1.0
d_lo, d_hi = tango(b, c, len(P))
res["paired"] = dict(met_in_both=both, missed_only_under_prism=only_prism_missed, missed_only_on_demand=only_od_missed, missed_in_both=neither,
                     discordant=b + c, mcnemar_exact_p=p, difference_points=100 * (b - c) / len(P), tango_ci_points=(100 * d_lo, 100 * d_hi))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "R3-T01_live_replay_intervals.csv"), index=False, lineterminator="\n")
check("PRISM records meeting 14.5 s", "Table VII", "313", str(arms["PRISM"]["met"]))
check("on-demand records meeting 14.5 s", "Table VII", "314", str(arms["on-demand"]["met"]))
check("paired: both / only PRISM missed / both missed", "Table S17", "313 / 1 / 9", f"{both} / {only_prism_missed} / {neither}")
for a, v in (("PRISM", "2.88% (1.32-5.39)"), ("on-demand", "2.55% (1.11-4.96)")):
    q = arms[a]
    check(f"fully warm misses, {a}", "Table VII", v, f"{q['warm_miss_pct']:.2f}% ({q['warm_ci_pct'][0]:.2f}-{q['warm_ci_pct'][1]:.2f})")
miss = R[(R.cold_stages == 0) & (R.met_14_5_s == 0)].document_words
check("document size of fully warm misses (words)", "Section S29", "4,976-7,120", f"{miss.min():,}-{miss.max():,}")
pc = S[(S.arm == "PRISM")].groupby("stage").init_type.apply(lambda x: int((x == "provisioned-concurrency").sum()))
check("PRISM executions on provisioned environments, per stage", "Table S17", "291 / 288 / 259 / 274", " / ".join(str(pc[s]) for s in ST))
check("billed GB-s of the replay", "Table S18", "5,560.3", f"{(S.billed_duration_ms / 1000 * S.memory_mb / 1024).sum():,.1f}")
# ---- cross-stage correlation of log execution time (fully warm records) ----
for a in ("on-demand", "PRISM"):
    warm = set(R[(R.arm == a) & (R.cold_stages == 0)].record)
    H = np.log(S[(S.arm == a) & S.record.isin(warm)].pivot(index="record", columns="stage", values="handler_s")[ST].to_numpy())
    cc = np.corrcoef(H.T)[np.triu_indices(4, 1)]
    rng = np.random.default_rng(20261209)
    bs = [np.corrcoef(H[i].T)[np.triu_indices(4, 1)].mean() for i in (rng.integers(0, len(H), len(H)) for _ in range(4000))]
    res[f"correlation_{a}"] = dict(mean_pairwise=float(cc.mean()), pairs=cc.round(4).tolist(), ci95=np.quantile(bs, [0.025, 0.975]).tolist(), n=len(H))
check("cross-stage correlation in the replay", "Table VII", "0.996", res["correlation_on-demand"]["mean_pairwise"], "{:.3f}")
# ---- drift between the sequential arms: same document, warm in both, execution time ratio PRISM / on-demand ----
drift = {}
W = S[S.first_call_in_environment == 0].pivot_table(index=["record", "stage"], columns="arm", values="handler_s").dropna()
for s in ST:
    q = np.log(W.xs(s, level="stage")["PRISM"] / W.xs(s, level="stage")["on-demand"])
    drift[s] = dict(pairs=len(q), median_pct=float(100 * (np.exp(np.median(q)) - 1)), p05_p95_pct=[float(100 * (np.exp(v) - 1)) for v in np.quantile(q, [0.05, 0.95])])
res["arm_to_arm_execution_time"] = drift
e = R.pivot(index="record", columns="arm", values="end_to_end_s")
dd = e["PRISM"] - e["on-demand"]
res["paired_end_to_end_s"] = dict(median=float(dd.median()), p05_p95=dd.quantile([0.05, 0.95]).tolist())
# ---- calibration campaign ----
warm = C[(C.first_call_in_environment == 0)]
med = warm.groupby(["stage", "memory_mb"]).duration_ms.median().unstack()
S16 = {"ingest": ("1,624.3", "800.9", "463.0", "462.9"), "transform": ("8,038.9", "3,993.6", "2,291.6", "2,286.8"),
       "aggregate": ("5,092.5", "2,529.5", "1,451.3", "1,451.1"), "load": ("2,453.3", "1,205.4", "689.0", "688.4")}
for s in ST:
    check(f"warm duration medians, {s} (ms)", "Table S16", " / ".join(S16[s]), " / ".join(half_up(med.loc[s, m]) for m in (512, 1024, 2048, 3008)))
cold = C[C.init_duration_ms.notna()]
im = cold.groupby(["stage", "memory_mb"]).init_duration_ms.median()
check("Init Duration medians over stages and sizes (ms)", "Table VII", "113.7-116.0", f"{im.min():.1f}-{im.max():.1f}")
check("forced cold starts", "Table VII", "4,992", f"{len(cold):,}")
check("calibration invocations", "Section S14", "20,992", f"{len(C):,}")
check("billed GB-s of the calibration", "Table S18", "55,234.5", f"{(C.billed_duration_ms / 1000 * C.memory_mb / 1024).sum():,.1f}")
fit = warm[warm.split == "fit"].groupby(["stage", "memory_mb"]).duration_ms.median().unstack()
fac = {s: {m: round(float(fit.loc[s, m] / fit.loc[s, 1024]), 6) for m in (512, 1024, 2048, 3008)} for s in ST}
res["exec_factor_recomputed"] = fac
fj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "prism-repro/docs/revision/calibration_20261124/exec_factor_measured.json")))
stored = {s: {int(m): f[i] for m, f in fj["exec_factor_measured"]} for i, s in enumerate(ST)}
check("execution factors used by Configuration B (largest absolute difference)", "exec_factor_measured.json", "0.000000",
      max(abs(stored[s][m] - fac[s][m]) for s in ST for m in fac[s]), "{:.6f}")
V = pd.DataFrame(ver)
V.to_csv(os.path.join(OUT, "R3-T02_aws_verification.csv"), index=False, lineterminator="\n")
res["arms"] = arms
json.dump(res, open(os.path.join(OUT, "aws_verification.json"), "w", newline="\n"), indent=1)
print(V.to_string(index=False))
print(json.dumps({k: res[k] for k in ("paired", "arms", "arm_to_arm_execution_time", "paired_end_to_end_s", "correlation_on-demand", "correlation_PRISM")}, indent=1))
