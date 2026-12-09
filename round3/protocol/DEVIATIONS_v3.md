# Deviations from PROTOCOL_v3

Entries are appended with their date (UTC). PROTOCOL_v3, section 11: a defect found after test results exist keeps the original code, outputs and
results; its discovery, cause, effect and correction are logged here, and every method is rerun. Operational decisions that change no scientific
setting (worker counts, restarts after memory-guard stops, the order of runs) are recorded in the project's decision log, not here.

## D-1 (2026-12-09): analysis defect in the costs at PRISM's own violating rate (section 7, item 1)

- **Found:** by the independent audit of cycle 1 (finding F-01) at 19:40Z, after all test weeks of confirmatory_B and its single analysis (13:57Z) existed.
- **Cause:** `envelope()` in `round3/analysis/confirmatory.py` compared violating rates as floating-point numbers. A trace's rate is the mean of its four
  weekly rates (violating windows out of 672), so two settings with the same number of violating windows can differ in the last bit of that mean. Both
  points were then kept as efficient, and `cost_at()` at PRISM's rate could return the costlier one.
- **Effect:** only the comparison with QuantProv-q90 at 14.5 s in `R3-A_matched_at_prism_rate.csv`, at all four billing levels. On trace 1254515700
  (a = 0.8 at USD 1,342.71 and a = 0.7 at USD 1,268.31, both with 6 of 2,688 windows violating) and on trace 635987375 (USD 1,405.64 instead of 1,345.53)
  the comparator was charged the costlier setting, which favoured PRISM. Central billing: -0.80% [-1.94, +0.34] became -0.55% [-1.71, +0.62]; lower
  -0.76% became -0.51%; upper -0.91% [-2.09, +0.27] ("equivalence not shown") became -0.65% [-1.85, +0.56] ("equivalent within 2%"); published billing
  -0.71% became -0.47%. The other 20 rows of the table, all 120 rows at fixed rates, the frontier tables and every paired comparison are unchanged; the
  simulation, the selections and the primary analysis are not affected.
- **Correction:** rates within 1e-9 percentage points are one rate and only the cheaper point is kept (commit eb9d643). The frozen code (460e662, tag
  protocol-v3-frozen), its tables `R3-A_*` and their log are kept. The analysis was rerun for every method with the corrected code under the prefix
  `R3-A1`; of its 15 output files, 14 are byte-identical to `R3-A_*` and `R3-A1_matched_at_prism_rate.csv` differs in exactly the four rows above.
- **Independent check:** `round3/analysis/verify_matched.py`, which keeps rates as whole numbers of violating windows and imports nothing from
  confirmatory.py: on `R3-A1_*`, 1,398 numbers agree (largest relative difference 4.45e-06) and 144 labels agree; on the original `R3-A_*` it finds
  exactly these four rows.
- **Consequence for the reporting:** at PRISM's own rate, QuantProv-q90's frontier cost is within 2% of PRISM's at every billing level; no
  billing-sensitive matched comparison remains. `R3-A1_matched_at_prism_rate.csv` is cited for this result; the original table is kept beside it.

## D-2 (2026-12-09): interpreter of the Linux check (section 10)

- Section 10 asks for the Linux check to run with "the same package versions". It ran under the distribution's CPython 3.12.3 (Windows: 3.12.9) with the
  same numpy 2.4.4, scipy 1.17.1 and scikit-learn 1.8.0 (environment records of both runs). Effect: none on any selection, decision, cost or outcome;
  474 of 28.3 million values differ in the last bits (R3-T26a, held-out). Recorded for completeness.
