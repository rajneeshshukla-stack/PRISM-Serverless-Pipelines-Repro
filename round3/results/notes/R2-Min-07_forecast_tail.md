# R2-Min-07 — the extrapolated tail above q0.99 (B6, R3-T12); R2-Min-08 second count (R3-T11)

Written 2026-12-10 at 05:28Z (cycle 2), after the study and its self-checks. **Development evidence:** five development traces (101-105); Configuration B; closed-loop
event-level simulator; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 02:38Z, before the study ran.

## Study, table and checks
- forecast_checks.py tail on 03_runs/dev_B (2 workers under mem_watch, 05:11-05:22Z, exit 0, no memory event). For PRISM's stored decision epochs of the
  selected runs (stationary and new-spike test weeks, both deadlines, each trace at its selected risk budget: 0.02, 0.08 or 0.1; 2,015 epochs per week),
  the optimizer is solved again with the scenario builder's 0.999 knot at q0.99 ("cut at q0.99") or at q0.99 + 3(q0.99 − q0.9) ("three times longer",
  published: q0.99 + (q0.99 − q0.9)), then the same weeks are rerun in closed loop. `R3-T12_tail_extrapolation_B.csv`: 40 rows (5 traces × 2 scenarios ×
  2 deadlines × 2 tails).
- Self-checks (rule step 0), read before any result: with the published tail the re-solve reproduces the stored decisions in 100% of epochs and the
  closed-loop rerun reproduces the stored test result, in all 40 rows.
- round3/tests/test_tail_builder.py (86ea83e, 3 tests, OK): the study's builder with the published tail equals the production scenarios on 304 quantile
  vectors (including crossed, flat and zero ones); the alternatives change only the highest of the 100 scenarios (level 0.995); the knot lies where stated.
- No separate verifier recomputes the per-row values (that would mean solving the optimizer again); the anchor is the self-checks above. The means below
  are in R3-T12b_tail_means_B.csv (tail_means.py, 900a497), recomputed with plain loops by verify_tail_means.py: 96 numbers, largest relative
  difference 3.7e-06, self-test 3 of 3 (04_results/logs/R3-T12b_verify_tail_means.log; audit of cycle 2, C2-04).

## Results by the rule (means over the five traces)

| Deadline | Scenario | Tail | Capacity changed (% of epochs) | Mean capacity change | 95th pct of absolute change | Estimated cost | Closed-loop cost | Violating windows |
|---|---|---|---|---|---|---|---|---|
| 12 s | new spike | cut | 80.9 | −0.09% | 12.7% | −0.56% | +0.12% | −0.09 points |
| 12 s | new spike | ×3 | 90.4 | +0.21% | 12.4% | +1.13% | −0.07% | −0.03 |
| 12 s | stationary | cut | 82.3 | −0.14% | 12.3% | −0.55% | −0.41% | +0.09 |
| 12 s | stationary | ×3 | 90.5 | +0.11% | 12.4% | +1.10% | −0.28% | +0.03 |
| 14.5 s | new spike | cut | 80.9 | −0.09% | 12.7% | −0.56% | +0.13% | −0.03 |
| 14.5 s | new spike | ×3 | 90.4 | +0.21% | 12.4% | +1.13% | −0.07% | +0.03 |
| 14.5 s | stationary | cut | 82.4 | −0.14% | 12.3% | −0.55% | −0.41% | 0.00 |
| 14.5 s | stationary | ×3 | 90.5 | +0.11% | 12.3% | +1.10% | −0.29% | +0.03 |

Memory never changed (0% of epochs in every row).

**Rule step 2:** the tail matters if either alternative changes the closed-loop cost by more than 2% or violating windows by more than 0.5 points on
average over traces at either deadline. Largest cell: 0.41% and 0.09 points; largest single week: 1.81% and 0.45 points. **Reading: "the extrapolated
tail does not change the results on these traces."**

Descriptive: the capacity changes in most epochs partly because the grid of capacity levels runs from half the smallest to 1.15 times the largest
scenario (prism_repro/optimizer.py), so a different top scenario moves every nonzero level; the changes are small and of both signs.

## R2-Min-08: second count of the quantile crossings (R3-T11)
verify_crossing.py (1a86e22, separate counting code; shares only the seeded forecaster training) at 05:23-05:24Z: 200 numbers compared with
R3-T11_quantile_crossing.csv (25 trace-scenario-weeks recounted), 0 differences, exit 0; self-test at 05:24Z on a copy with two planted errors (an epoch
count +1, a crossing size ×1.001): both found, exit 1. The two columns that compare with sorting were not recomputed then; since the audit of cycle 2
(C2-04) they are, with the script's own quantile function and offset (eff244a, 68e385b): 250 numbers, all ten numeric columns, 0 differences, at
06:58Z; self-test with three planted errors (one in each sorting column, one count): all found.

## Limits
- Five development traces, Configuration B, two scenarios, PRISM's selected budgets only; two alternative tails.
- The estimated and closed-loop cost changes are per week; intervals across traces are not computed (the rule reads means over traces).

## Use
- Register: Section IV-C (ER-305); new Section S19a with Tables R3-T11 and R3-T12 (ER-940).
- Tracker: R2-Min-07 Partially fixed until the audit of cycle 2; B6's gates.
