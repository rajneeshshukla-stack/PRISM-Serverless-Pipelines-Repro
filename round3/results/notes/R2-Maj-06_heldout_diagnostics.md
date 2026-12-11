# Held-out diagnostics, Configuration B (R2-Maj-06, R2-Maj-07, R2-Maj-12, R2-Maj-21, R2-Min-10, R2-Min-11, R2-Min-12)

**Evidence class:** prespecified secondary and diagnostic analyses (PROTOCOL_v3, section 8) of PRISM's selected runs in the held-out evaluation: 40 traces x 4 test weeks
x 2 deadlines, 322,560 five-minute epochs and 1.11 billion records per deadline, closed-loop event-level simulator, Configuration B. None of these changes a primary decision.
**Tables:** `R3-D_reliability.csv`, `R3-D_cold_start_strata.csv`, `R3-D_cold_stages_per_record.csv`, `R3-D_fallback_causes.csv`, `R3-D_fallback_by_trace.csv`,
`R3-D_erlang_b_by_phase.csv`, `R3-D_violating_window_causes.csv`, `R3-D_late_record_concentration.csv`, `R3-D_smoothing.csv`, `R3-D_intervals.csv`, `R3-D_window_volume.csv`.
**Figure:** `R3-F3_risk_reliability`. **Code:** `round3/analysis/diagnostics.py` (frozen), run once from the pinned checkout at 460e662. All intervals are percentile intervals
of ratios of sums over whole resampled traces (2,000 draws, seed 20261210).

## Risk model: predicted against observed deadline risk (R2-Maj-06)
Observed risk = late records / records entering the epoch; predictions are record-weighted; calibration error = record-weighted mean absolute difference over the frozen bins.

| Deadline | Observed | Value the constraint bounds (0.895 demand level) | Mean over demand scenarios | Model at the realised arrivals |
|---|---|---|---|---|
| 12 s | 0.242% [0.236, 0.248] | 2.77% (error 2.53 points) | 1.17% (0.93) | 0.52% (0.28) |
| 14.5 s | 0.060% [0.057, 0.063] | 0.59% (0.53) | 0.24% (0.18) | 0.10% (0.04) |

- All three predictions overstate the risk on average. The bound is meant to (it is evaluated at the 0.895 demand quantile); the model at the realised arrivals, which removes
  forecast error, still overstates it about twofold, most in the upper bins (12 s, bin 2-5%: predicted 3.16%, observed 1.21%).
- **By cold stages per record** (`R3-D_cold_start_strata.csv`): miss probability with no cold stage 0.119% (model 0.124%) at 12 s and 0.011% (0.014%) at 14.5 s; with one cold
  stage 32.0% (32.0%) and 6.92% (6.95%) — the model is accurate for these. With **two or more** cold stages the observed miss probability is 98.2% at 12 s and 84.2% at 14.5 s,
  while the model gives these records the one-stage value (32.0% and 6.95%). Such records are 0.035% of all records but carry 14.2% (12 s) and 49.2% (14.5 s) of late records.
  Cold stages cluster within a record: two, three and four cold stages occur 2.3, 12 and 61 times as often as independent stages would give (`R3-D_cold_stages_per_record.csv`).
- By load, capacity (terciles within a week), memory (2048 MB only: PRISM never chose another size) and demand phase the model overstates the risk in every stratum,
  least at burst onset at 14.5 s (observed 0.158%, model 0.169%) and most during burst continuation at 12 s (0.25% vs 1.62%).

## Fallback and the risk budget (R2-Maj-12, R2-Min-11)
- **No fallback:** 0 of 645,120 epochs (both deadlines) lacked a feasible candidate, so the cause breakdown (concurrency, memory, risk budget, execution latency) is empty.
- The risk budget set the capacity in 0.019% of epochs on average (largest trace 0.22%): almost always the chosen capacity was the unconstrained cost minimum at 2048 MB.

## Erlang-B by demand phase (R2-Maj-21)
Phase rule frozen before the results (PROTOCOL_v3 8.5; it reads arrivals and capacity, never overflow). Relative error of predicted against observed overflow, 12 s
(the 14.5 s values differ by less than 0.05 points):

