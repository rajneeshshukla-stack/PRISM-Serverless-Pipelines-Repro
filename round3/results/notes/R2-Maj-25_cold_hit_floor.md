# R2-Maj-25 — does the floor of PRISM's cold-hit estimate explain its premium? (R3-T29, for the regime table C8)

Written 2026-12-10 at 04:26Z (cycle 2). **Development evidence:** five development traces (101-105), four test weeks each; closed-loop event-level
simulator, Configuration B; estimates with 95% t intervals over traces; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 01:27Z, before the run
existed.

## Run, tables and verification
- Plan `dev_B_cold_hit_floor` (committed at 460e662; frozen runner; the last of the 22 sweep plans, 18.7 min, 20/20 test weeks): PRISM (cold-hit
  estimate clipped to [0.1, 1], prior 0.35: config.py at 460e662), the same controller with the estimate clipped to [0.001, 1], and MemAdapt-q90, each
  tuned by the common rule. Plan check (C8, R3-T29): 0 problems. Raw outputs hashed (61 files).
- `R3-T29_*` (PRISM as base) and `R3-T29b_*` (the floor variant as base), summarise_sweep.py at 1a86e22; both recomputed independently by
  verify_sweep.py (264 numbers and settings each, largest relative difference 4.6e-06 and 4.3e-06, 0 above tolerance, 0 flag disagreements);
  self-test 2 of 2.

## Results by the rule
| Deadline | PRISM (floor 0.1) vs MemAdapt-q90 | PRISM (floor 0.001) vs MemAdapt-q90 | Floor 0.001 vs PRISM | Reading |
|---|---|---|---|---|
| 14.5 s | +28.04% [21.09, 34.99]; −0.98 points | +9.10% [8.21, 9.99]; −0.49 [−0.70, −0.28] | −14.66% [−19.45, −9.86]; +0.49 [0.24, 0.74] | explains part (premium down by 18.9 points, still above 2%) |
| 12 s | +18.20% [9.10, 27.31]; −2.39 points | +0.70% [−4.24, 5.65]; −0.45 [−1.28, 0.39] | −14.66%; +1.94 [1.17, 2.72] | explains it (within ±2%, no more violating windows) |

- Compliance beside (rule 3): with the lower floor PRISM violated no more windows than MemAdapt-q90 at either deadline, so the lower premium is not a
  trade-off against that rule; against PRISM with its default floor it gave up 0.49 (14.5 s) and 1.94 (12 s) points, and at 12 s it exceeded the 2%
  target (3.94%, 6 of 20 weeks met, against PRISM's 2.00% and 12 of 20).
- Post hoc description (driver's records, R3-T29_cold_hit_floor.log): with the default floor the cold-hit estimate averaged 0.133 and sat at the floor in
  59.6% of epochs; with the floor at 0.001 it averaged 0.018 and never reached the floor.

## Reading for R2-Maj-25
Most of PRISM's cost premium over the memory-adaptive quantile rule, and much of its extra compliance, come from one design constant: the floor of
the cold-hit estimate. With that floor lowered, PRISM costs about what the quantile rule costs at the tighter deadline and 9% more at the looser one.
For the regime table: PRISM's extra compliance does not come from its risk budget here (which raised capacity above the cost minimum in 0.02% of held-out
epochs) but from a conservative estimate of cold starts; and in the held-out matched-compliance comparison the quantile rule reached PRISM's compliance
at a cost within 2% of PRISM's (R3-A1). This run does not test that matching itself.

## Limits
- Five development traces; Configuration B; one alternative floor (0.001); the floor was not tuned.
- The cold-hit estimates are a post hoc description, not part of the reading rule.

## Use
- Register: one sentence in Section [new VI-A] after the 0.02% sentence (ER-519), new Supplementary Section S29e with Table R3-T29 (ER-937).
- Regime table (C8, R3-T27); tracker R2-Maj-25.
