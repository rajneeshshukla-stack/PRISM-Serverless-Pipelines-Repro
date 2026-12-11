# Configuration contrast: the same comparisons under Configuration A on the first 25 held-out traces (R2-Maj-01)

**Status:** prespecified secondary analysis (PROTOCOL_v3, section 9), run once and independently recomputed. Estimates and 95% t intervals over traces; no decisions.
**Evaluator and evidence class:** closed-loop event-level simulator; synthetic traces; prespecified, held out (traces made after the freeze).

## Run and analysis
- **Run:** `03_runs/confirmatory_A` — plan `round3/plans/confirmatory_A.json` (SHA-256 33db6d57…), code 8cd3c339…, commit 460e662 (tag protocol-v3-frozen); the first 25 seeds of
  `seeds_v3.json`, the same split, rules, grids, deadlines, billing and code as `confirmatory_B`; Configuration A; no frontier runs. The plans differ only in configuration, role,
  frontier and per-epoch detail.
- **Order:** validation complete 16:14:04Z; selection lock 45a0498a8786ee44… committed in 360c77c before any test week; test stage 16:14:52-17:21:55Z with `--lock`.
  100 of 100 test weeks, 0 failures, no exclusion, no memory-guard action. Forecast files byte-identical to B's for the same seeds (50 of 50 files).
- **Outputs:** `03_runs/SHA256SUMS_confirmatory_A.txt` (332 files). **Analysis:** `configuration_contrast.py <B> <A>` from the pinned worktree, once
  (`04_results/logs/R3-A0_configuration_contrast.log`) -> `R3-A0_paired_A_and_B.csv`, `R3-A0_family_means_A_and_B.csv`.
- **Verification:** `round3/analysis/verify_contrast.py` (commit 8a48ef4; written after the contrast; imports nothing from the analysis code): 276 numbers, largest relative
  difference 4.33e-06; 50 labels, none differ (`R3-A0_verify_contrast.log`).

## PRISM's paired differences on the same 25 traces
Cost: mean of per-trace percentage differences (PRISM vs comparator), central extended billing; violating windows: percentage points; B − A: per-trace change.

| Comparison | Deadline | Cost, A (%) | Cost, B (%) | Cost, B − A (points) | Violating windows, A (points) | Violating windows, B (points) | Violating windows, B − A | Labels differ |
|---|---|---|---|---|---|---|---|---|
| C1' vs QuantProv-q90 | 14.5 s | +6.29 [+4.00, +8.58] | +26.05 [+24.08, +28.02] | +19.76 [+17.31, +22.21] | -0.71 [-0.94, -0.49] | -0.89 [-1.00, -0.78] | -0.18 [-0.40, +0.04] | no |
| C2' vs Reactive | 14.5 s | -26.76 [-28.76, -24.76] | -25.89 [-27.77, -24.02] | +0.87 [-1.30, +3.04] | +0.09 [-0.30, +0.47] | -1.52 [-1.81, -1.23] | -1.60 [-1.93, -1.28] | yes |
| C3' vs MemAdapt-q90 | 14.5 s | -0.67 [-2.59, +1.26] | +26.05 [+24.08, +28.02] | +26.72 [+23.86, +29.57] | -0.06 [-0.21, +0.10] | -0.89 [-1.00, -0.78] | -0.83 [-1.02, -0.65] | yes |
| S1 vs PRISM+screen | 14.5 s | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | no |
| S2 vs PredHead+S | 14.5 s | +9.52 [+7.00, +12.05] | +26.71 [+24.68, +28.73] | +17.18 [+14.58, +19.79] | -0.93 [-1.24, -0.62] | -0.86 [-0.96, -0.75] | +0.07 [-0.21, +0.36] | no |
| C1' vs QuantProv-q90 | 12 s | +17.76 [+14.51, +21.01] | +10.87 [+7.48, +14.26] | -6.89 [-11.02, -2.76] | -1.53 [-1.95, -1.11] | -1.45 [-1.91, -1.00] | +0.08 [-0.47, +0.62] | no |
| C2' vs Reactive | 12 s | -21.79 [-23.95, -19.63] | -35.06 [-36.33, -33.78] | -13.27 [-14.65, -11.88] | -0.68 [-0.92, -0.44] | -0.21 [-0.56, +0.14] | +0.47 [+0.19, +0.75] | yes |
| C3' vs MemAdapt-q90 | 12 s | +16.91 [+13.55, +20.27] | +10.87 [+7.48, +14.26] | -6.04 [-10.05, -2.04] | -1.28 [-1.68, -0.88] | -1.45 [-1.91, -1.00] | -0.17 [-0.64, +0.30] | no |
| S1 vs PRISM+screen | 12 s | +16.21 [+11.98, +20.43] | +0.00 [+0.00, +0.00] | -16.21 [-20.43, -11.98] | -1.32 [-1.69, -0.94] | +0.00 [+0.00, +0.00] | +1.32 [+0.94, +1.69] | yes |
| S2 vs PredHead+S | 12 s | +28.17 [+24.76, +31.58] | +17.15 [+13.98, +20.32] | -11.02 [-14.13, -7.92] | -2.71 [-3.20, -2.21] | -2.19 [-2.67, -1.72] | +0.51 [-0.07, +1.09] | no |

