# Held-out evaluation, Configuration B (R2-Maj-01, R2-Maj-08, R2-Maj-15, R2-Maj-16, R2-Maj-17, R2-Maj-23, R2-Maj-24, R2-Min-18, R2-Min-19)

**Evidence class:** prespecified confirmatory evaluation (PROTOCOL_v3, frozen at commit 460e662, tag `protocol-v3-frozen`, RFC 3161 time stamp 2026-12-09 04:41:42 GMT).
40 new synthetic traces never used before, Configuration B (correlated stage times, measured memory scaling, declared 6 s start-up truncated at 10 s), closed-loop
event-level simulator, modelled costs (not invoices). Selections locked before any test week (selection_lock.json SHA-256 f6842288…, commit c10e2b3). Analysed once;
one defect of the frozen analysis code (costs at PRISM's own rate) found by the audit of cycle 1 and corrected as PROTOCOL_v3 section 11 asks (deviation D-1: every method
rerun as `R3-A1_*`; 14 of 15 files identical to `R3-A_*`).

**Tables:** `R3-A_paired_primary.csv`, `R3-A_paired_holm.csv`, `R3-A_paired_simultaneous.csv`, `R3-A_paired_secondary.csv`, `R3-A_billing_sensitivity.csv`,
`R3-A1_matched_at_prism_rate.csv` (corrected, D-1; the original `R3-A_matched_at_prism_rate.csv` is kept), `R3-A1_matched_fixed_targets.csv` (identical to `R3-A_`), `R3-A_family_means.csv`, `R3-A_paired_by_scenario_exploratory.csv` (exploratory), `R3-A_per_trace.csv`,
`R3-A_selections.csv`. **Figures:** `R3-F1_cost_compliance_frontiers`, `R3-F2_paired_differences`. **Code:** `round3/analysis/confirmatory.py` (frozen), run from the
pinned checkout at 460e662. **Verification:** `round3/analysis/verify_primary.py` (committed before any test week) recomputed 424 numbers from the raw test files;
largest relative difference 3.6e-06. Raw outputs: `03_runs/confirmatory_B`, checksums `03_runs/SHA256SUMS_confirmatory_B.txt`.
**Independent recomputation:** `verify_primary.py` (paired tables; `04_results/logs/R3-A_verify_primary_confirmatory_B.log`) and `verify_matched.py`
(matched-compliance and frontier tables; `04_results/logs/R3-A1_verify_matched.log`). Post hoc: `expansion_sensitivity.py` (`R3-A_expansion_*_posthoc.csv`).

**Completeness:** 40 of 40 traces, 160 of 160 test weeks for every method and deadline, 0 failed runs, 0 exclusions, one plan and code version.

All numbers: central billing level, PRISM relative to the comparator, mean over traces of the per-trace percentage, two-sided 95% *t* interval over the 40 traces;
violating windows in percentage points. Decisions use the frozen rules (difference: interval excludes 0; equivalence: TOST within ±2% cost or ±0.5 points).

## C1′ — PRISM vs QuantProv-q90
- **14.5 s:** cost **+27.06% [+24.89, +29.23]** (bootstrap [+25.18, +29.31]); PRISM costlier on 40 of 40 traces. Violating windows **−0.90 points [−0.98, −0.82]**
  (0.48% vs 1.38%); fewer on 40 of 40. Target met in 160 vs 126 of 160 weeks. **Cost-compliance trade-off** (similar compliance not shown).
- **12 s:** cost **+11.69% [+8.46, +14.91]**; costlier on 35 of 40. Violating windows **−1.47 points [−1.87, −1.08]** (1.74% vs 3.22%). Target met in 110 vs 70 weeks. Trade-off.

## C2′ — PRISM vs Reactive
- **14.5 s:** cost **−25.56% [−27.29, −23.84]**; cheaper on 40 of 40. Violating windows **−1.48 points [−1.68, −1.28]** (0.48% vs 1.97%). Target met in 160 vs 91 weeks.
  PRISM is cheaper and violates fewer windows; because similar compliance is not shown, the frozen rule does not call the cost difference "at similar compliance".
- **12 s:** cost **−34.59% [−35.94, −33.25]**; cheaper on 40 of 40. Violating windows −0.12 points [−0.36, +0.12]: **similar compliance shown** (TOST p = 0.0013; Holm-adjusted
  0.0078; Bonferroni joint interval [−0.45, +0.21]). **PRISM is cheaper at similar compliance.** Target met in 110 vs 97 weeks.

