# R2-Maj-05 — start-up sweep under Configuration A (B3A, R3-T16A)

Written by 06_working/gen_texts_R3-T16A.py from the verified tables (every number computed, none typed), cycle 3. **Development evidence:** five
development traces (101-105), four scenarios, 20 test weeks per method and level; estimates with 95% t intervals over traces; **no decisions**.

## Runs and rules
- Plans `dev_A_startup_05`, `_10`, `_20`, `_30`, `_45`, `_80` (committed at 460e662; frozen runner, code 8cd3c339): Configuration A (independent stage times,
  Eq. (2) memory scaling, start-up log-normal with shape 0.30 scaled with memory by Eq. (3), non-scaling share 0.7, not truncated) with `init_mean_1024`
  overridden to 0.5, 1, 2, 3, 4.5 and 8 s; 14.5 s only; PRISM, QuantProv-q90, MemAdapt-q90, Reactive, and on-demand execution at 1024 and 2048 MB. The 6 s
  level is `03_runs/sweeps/dev_A` (Configuration A's default, both deadlines; its 12 s rows are reported beside, as a single level).
- Reading rules committed before the runs: round3/protocol/reading_rules_cycle3.md, commit a2f1816 at 08:40:59Z; the runs started at 08:41:22Z; the reading
  code startup_reading.py was committed at 27a7a20 (08:49:28Z), before any R3-T16A table existed (tables written 10:28Z).
- Completeness: 20/20 test weeks per run, 0 failed runs, no exclusion. Plan check (section B3A of `04_results/logs/R3-sweep_plan_check.log`): 6 runs, 0
  problems (plan hashes equal the committed plans and the rules file; the plans differ from sweeps/dev_A only in the override, the family subset and the
  deadlines, declared). Raw outputs hashed: `03_runs/SHA256SUMS_sweeps_dev_A_startup_{05,10,20,30,45,80}.txt` (61 files each).

## Tables and verification
- `R3-T16A_means.csv`, `R3-T16A_paired.csv` (summarise_sweep.py, unchanged since 19b594e; PRISM as base). Log `R3-T16A_startup_sweep.log`.
- Independent recomputation (verify_sweep.py; `R3-T16A_verify_sweep.log`): 7 levels, 1,404 numbers and settings, largest relative difference 4.71e-06, 0
  above tolerance, 0 target-flag disagreements. Self-test on a copy with four planted errors, one of them a 0.1% error on a paired difference of 0.13
  points: 4 found, exit 1.
- Post hoc: `R3-T16Aq_*` (the q0.9 rule as base; verified, 1,404 numbers, 4.59e-06). Check of selections at the end of their ladder:
  `R3-T16A_edge_check.log` (selection_edge_check.py, 1e4e2f2; validation data only).

## Results by the rules (startup_reading.py, `R3-T16A_startup_reading.log`), 14.5 s

| Start-up (s) | PRISM vs QuantProv-q90: cost % [95% CI]; viol. points | vs MemAdapt-q90 | vs Reactive: cost % [CI]; viol. points [CI] | Weeks met: PRISM vs QuantProv-q90 vs Reactive | Violating % PRISM / QuantProv-q90 / Reactive |
|---|---|---|---|---|---|
| 0.5 | +7.34% [6.77, 7.91]; 0.00 | +7.34%; 0.00 | +8.19% [7.72, 8.66]; 0.00 [0.00, 0.00] | 20 vs 20 vs 20 | 0.00 / 0.00 / 0.00 |
| 1 | +8.38% [7.81, 8.95]; 0.00 | +8.38%; 0.00 | +9.01% [8.58, 9.44]; 0.00 [0.00, 0.00] | 20 vs 20 vs 20 | 0.00 / 0.00 / 0.00 |
| 2 | +10.33% [9.82, 10.83]; 0.00 | +10.33%; 0.00 | +9.67% [9.25, 10.10]; −0.13 [-0.17, -0.09] | 20 vs 20 vs 20 | 0.01 / 0.01 / 0.14 |
| 3 | +12.12% [11.55, 12.68]; −0.73 | +12.12%; −0.73 | −27.38% [-27.71, -27.05]; +0.89 [0.70, 1.08] | 20 vs 16 vs 20 | 0.89 / 1.62 / 0.00 |
| 4.5 | +5.81% [-7.52, 19.14]; −0.20 | +5.81%; −0.20 | −13.28% [-30.00, 3.45]; +1.82 [-0.45, 4.10] | 13 vs 7 vs 20 | 2.57 / 2.77 / 0.74 |
| 6 (Config. A) | +6.49% [-1.10, 14.07]; −0.70 | +2.24%; −0.36 | −30.31% [-33.13, -27.49]; +1.01 [0.10, 1.93] | 9 vs 7 vs 16 | 2.06 / 2.76 / 1.05 |
| 8 | −0.90% [-5.48, 3.68]; −0.59 | −1.67%; +0.07 | −28.57% [-38.65, -18.50]; +0.94 [-0.34, 2.23] | 9 vs 5 vs 19 | 2.22 / 2.81 / 1.28 |

1. **Rule (2), on-demand execution:**

   | Start-up (s) | 1024 MB violating % | 2048 MB violating % | PRISM vs on-demand 1024 MB: cost % [CI]; viol. points | Post hoc: QuantProv-q90 vs on-demand 1024 MB |
   |---|---|---|---|---|
   | 0.5 | 0.00 | 0.00 | +0.58% [0.20, 0.95]; 0.00 | −6.30% [-6.90, -5.69] |
   | 1 | 0.00 | 0.00 | +1.56% [1.24, 1.88]; 0.00 | −6.29% [-6.89, -5.68] |
   | 2 | 0.16 | 0.00 | +3.40% [3.08, 3.72]; −0.14 | −6.28% [-6.89, -5.67] |
   | 3 | 5.01 | 0.04 | (not an alternative) | |
   | 4.5 | 24.83 | 0.67 | (not an alternative) | |
   | 6 | 38.53 | 6.80 | (not an alternative) | |
   | 8 | 45.67 | 20.00 | (not an alternative) | |

2. **Rule (4), provisioned concurrency itself:** on-demand execution at the cheapest size (1024 MB) first violates more than 2% of windows between
   2 and 3 s; at 2048 MB between 4.5 and 6 s. Under Configuration B 1024 MB violated every window at every start-up (stage correlation).
3. **Rule (4), PRISM against QuantProv-q90:** the sign of the mean changes between 6 and 8 s (+6.49% at 6 s,
   −0.90% [-5.48, 3.68] at 8 s). From 4.5 s every interval includes zero and both methods violated
   more than 2% of windows on average. Under Configuration B the mean was positive at every level (no break-even in 0.5-8 s).
4. **Rule (1), against Reactive:** PRISM costlier at comparable compliance up to 2 s (8.19–9.67%); from 3 s cheaper but 0.89 to 1.82
   points more violating windows (not comparable compliance), at 3 s with both methods meeting the target in all 20 test weeks. Under Configuration B PRISM
   was cheaper at comparable compliance at 6 and 8 s (14.5 s).
5. **Rule (3), operating region at 14.5 s: none.** **Rule (5):** none under Configuration A either, so "no start-up at which PRISM is cheaper than every
   tuned method" holds under both configurations.
6. **12 s, 6 s only (reported beside):** PRISM vs QuantProv-q90 +25.92% [12.84, 38.99],
   −2.15 points (trade-off); vs Reactive −19.86% [-25.27, -14.44],
   −0.59 points (cheaper at comparable compliance); on-demand at 1024 MB 100.00%
   and at 2048 MB 21.99% of windows.

## Checks (added after the tables were read; validation data only)
- Reactive's selections ended at u = 4.0, the last value of its ladder, at 0.5-4.5 s on every trace, with the validation cost still falling. At 0.5-2 s
  (1024 MB) a cheaper reactive setting may exist, so PRISM's extra cost is not overstated. At 3 s (2048 MB) the execution-only cost at 2048 MB exceeded
  PRISM's validation cost on 5 of 5 traces: no longer ladder would make reactive provisioning there cheaper than PRISM. At 4.5 s this holds on
  2 of 5 traces, so PRISM's lower cost there (an interval including zero) may be overstated. At 3 and 4.5 s Reactive had compliant settings at
  1024 MB, every one dearer than its 2048 MB selection (the tuning rule picked the cheapest compliant setting).
- No PRISM, QuantProv-q90 or MemAdapt-q90 selection at a hard limit. PRISM ran at 1024 MB (epochs at 2048 MB or more: 0.00%, 0.00%, 0.00%, 0.00%, 0.00%, 0.36%, 5.54% at 0.5-8 s).
- Re-tuned costs from 0.5 to 8 s: PRISM +62%, Reactive +147% (Configuration B: +27% and +100%).

## Limits
- Five development traces; development evidence; no decisions; one deadline at the swept levels. The thresholds depend on this synthetic pipeline's slack
  between execution time and deadline.
- Under Configuration A the start-up shortens with memory (Eq. 3) and is not truncated; under Configuration B it is the same at every size and truncated at
  10 s. The two sweeps therefore differ in the start-up model as well as in the stage correlation and memory scaling.

## Use (register and tracker)
- ER-930 (Section S29c) gains the Configuration A paragraph and Table [R3-T16A]; ER-931, ER-105 and ER-806 state both configurations; reasons of ER-001,
  ER-003 and ER-806c record the reading (the abstract's clause holds under both; no word changes).
- Tracker R2-Maj-05: back to Partially fixed until the audit of cycle 3 has verified these additions.