Labels (95% interval against 0 and the 2% / 0.5-point margins):

| Comparison | Deadline | A: cost / violating windows | B: cost / violating windows |
|---|---|---|---|
| C1' | 14.5 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| C2' | 14.5 s | PRISM cheaper; equivalence not shown / no difference shown; similar compliance | PRISM cheaper; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| C3' | 14.5 s | no difference shown; equivalence not shown / no difference shown; similar compliance | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| S1 | 14.5 s | no difference shown; equivalent within 2% / no difference shown; similar compliance | no difference shown; equivalent within 2% / no difference shown; similar compliance |
| S2 | 14.5 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| C1' | 12 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| C2' | 12 s | PRISM cheaper; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM cheaper; equivalence not shown / no difference shown; similar compliance not shown |
| C3' | 12 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |
| S1 | 12 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | no difference shown; equivalent within 2% / no difference shown; similar compliance |
| S2 | 12 s | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown | PRISM costlier; equivalence not shown / PRISM violates fewer; similar compliance not shown |

| Family (selected) | Deadline | A: cost | A: violating windows (%) | A: weeks meeting 2% | A: share of epochs ≥ 2048 MB | B: cost | B: violating windows (%) | B: weeks meeting 2% | B: share ≥ 2048 MB |
|---|---|---|---|---|---|---|---|---|---|
| PRISM | 14.5 s | 1492.3 | 1.708 | 73/100 | 0.026 | 1374.6 | 0.499 | 100/100 | 1.000 |
| PRISM+screen | 14.5 s | 1492.3 | 1.708 | 73/100 | 0.026 | 1374.6 | 0.499 | 100/100 | 1.000 |
| QuantProv-q90 | 14.5 s | 1403.9 | 2.420 | 49/100 | 0.640 | 1090.4 | 1.388 | 79/100 | 1.000 |
| MemAdapt-q90 | 14.5 s | 1505.7 | 1.763 | 71/100 | 0.000 | 1090.4 | 1.388 | 79/100 | 1.000 |
| PredHead+S | 14.5 s | 1363.3 | 2.637 | 41/100 | 0.520 | 1084.8 | 1.354 | 80/100 | 1.000 |
| Reactive | 14.5 s | 2038.1 | 1.622 | 73/100 | 0.080 | 1859.1 | 2.016 | 57/100 | 1.000 |
| PRISM | 12 s | 2169.2 | 0.994 | 95/100 | 1.000 | 1374.8 | 1.771 | 64/100 | 1.000 |
| PRISM+screen | 12 s | 1884.5 | 2.310 | 57/100 | 1.000 | 1374.8 | 1.771 | 64/100 | 1.000 |
| QuantProv-q90 | 12 s | 1848.1 | 2.521 | 51/100 | 1.000 | 1246.9 | 3.222 | 45/100 | 1.000 |
| MemAdapt-q90 | 12 s | 1863.0 | 2.277 | 55/100 | 1.000 | 1246.9 | 3.222 | 45/100 | 1.000 |
| PredHead+S | 12 s | 1696.6 | 3.699 | 31/100 | 1.000 | 1178.6 | 3.966 | 37/100 | 1.000 |
| Reactive | 12 s | 2773.7 | 1.671 | 68/100 | 1.000 | 2118.1 | 1.981 | 52/100 | 1.000 |

