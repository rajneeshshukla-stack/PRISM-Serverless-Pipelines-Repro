# R2-Maj-08 (S-07) — the cold-started offset as a separate scenario under Configuration B (C7, R3-T17c)

Written 2026-12-10 at 01:38Z (cycle 2). **Development evidence:** five development traces (101-105), four scenarios, 20 test weeks per method,
level and deadline; estimates with 95% t intervals over traces; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 01:13Z, before any output
of the run existed (the run had started at 01:13:08Z with only its plan, log and environment file).

## Runs
- warm = `03_runs/dev_B`: the held-out protocol (forecasters fitted on days 1-11, conformal offset replayed over days 12-14; run at a33e8a8,
  simulation code identical to 460e662).
- cold = `03_runs/sweeps/dev_B_cold_offset` (plan committed at 460e662, frozen runner): forecasters fitted on days 1-14 and the offset starting from
  zero at the start of validation (config.py: conformal_warmup_days = 0 is the submitted behaviour), as in the earlier comparisons. It holds four of
  dev_B's six families (PRISM, QuantProv-q90, MemAdapt-q90, Reactive) and its own forecasts (10 files in forecasts/).
- Plan check (R3-sweep_plan_check.log, C7, `--varied=split`): plan hash as committed; the plans differ only in the split and the family subset;
  0 problems. Raw outputs hashed (03_runs/SHA256SUMS_sweeps_dev_B_cold_offset.txt, 71 files).

## Verification
- Sanity check first (rule 1): reactive provisioning uses no forecast; its 10 selections (with every validation grid row) and 40 test runs are
  identical in both runs. So the runs differ only through the forecasts and the offset.
- `R3-T17c_means.csv`, `R3-T17c_paired.csv` (summarise_sweep.py at 14fe270, clean) recomputed independently by verify_sweep.py: 760 numbers and
  settings, largest relative difference 4.3e-06, 0 above tolerance, 0 weeks where the target rule and the simulator's flag disagree; self-test 2 of 2.

## Results by the rule
| Family | Deadline | Violating windows, warm → cold (points) | Weeks met, warm → cold | Cost, warm → cold (USD/week) |
|---|---|---|---|---|
| PRISM | 12 s | 2.00% → 2.20% (+0.20) | 12 → 9 of 20 | 1,392.8 → 1,356.3 |
| PRISM | 14.5 s | 0.43% → 0.49% (+0.06) | 20 → 20 | 1,392.9 → 1,356.2 |
| QuantProv-q90 = MemAdapt-q90 | 12 s | 4.39% → 3.93% (−0.46) | 2 → 2 | 1,180.7 → 1,205.1 |
| QuantProv-q90 = MemAdapt-q90 | 14.5 s | 1.41% → 1.40% (−0.01) | 17 → 16 | 1,088.2 → 1,090.1 |
| Reactive (no forecast) | both | identical | identical | identical |

- PRISM's difference in violating windows against Reactive: 12 s +0.51 → +0.71 points (cold less favourable to PRISM by 0.20); 14.5 s −1.50 → −1.44
  (by 0.06).
- **Reading (rule 3): no difference shown on five development traces** at either deadline: no calibrated family's violating windows and not PRISM's
  difference from Reactive moved by more than 0.5 points (the largest change, QuantProv-q90 at 12 s, −0.46 points, is inside the margin). The
  Round-2 caveat, that a cold-started offset favoured the calibrated methods' test compliance (a Configuration A result), is neither supported nor
  contradicted under Configuration B. PRISM's weeks meeting the target at 12 s went from 12 to 9 of 20 with the cold start, the opposite direction to
  the caveat; weeks met are noisier than the rate and are not read.
- Costs (reported, not read): with the cold start PRISM cost 2.6% less at both deadlines and QuantProv-q90 2.1% more at 12 s. PRISM against
  QuantProv-q90: +18.20% [9.10, 27.31] warm and +12.64% [7.09, 18.18] cold at 12 s; +28.04% [21.09, 34.99] and +24.43% [20.69, 28.17] at 14.5 s.

## Limits
- Five development traces; Configuration B only (the caveat's own evidence is under Configuration A); the cold level also changes the forecasters'
  training days (14 instead of 11), as the earlier protocol did, so the two factors are not separated.
- PRISM+screen and PredHead+S are not in the cold-offset plan.

## Use
- Register: ER-403 (Section V-C) gains one sentence; new supplementary table ER-933 (Table R3-T17c).
- Tracker: R2-Maj-08 (reopened after the audit of cycle 1) now waits only on the audit of cycle 2; C7's gates G1-G9, G14, G15 PASS.
