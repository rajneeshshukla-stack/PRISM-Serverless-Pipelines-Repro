# R2-Maj-13 — the cost of changing memory size (C4, R3-T14)

Written 2026-12-10 at 05:03Z (cycle 2). **Development evidence:** five development traces (101-105), four test weeks each; closed-loop event-level
simulator, Configuration A at 14.5 s (where PRISM can choose between sizes of similar estimated cost; under Configuration B 1024 MB is infeasible, so
there is nothing to switch between); estimates with 95% t intervals over traces; **no decisions**. **The overheads are assumptions, not measurements.**
Reading rule fixed in CYCLE_LOG.md at 02:38Z, before the study ran; the verifier was written in 9ffc3b5 before it ran.

## Study, tables and verification
- switching_study.py (9ffc3b5; `--forecasts=03_runs/dev_B/forecasts`, whose SHA-256 equal sweeps/dev_A's forecast manifest) on sweeps/dev_A, 2 workers,
  04:26-05:00Z, exit 0. For PRISM at each trace's validation-selected budget and at 0.005, 0.01 and 0.02: memory chosen hourly with no overhead and with
  switches of 2, 5 and 10 minutes, as overlap (both pools billed during the switch) or gap (requests on demand and cold until the new pool is ready); and
  the same controller holding 1024 MB or 2048 MB all week. `R3-T14a_memory_switching_runs.csv` (720 runs), `R3-T14b_memory_switching_summary.csv`.
- verify_switching.py: anchor first: the 20 zero-overhead runs at the selected budgets equal the stored test weeks of sweeps/dev_A (cost and violating
  windows); the summary recomputed from the runs: 472 numbers, largest relative difference 3.4e-05 (five significant digits), 0 above tolerance;
  self-test: all three planted errors found.

## Results by the rule
1. **Validation-selected budgets (primary).** PRISM ran at 2048 MB or more in 0.36% of epochs and switched 1.2 times a week. Against holding 1024 MB:
   cost +0.01% [−0.02, 0.04] with no overhead and within ±0.02% at every overhead and transition (intervals including 0); violating windows +0.01 points
   with no overhead, +0.04 to +0.05 with overlap and +0.19 (up to 0.40) with gap. Holding 2048 MB cost 14.54% [8.27, 20.80] more with 1.05 points fewer.
2. **Fixed budgets.** With no overhead, choosing memory hourly cost more than holding 1024 MB at comparable compliance: +8.48% [5.27, 11.68] at 0.005
   (−0.28 points), +2.53% [1.39, 3.67] at 0.01 (−0.11), +0.22% [0.02, 0.43] at 0.02 (−0.05); switches 46, 24 and 7 a week. With a gap, violating windows
   rose by 5.1-5.9 (0.005), 2.9-3.2 (0.01) and 1.0 (0.02) points over holding 1024 MB; with an overlap by 0.31-0.36, 0.36-0.38 and 0.13-0.18 points.
3. **Break-even overhead (rule 2): a static size (1024 MB) is cheaper already at 0 minutes**, at every budget: at the selected budgets by a negligible
   0.01% (the adaptation hardly acts), at fixed budgets by 0.2-8.5%. Overheads only add cost and, as gaps, violating windows.

## Reading for R2-Maj-13
In these runs memory switching never pays: where PRISM adapts memory at all, holding one size costs the same or less at comparable compliance, before
any switching overhead; a modelled switch that leaves requests on demand and cold makes it worse. The third conclusion's "adaptation within a run had
only an exploratory test" is replaced by this closed-loop result.

## Limits
- Five development traces; Configuration A; one deadline; modelled overheads (0-10 min) and two transition models; prices of the extended model
  (central) plus the capacity billed during transitions.
- At the selected budgets the controller barely switches, so the study says more about the fixed budgets than about PRISM as tuned.

## Use
- Register: third conclusion (ER-806b), Section S14 paragraph (ER-910) and Table R3-T14 (ER-938).
- Tracker: R2-Maj-13 Partially fixed until the audit of cycle 2; C4's gates after the stage-memory study.
