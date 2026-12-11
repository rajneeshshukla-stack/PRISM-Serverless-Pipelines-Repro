# R2-Maj-19 — the Huawei arrival series in closed loop under Configuration A (C6A, R3-T21A)

Written by 06_working/gen_texts_R3-T21A.py from the verified tables (every number computed, none typed), cycle 3. **Post hoc, arrival-pattern
evidence:** five production arrival series of Huawei Private 2023 (seeds 201-205, one test week each) in the closed-loop event-level simulator under
Configuration A; only the arrivals are real; estimates with 95% t intervals over the five series; **no decisions**.

## Run, rules and checks
- Plan `huawei_A` (committed at 460e662; SHA-256 b41445c1946f, as in the rules file); it differs from `huawei_B` only in the configuration (plan check C6A:
  1 run, 0 problems). Run 10:26-10:59Z (33.8 min), 5/5 test weeks, 0 failures, no memory-guard event. Raw outputs hashed: `03_runs/SHA256SUMS_sweeps_huawei_A.txt`.
- Rules committed before the run: round3/protocol/reading_rules_cycle3.md (a2f1816), R3-T21A: C6 rules (1)-(3) at both deadlines, Static and Scheduled
  read as non-predictive, rule (4) configuration dependence. Reading code committed before the table existed: family_reading.py (12ca2c6; it imports the
  rule-(1) function of startup_reading.py and reproduces the cycle-2 reading on R3-T21) and configuration_dependence.py (f273add).
- `R3-T21A_means.csv`, `R3-T21A_paired.csv` (summarise_sweep.py), verified (verify_sweep.py: 554 numbers and settings, 0 differences; self-test with three
  planted errors, one a 0.1% error on a small value: 3 found). `R3-T21Ac_per_series.csv` (per_trace_table.py), its means equal to the verified means.

## Results (PRISM minus each comparator)

| Deadline (s) | Comparator | Cost % [95% CI] | Violating windows, points [CI] | Series meeting the target, PRISM vs comparator |
|---|---|---|---|---|
| 14.5 | QuantProv-q90 | −0.09% [-6.81, 6.63] | −0.06 [-0.40, 0.28] | 5 vs 5 |
| 14.5 | MemAdapt-q90 | −0.09% [-6.81, 6.63] | −0.06 [-0.40, 0.28] | 5 vs 5 |
| 14.5 | PredHead+S | +1.24% [-2.99, 5.46] | −0.24 [-0.62, 0.15] | 5 vs 4 |
| 14.5 | PRISM+screen | 0.00% [0.00, 0.00] | 0.00 [0.00, 0.00] | 5 vs 5 |
| 14.5 | Reactive | −27.66% [-63.14, 7.82] | −0.65 [-1.45, 0.14] | 5 vs 5 |
| 14.5 | Scheduled | −21.07% [-51.40, 9.27] | −0.65 [-1.96, 0.65] | 5 vs 4 |
| 14.5 | Static | −19.03% [-48.76, 10.70] | −0.65 [-1.93, 0.62] | 5 vs 3 |
| 14.5 | On demand, 1024 MB | +5.26% [-25.92, 36.44] | −10.77 [-30.18, 8.63] | 5 vs 2 |
| 14.5 | On demand, 2048 MB | −29.60% [-50.66, -8.54] | −4.46 [-16.15, 7.22] | 5 vs 3 |
| 12 | QuantProv-q90 | +3.76% [-1.42, 8.94] | −0.27 [-0.83, 0.29] | 5 vs 5 |
| 12 | MemAdapt-q90 | +3.76% [-1.42, 8.94] | −0.27 [-0.83, 0.29] | 5 vs 5 |
| 12 | PredHead+S | +3.85% [-2.11, 9.81] | −0.24 [-1.03, 0.55] | 5 vs 5 |
| 12 | PRISM+screen | +0.80% [0.05, 1.56] | −0.03 [-0.11, 0.05] | 5 vs 5 |
| 12 | Reactive | −22.35% [-62.08, 17.38] | −0.45 [-1.52, 0.62] | 5 vs 5 |
| 12 | Scheduled | −11.95% [-38.43, 14.53] | −1.19 [-3.12, 0.74] | 5 vs 4 |
| 12 | Static | −18.86% [-52.41, 14.69] | −0.57 [-1.90, 0.77] | 5 vs 5 |
| 12 | On demand, 1024 MB | +55.15% [23.47, 86.84] | −99.67 [-100.58, -98.76] | 5 vs 0 |
| 12 | On demand, 2048 MB | +3.76% [-17.70, 25.23] | −7.20 [-22.45, 8.04] | 5 vs 3 |

- Rule (1): against QuantProv-q90 (= MemAdapt-q90's selections) and smoothed headroom, no cost difference shown at comparable compliance at either
  deadline. Against static, scheduled and reactive provisioning, lower mean cost with every interval including zero.
- Rule (4): the reading depends on the configuration at 14.5 s (Configuration B: +6.64% [1.82, 11.46]);
  the same reading under both configurations at 12 s (Configuration B: +4.43% [-0.81, 9.67]).
- Series missing the target: smoothed headroom on 204 at 14.5 s (2.53%); static on
  202, 203 at 14.5 s; scheduled on 204 at both deadlines.
- Checks of selections at the end of their ladders (`R3-T21A_edge_check.log`, validation data): only scheduled provisioning on series 204 (3.0 at 3008 MB,
  both deadlines, not compliant on validation, cost not falling at the edge), as under Configuration B; no reactive selection at its edge.

## Use
- ER-530 (Section VI-K) and ER-936 (Section S24) state both configurations; tracker R2-Maj-19 back to Partially fixed until the audit of cycle 3.

## Correction after the audit of cycle 3 (C3-03)
Rule (4) of the cycle-3 rules labels a reading "depends on the configuration" when one configuration's interval excludes zero and the other's
does not. That is a difference in readings, not an estimate of the difference between the configurations, which these runs do not estimate
except where the auditor computed it (07_audit/INDEPENDENT_AUDIT_CYCLE_3.md, C3-03). The texts therefore report each configuration's result
and claim no dependence: at 14.5 s PRISM's extra cost over the q0.9 rule, shown under Configuration B, was not shown under Configuration A; at 12 s neither configuration showed one.