## C3′ — PRISM vs MemAdapt-q90
Identical to C1′. MemAdapt-q90 selected the same memory (2048 MB) and the same parameter as QuantProv-q90 on all 80 trace-deadline pairs (`R3-A_selections.csv`), so its
schedules and results equal QuantProv-q90's in Configuration B.

## S1 — PRISM+screen (secondary)
Identical to PRISM: the same ε on all 80 trace-deadline pairs and identical outcomes (difference 0.00% cost, 0.00 points). PRISM used 2048 MB in every epoch and had no
fallback epoch (`R3-D_fallback_causes.csv`, `R3-D_fallback_by_trace.csv`), so the screen changed no decision.

## S2 — PRISM vs PredHead+S (secondary)
- **14.5 s:** +27.78% [+25.55, +30.01]; −0.88 points [−0.95, −0.80] (0.48% vs 1.36%); target met in 160 vs 128 weeks. Trade-off.
- **12 s:** +17.86% [+14.70, +21.03]; −2.17 points [−2.55, −1.79] (1.74% vs 3.92%); target met in 110 vs 59 weeks. Trade-off.

## Costs at matched compliance (prespecified secondary, R2-Maj-16)
- **At PRISM's own rate** (the comparator's frontier cost at the rate PRISM's selected setting attained on each trace; chance favours the comparator):
  14.5 s — QuantProv-q90 **−0.55% [−1.71, +0.62]**, equivalent within 2% at all four levels (`R3-A1_matched_at_prism_rate.csv`; **corrected, deviation D-1**: the frozen
  analysis code charged QuantProv-q90 the costlier of two frontier points with the same number of violating windows on traces 1254515700 and 635987375, giving −0.80%
  [−1.94, +0.34] and, at the upper level, −0.91% [−2.09, +0.27] "equivalence not shown"; the original table `R3-A_matched_at_prism_rate.csv` is kept); PredHead+S
  −1.22% [−2.33, −0.10] (PRISM cheaper at all four levels; equivalence not shown); Reactive −33.40% [−34.68, −32.12].
  12 s — QuantProv-q90 −0.17% [−0.84, +0.50] and PredHead+S +0.36% [−0.38, +1.10], both equivalent within 2% at all four levels; Reactive −34.96% [−36.16, −33.75].
- **At fixed rates** (both families from their frontiers; common support ≥ 35 of 40 traces at every rate):
  14.5 s — vs QuantProv-q90: equivalent at 0.25% (+0.15% [−1.20, +1.49]); PRISM costlier at 0.5% (+4.19% [+2.06, +6.32]), 1% (+17.01%), 1.5% (+25.40%) and 2% (+27.11%).
  vs PredHead+S: no difference at 0.25% (+1.73% [−0.12, +3.57]); costlier from 0.5% (+5.11% [+3.00, +7.23]) to 2% (+27.45%).
  12 s — vs QuantProv-q90: equivalent at 1% (+0.20% [−0.91, +1.32]); no difference at 0.5% (+0.65% [−1.07, +2.36]) and 1.5% (+1.19% [−0.004, +2.39]); costlier at 0.25%
  (+4.75% [+2.01, +7.49]) and 2% (+4.08% [+2.45, +5.70]). vs PredHead+S: equivalent at 1% (+0.63% [−0.73, +1.99]); no difference at 0.5% (+1.33% [−0.23, +2.88]); costlier at
  0.25% (+5.27%), 1.5% (+1.73% [+0.40, +3.06]) and 2% (+4.68%). vs Reactive: PRISM cheaper at every rate and deadline (−13.06% to −33.61%).
- **Why PRISM is costlier at loose rates.** PRISM's frontier has no setting between its cheapest compliant schedule and near-total violation (`R3-A_test_frontier_means.csv`).
  At 14.5 s, ε = 0.02 and 0.03 give the same schedules (USD 1,387 per week, 0.48% violating windows). At ε = 0.05 and 0.08 PRISM runs at 1024 MB in 97.9% and 100% of epochs
  (mean over the 160 test weeks; lowest week 92.3% and 99.4%), record attainment falls to 96.7% and 96.6%, and 97.9% and 99.996% of windows violate, at no lower cost
  (USD 1,514 and 1,398). At 12 s PRISM never chose 1024 MB (ε up to 0.1) and its grid ends at USD 1,387 with 1.75%. Beyond a frontier's last rate the protocol applies its
  cheapest cost, so at loose rates PRISM is charged about USD 1,387 while the comparators move further down their frontiers. In PRISM's selected runs the risk budget set the
  capacity in 0.02% of epochs (largest trace 0.22%; `R3-D_fallback_by_trace.csv`): the capacity was almost always the unconstrained cost minimum at 2048 MB, so the selected ε
  barely changed the schedule.
