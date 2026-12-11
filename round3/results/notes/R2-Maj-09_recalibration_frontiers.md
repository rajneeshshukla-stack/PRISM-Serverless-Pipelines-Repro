# R2-Maj-09 — recalibration on and off, each tuned, frontiers compared (C2, R3-T18)

Written 2026-12-10 at 02:34Z (cycle 2). **Development (exploratory) evidence:** five development traces (101-105), four test weeks each; closed-loop
event-level simulator, Configuration B; estimates with 95% t intervals over traces; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 01:27Z,
before the run existed; the independent verifier was written and committed (fefa88f) before the run's tables existed.

## Run, tables and verification
- Plan `dev_B_recalibration` (committed at 460e662; frozen runner): PRISM as in dev_B and "PRISM, no recalibration" (the same family definition with
  use_conformal False), each tuned by the common rule, plus test frontiers of both over ε = 0.001, 0.002, 0.003, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08
  at 14.5 and 12 s; no on-demand references. 20/20 test weeks; 53.6 min. Plan check (C2, `--varied=frontier,references`): 0 problems. Raw outputs
  hashed (03_runs/SHA256SUMS_sweeps_dev_B_recalibration.txt).
- `R3-T18a_recalibration_frontiers.csv`, `R3-T18b_recalibration_matched.csv`, `R3-T18c_recalibration_selected.csv` (recalibration_study.py at
  56fd2f0, clean). Independent recomputation (verify_recalibration.py; imports neither the study nor confirmatory.py; rates kept as whole numbers of
  windows): 268 numbers and settings, largest relative difference 4.6e-06, 0 above tolerance; self-test 3 of 3 planted errors found. Not recomputed:
  the bootstrap intervals and p values of R3-T18c.

## Results by the rule
1. **Common region (rule 2).** Rates reached by both variants on at least 4 of 5 traces: 1-3% at 12 s (0.25%: 0 traces, 0.5%: 1 trace) and 0.5-3% at
   14.5 s (0.25%: 0 traces).
2. **Matched rates (rule 1), recalibrated minus not:**

   | Deadline | 0.5% | 1% | 1.5% | 2% | 3% | Label by the rule |
   |---|---|---|---|---|---|---|
   | 14.5 s | +3.21% [−4.72, 11.14] (4 traces) | +10.74% [4.71, 16.77] | +10.81% [4.79, 16.82] | +10.87% [4.87, 16.88] | +11.01% [5.04, 16.99] | worsens the attainable trade-off |
   | 12 s | — (1 trace) | −15.92% [−24.34, −7.50] (4 traces) | −9.14% [−17.97, −0.32] | −3.39% [−4.99, −1.80] | +8.32% [6.71, 9.92] | not resolved (mixed signs) |

   At 12 s the recalibrated frontier ends at 2.00% (its cheapest point, ε = 0.08, USD 1,392.9); at 3% its cheapest cost applies, while the variant
   without recalibration reaches 3% at about USD 1,286. At its strictest budget (ε = 0.001) recalibration reaches 0.10% of windows at 12 s, the variant
   without it 0.80%.
3. **Tuned selections (rule 3, R3-T16 rule 1):** at 14.5 s PRISM (ε 0.02) against the variant without recalibration (ε ≥ 0.02 give the same schedule):
   +10.69% [4.65, 16.74] cost, −0.28 points [−0.45, −0.11]: comparable compliance, recalibration costlier. At 12 s: +10.69% [4.65, 16.74], −1.06 points
   [−1.63, −0.48]: a trade-off; the variant without recalibration averaged 3.06% violating windows (above the target), PRISM 2.00%.
4. **Reading for Section VI-G (rule 4):** under Configuration B on these traces recalibration lowered the cost of strict targets at the tighter
   deadline (12 s, rates of 1-2%, and reached rates below 0.8% that the other variant did not) and raised the cost at every matched rate at the looser
   one (14.5 s). The submitted ablation (ε fixed; fast simulator) and the retuned one of Table S21 (fast simulator) stay as they are, labelled.

## Limits
- Five development traces; Configuration B; closed loop. The variant without recalibration keeps PRISM's grid and expansion; at 14.5 s budgets of
  0.05 and 0.08 violate 98-100% of windows for both variants, so the frontiers' cheap ends are not usable settings.
- Matched-rate comparisons interpolate linearly between a trace's undominated frontier points; at or above a variant's cheapest point its cheapest
  cost applies, which is why the 3% comparison at 12 s reflects the end of the recalibrated frontier.

## Use
- Register: ER-507c (Section VI-G), ER-601b (Table IX RQ2 scope; merged with the former ER-507b, which proposed a conflicting text for the same cell),
  ER-934 (Supplementary Section S17, Table R3-T18).
- Tracker: R2-Maj-09 Partially fixed until the audit of cycle 2; C2's gates G1-G9, G14, G15 PASS.