| Phase | Epochs | Observed overflow | Erlang-B, optimiser's load | Erlang-B, each stage's arrivals | Optimiser's forecast-based prediction |
|---|---|---|---|---|---|
| steady | 35.3% | 1.85% | +2.3% | +1.1% | +381% |
| scale-up | 3.7% | 1.48% | +2.3% | +1.0% | +606% |
| burst onset | 19.6% | 5.00% | +0.6% | −2.3% | +66% |
| burst continuation | 3.6% | 10.8% | −0.1% | −0.8% | −24% |
| burst recovery | 37.6% | 0.65% | +2.0% | +0.9% | +638% |
| all | 100% | 2.85% | +0.9% | −1.0% | +159% |

Given the realised load, Erlang-B predicts overflow within 2.3% (relative) in every phase. The error of the optimiser's own prediction comes from its demand forecast:
it overstates overflow severalfold outside bursts and understates it by 24% during burst continuation. Burst onset and continuation hold 23% of epochs and 71% of overflow.

## Violating windows (R2-Maj-07) and smoothing (R2-Min-10)
- 98.5% [97.8, 99.1] (12 s) and 99.6% [99.1, 100] (14.5 s) of violating windows had cold starts while demand exceeded the level the constraint covers; the rest had cold starts
  with demand within it; none was caused by warm latency alone. 99.0% and 99.6% of violating windows contain a burst minute. No test week had more than 1% late records overall.
- Scale-in smoothing raised the optimiser's capacity in 57.3% [57.1, 57.6] of epochs at both deadlines and raised the optimiser's estimated weekly cost by 3.82% [3.70, 3.96].
- Window denominators (R2-Min-12): no window is empty or below 100 records; the smallest has 2,243 records, the medians are 8,579-11,204 by scenario.

## Independent recomputation and development runs (added in cycle 2)
- **Held-out tables recomputed** (audit of cycle 1, F-03): `round3/analysis/verify_diagnostics.py` (commit cdec666; a second implementation importing nothing from
  diagnostics.py; model constants as inputs) reproduces all eleven `R3-D_*` tables: 1,710 numbers, largest relative difference 4.84e-06
  (`04_results/logs/R3-D_verify_diagnostics.log`).
- **Development runs** (R2-Maj-06 [reviewer request removed]): the frozen diagnostics.py run once on `03_runs/dev_B` (traces 101-105,
  Configuration B; development, exploratory) -> `R3-Ddev_*` (log `R3-Ddev_dev_B.log`), recomputed independently (1,417 numbers, largest relative difference 4.60e-06).
  The development runs repeat the held-out pattern. At 14.5 s the risk at the realised arrivals is 0.105% against 0.064% observed (held-out 0.101% / 0.060%); at 12 s
  0.542% against 0.250% (held-out 0.524% / 0.242%); calibration errors 0.040 and 0.291 points (held-out 0.041 / 0.282). Records with no cold stage: 0.011% (14.5 s) and 0.120%
  (12 s) observed against 0.014% and 0.124% modelled; with two or more cold stages 84.6% and 98.2% observed against 7.0% and 32.0% modelled, the same
  under-prediction as on the held-out traces. Erlang-B at each stage's arrivals within 2.2% of the observed overflow in every phase (phase totals).
- **Memory strata (dev_A, `R3-DdevA_*`):** PRISM ran at 2048 MB in every epoch of the held-out runs and of dev_B. The development run dev_A (Configuration A; run
  21:25Z, 20/20 test weeks, 0 failures; diagnostics run once from r3_runner with dev_B's forecasts, log `R3-DdevA_dev_A.log`; recomputed independently, 1,548 numbers,
  largest relative difference 4.60e-06) has PRISM at 1024 MB in 99.6% of epochs at 14.5 s. At 1024 MB the model is accurate for records with no cold stage (0.220% observed,
  0.216% modelled) and with one (52.6%, 53.1%) and underestimates those with two or more (99.6% against 53.1%); at 12 s (2048 and 3008 MB) likewise (0.046% / 0.044%;
  43.3% / 43.4%; 99.3% against 43.4%). Overall the model at the realised arrivals predicted 0.657% against 0.303% observed at 14.5 s and 0.378% against 0.108% at 12 s.
  Under Configuration A the risk budget set PRISM's capacity in 99.5% (14.5 s) and 99.96% (12 s) of epochs (`R3-DdevA_fallback_by_trace.csv`), against 0.02% of epochs in
  the held-out runs under Configuration B: with 1024 MB's warm miss close to the budget, the chance constraint binds; at 2048 MB it rarely does.