Cost is USD per week (mean over four test weeks and 25 traces); "weeks meeting 2%" counts test weeks at or below the 2% violating-window target.

## What the contrast shows
1. **Same labels under both configurations:** C1′ — PRISM costlier than QuantProv-q90 with fewer violating windows at both deadlines (a trade-off under A as under B); C2′ cost —
   PRISM cheaper than reactive provisioning; S2 — PRISM costlier than PredHead+S with fewer violating windows; C3′ at 12 s.
2. **Labels that depend on the configuration:** C3′ at 14.5 s — under A, MemAdapt-q90 ran at 1024 MB on all 25 traces and was not distinguishable from PRISM in cost
   (−0.67% [−2.59, +1.26]; equivalence not shown) at similar compliance (−0.06 points [−0.21, +0.10]); under B it chose QuantProv-q90's settings on all 25 traces. C2′ compliance —
   similar under A at 14.5 s, fewer violating windows for PRISM under B; fewer for PRISM under A at 12 s, no difference shown under B. S1 at 12 s — under A the screen changed
   PRISM's selected ε on 24 of 25 traces (PRISM +16.21% [11.98, 20.43] with 1.32 points fewer violating windows than PRISM+screen); under B the two were identical.
3. **Sizes depend on the configuration:** at 14.5 s, PRISM's cost gap to the q0.9 rules and PredHead+S is 17-27 points larger under B; at 12 s it is 6-11 points smaller, and
   its saving against reactive provisioning is 13.27 points larger [11.88, 14.65].
4. **Relation to the Round-2 comparison C1** (Configuration A, traces 106-130, QuantProv-q90 fixed at 1024 MB, cold-started offsets): +0.16% [−1.59, +1.91] at central billing
   (`R3-T10a`; +0.30% [−1.42, +2.01] under the published billing), similar compliance. Under Configuration A with the Round-3 protocol (new traces, warmed offsets, every comparator's
   memory size and parameter tuned by one rule) PRISM costs 6.29% (14.5 s) and 17.76% (12 s) more than QuantProv-q90 with fewer violating windows. **The change of C1 from Round 2
   is therefore not produced by the configuration alone.** These runs do not separate the protocol changes. Descriptively: under A at 14.5 s QuantProv-q90 selected 2048 MB on 16
   of 25 traces, whereas the Round-2 comparator was fixed at 1024 MB.
5. **Attribution among the three ingredients** in which the configurations differ is not possible from this contrast; the one-ingredient development runs (B4: dev_A,
   dev_A_plus_correlation, dev_A_plus_scaling, dev_A_plus_startup) address it.

## Hard limits (PROTOCOL_v3 section 4: reported as such)
Under Configuration A, reactive provisioning at 14.5 s ended on its hard limit (3008 MB, u = 4.0) on traces 3204513093 and 3746994312 (`at_hard_limit` in their
`selection.json`), so a cheaper Reactive setting may exist there; under Configuration B no selection of the 480 ended on a hard limit or on the edge of the values run.

## Correction
Earlier working notes (CYCLE_LOG 13:58Z headline, EXECUTION_STATE, the "C1 changes" paragraph of `R2-Maj-01_heldout_configuration_B.md`, register ER-519) read as if C1 changed
*between the configurations*. On the same traces and rules it does not: C1′ has the same labels under A and B. The register and tracker texts are corrected to say that C1 changed
between the Round-2 protocol and the Round-3 protocol, and that the configuration changes its size and three other labels.

## Limits
25 synthetic traces in one simulator; t intervals over traces; descriptive labels, no decisions (prespecified); selected settings only (no frontier under A); billing at central
values only in this table.