- Reading (corrected after the audit of cycle 1, F-04): at PRISM's own rate QuantProv-q90's frontier costs within 2% of PRISM at both deadlines, PredHead+S's costs 1.22%
  more at 14.5 s (PRISM cheaper; equivalence not shown) and within 2% at 12 s. At the fixed rates that PRISM's own frontier spans (0.25% at 14.5 s; 0.25-1.5% at 12 s)
  PRISM is equivalent at 3 of the 10 rate-comparator points, costlier at 3 (+1.73% to +5.27%) and not distinguishable at 4, and cheaper at none; the frontiers are
  therefore close but not the same. PRISM's selected setting sits at a stricter compliance and a higher cost than the comparators' selected settings, and PRISM cannot move to a cheaper, less compliant setting without admitting 1024 MB. The primary cost differences against QuantProv-q90
  and PredHead+S are differences of operating point, not of efficiency at a given compliance. ε is a tuning parameter with no window-level guarantee: a per-record budget
  above the 1% window allowance admitted a size that violated almost every window. PRISM+screen removes such sizes by construction; its frontier was not part of the protocol.

## Sensitivity analyses
- **Billing:** no paired decision (C1′-C3′, S1, S2, both deadlines) changes between the published model and the lower, central and upper extended levels
  (`R3-A_billing_sensitivity.csv`). The costs at PRISM's own rate keep their readings at all four levels (after D-1); at fixed rates 2 of 30 readings change with the
  level (12 s: PredHead+S at 1%, equivalent only at the central and upper values; QuantProv-q90 at 1.5%, PRISM costlier at the lower and published values).
- **Multiplicity:** with Holm's adjustment per endpoint and over both endpoints, no decision changes (`R3-A_paired_holm.csv`); Bonferroni joint intervals (`R3-A_paired_simultaneous.csv`) give the same decisions.
- **Mean of per-trace percentages vs percentage of mean costs (R2-Min-18):** C1′ +27.06 / +27.09 (14.5 s), +11.69 / +11.02 (12 s); C2′ −25.56 / −25.73, −34.59 / −34.64.
- **By scenario (exploratory):** C1′ and S2 keep their direction in all four scenarios. C2′ compliance at 12 s depends on the scenario: PRISM violates more than Reactive
  under the new spike (+0.59 points [+0.32, +0.86]) and not differently under bursty (+0.31 [−0.02, +0.64]), fewer under stationary and growth.

## Relation to the submitted results (Configuration A, Round 2; R3-T10, historical reanalysis)
**C1 changes relative to Round 2.** Submitted: PRISM vs QuantProv-q90 +0.30% [−1.42, +2.01] with similar compliance (no difference shown; equivalence not shown under the published model).
Held-out, Configuration B: PRISM +27.06% (14.5 s) and +11.69% (12 s) with fewer violating windows — a trade-off, not the same cost for the same service.
C2 keeps its direction (submitted −26.5% at similar compliance; now −25.56% at 14.5 s with fewer violations and −34.59% at 12 s at similar compliance). C3 keeps direction and
size (submitted +13.1% at 12 s, target met in 24 of 25 vs 17 of 25 weeks; now +11.69%, 110 of 160 vs 70 of 160 weeks). The configuration contrast (done, `R2-Maj-01_configuration_contrast.md`)
shows that on the first 25 of these traces under Configuration A, with the same rules, C1′ keeps its labels (PRISM +6.29% at 14.5 s and +17.76% at 12 s, fewer violating windows):
the change from Round 2 is not produced by the configuration alone. The Round-2 and Round-3 protocols also differ in traces, comparator memory (fixed 1024 MB vs tuned), offsets
(cold-started vs warmed) and the selection rule, which these runs do not separate. Among the configuration's three ingredients, the one-ingredient development runs (B4) attribute its effect on sizes and labels.
