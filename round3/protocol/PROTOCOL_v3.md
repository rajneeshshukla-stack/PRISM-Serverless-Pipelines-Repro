# PROTOCOL_v3: held-out evaluation of PRISM under Configuration B

**Version 3.0.** Written before any trace named here was generated or simulated. This file is frozen by the commit that the
tag `protocol-v3-frozen` names; its hash, the hashes of the files it refers to, the commit and the time are in
`PROTOCOL_FREEZE_MANIFEST.json`, not here. It is never edited after the freeze. Corrections are dated files
`PROTOCOL_v3_AMENDMENT_<n>.md` that say what changed, why, and which results lose their confirmatory status.

Machine-readable design: `round3/plans/confirmatory_B.json` (and `confirmatory_A.json` for section 9). Where this text and a plan
file differ, the plan file is what runs, and the difference is a deviation to be logged.

## 1. Questions and primary comparisons

The evaluation asks whether PRISM costs less, the same or more than simpler rules that are tuned as carefully, at what
compliance, when the execution model has correlated stage times. No direction is predicted as a success criterion: a result
against PRISM is reported in the same place and form as one for it.

| ID | PRISM against | What the comparator is |
|---|---|---|
| **C1′** | QuantProv-q90 | Offset-scaled quantile rule: capacity from the calibrated q0.9 forecast times a scale *a*; memory size chosen on validation |
| **C2′** | Reactive | Target tracking on observed peak concurrency with target utilisation *u*; memory size chosen on validation |
| **C3′** | MemAdapt-q90 | The offset-scaled quantile rule at the smallest size whose warm miss probability is at most 0.5% |

Each is evaluated at two deadlines, 14.5 s and 12 s: **six primary comparisons, one family of tests**.

Known before the freeze, from the latency model and development traces: at both deadlines MemAdapt-q90's rule selects 2048 MB,
and QuantProv-q90 tuned over sizes is expected to select 2048 MB too. The two then provision identically, so C1′ and C3′ may
coincide on most traces and would then be one finding, not two.
Also known, from the five development traces run through this pipeline before the clock features were rounded (section 3; Configuration B): PRISM's selected setting cost 27% (14.5 s) and 15% (12 s) more than the quantile rule's and
violated fewer windows, and cost 25% and 35% less than Reactive's. The held-out evaluation tests whether this holds; it does not start from ignorance.

PRISM is the published controller (Erlang-B at the mean load, δ = 0.1, published fallback, smoothing, memory decided hourly).
What every policy may see and set is the same except where the table says otherwise: decisions every 5 minutes from telemetry up to 5*k* − 2, capacity per stage in whole environments
without a cap, the same activation lag of 2 minutes, the same arrivals and random draws.

| Policy | Reads | Sets |
|---|---|---|
| PRISM, PRISM+screen | calibrated quantiles q0.1-q0.99, overflow and cold-start counts, prices, latency model | capacity every epoch; one memory size for all stages every hour |
| QuantProv-q90 | calibrated q0.9 | capacity every epoch; memory fixed for the week on validation |
| MemAdapt-q90 | calibrated q0.9, latency model | capacity every epoch; memory by its rule |
| Reactive | observed peak concurrency of the last five visible minutes | capacity every epoch; memory fixed for the week on validation |
| PredHead+S | median forecast (no offset) | capacity every epoch; memory fixed for the week on validation |

The variant PRISM+screen is a separate method (section 8). Smoothed headroom (PredHead+S, memory chosen on validation) is
reported as a further comparator, outside the primary family.

## 2. Execution configurations

| Ingredient | Configuration A | Configuration B | Source for B |
|---|---|---|---|
| Stage times of one record | independent | correlated: log time = 0.30·(√ρ·z_record + √(1−ρ)·z_stage) − 0.045, **ρ = 0.998** | Property of the synthetic workload (every stage's work is proportional to document length). ρ is the shared-variance share 1 − (0.0144/0.30)² estimated from 34 records (`p2_dependence_20261124`). The measured correlation of log stage times was 0.996 |
| Execution time by memory | Eq. (2), α = 0.5 | measured factors per stage and size, relative to 1024 MB (`calibration_20261124/exec_factor_measured.json`) | 20,992 AWS Lambda invocations, 22 Nov 2026 |
| Start-up | mean 6 s at 1024 MB, Eq. (3), not truncated | mean 6 s at every size, log-normal shape 0.30, **truncated at 10 s** (mean 5.82 s) | Declared, not measured. It includes the platform initialisation measured at 114-116 ms (median); nothing is added for it |
| All other constants | Supplementary Table S1 | the same | assumed or declared |

Both use the closed-loop event-level simulator: before epoch *k* a policy sees telemetry of minutes up to 5*k* − 2 only. B is a second
configuration, not a calibration of A. The primary evaluation uses B.

## 3. Traces, split and calibration start

- **Traces:** 40 new synthetic traces from the published generator with its published settings (`WorkloadParams()` defaults), scenarios
  stationary, growth, bursty and new spike. Seeds: `numpy.random.SeedSequence(20261209).generate_state(40, uint32)`, listed in
  `round3/protocol/seeds_v3.json`. No seed was used before (earlier seeds: 7, 101-165, 201-205, 301-310).
- **Not eligible as fresh evidence:** traces 101-130 and every other trace already inspected. 101-105 are development traces; 106-130 keep
  their historical status as the Round-2 held-out set of Configuration A.
- **Split, the same for every method (R2-Maj-08):** forecasters are fitted on days 1-11. The conformal offset starts at zero and is replayed over
  days 12-14, which the forecaster has not seen. Validation is days 15-21, test days 22-28. Every method that uses the offset (PRISM,
  PRISM+screen, QuantProv-q90, MemAdapt-q90) therefore enters validation with a warmed offset and carries it into the test week, as in operation.
  PRISM's cold-hit estimate restarts from its prior at the beginning of each week, in validation and test alike.
- **Forecaster:** the published one (features, models, settings), with one numerical change for every method that forecasts: sine and cosine of the time of day are rounded to 12
  decimals (`clock_decimals = 12`). The mathematical libraries of Windows and Linux differ in the last bit of these two columns, which was enough to train different trees; rounded, the
  forecasts are the same on both (R2-Maj-22). The change was made before the freeze and was not chosen for its effect on any result.
- **Why 40 traces.** On the five development traces, the paired differences of the primary comparisons had standard deviations of 2.5-4.5% (12.4% for C1′ and C3′ at 12 s) in cost
  and 0.2-0.6 points (1.5 points for C1′ and C3′ at 12 s) in violating windows. With 40 traces the expected half-widths of the 95% intervals are 0.8-1.5% (4.0%) and 0.07-0.19 points
  (0.49 points): 40 is the smallest of 25, 30, 40 and 50 at which the expected half-width of every compliance interval is below the 0.5-point margin
  (`round3/protocol/precision_from_development_traces.csv`). For C1′ and C3′ at 12 s it is 0.49 points, so similar compliance could be shown there only with a mean difference close
  to zero. The number does not change after the freeze. The standard deviations come from the pilot, whose forecasts predate the rounding above, and five traces estimate a standard
  deviation poorly, so these are planning values.

## 4. Tuning on the validation week

- **Cost used for selection:** the extended cost, central values (section 5), for every family.
- **Rule:** the cheapest setting whose violating-window rate is at most 2%; if none qualifies, the least violating. Ties: lower rate (or cost),
  then smaller memory, then the more conservative parameter.
- **Grids and ladders:**

| Family | Parameter | Grid | Ladder down (hard limit) | Ladder up (hard limit) | Memory sizes |
|---|---|---|---|---|---|
| PRISM, PRISM+screen | ε | 0.005, 0.01, 0.02, 0.03, 0.05, 0.08 | 0.003, 0.002, 0.001 | 0.1, 0.15, 0.2, 0.3, 0.5 | chosen hourly by the controller among 512, 1024, 2048, 3008 MB |
| QuantProv-q90 | *a* | 0.6 to 1.5 by 0.1 | 0.5 to 0 by 0.1 (0 is on-demand execution) | 1.6 to 3.0 by 0.1 | 1024, 2048, 3008 MB |
| MemAdapt-q90 | *a* | as QuantProv-q90 | as QuantProv-q90 | as QuantProv-q90 | its own rule |
| Reactive | *u* | 0.40 to 0.90 by 0.05 | 0.35 to 0.10 by 0.05 | 0.95 to 4.0 by 0.05 | 1024, 2048, 3008 MB |
| PredHead+S | *h* | 1.0 to 2.0 by 0.1 | 0.9 to 0 by 0.1 (0 is on-demand execution) | 2.1 to 4.0 by 0.1 | 1024, 2048, 3008 MB |

- **Expansion, one rule for every family (R2-Maj-17):** each memory size is tuned on its own. If the selected value is the smallest or largest value run at
  that size, the next ladder value on that side is run and the rule applied again, until the choice is interior or the ladder ends. The rule then picks
  among all settings of all sizes. A choice left on a hard limit is reported as such. 512 MB is not a comparator size: its warm miss probability is 69% at
  14.5 s and 88% at 12 s.
- **Skipping sizes:** a size is not run if it cannot hold the selection: it exceeds the 2% target even if every record were fully warm, or its executions
  alone, at the cheapest possible rate, cost at least as much as a compliant setting already found. Both are bounds, so the selection is unchanged
  (`round3/tests/test_tuning.py`).
- **Lock:** after validation the driver writes `selection_lock.json` with the SHA-256 of every trace's `selection.json`. The lock is committed before any test week is simulated; the
  test stage runs only with `--lock=<its hash>`, refuses a selection that differs from the lock, and records the hashes of the lock, the selection and the forecast file in every test
  week's output.
- **References, not tuned and not compared statistically:** every test week also runs QuantProv-q90 at 1024 MB (*a* = 1), Reactive at 1024 MB (*u* = 0.6) and on-demand execution at 1024 and
  2048 MB. They document what the fixed-1024 MB comparators of Round 2 do in Configuration B.

## 5. Outcomes

- **Record:** one pipeline execution. It is on time if its end-to-end latency is at most the deadline. It belongs to the 15-minute window in which it *enters*
  the pipeline, also if it completes in a later one; records still running at the end of the week are followed to completion.
- **Window:** violating if fewer than 99% of its records are on time. An empty window counts as compliant and stays in the denominator (672 windows a week).
  There is no minimum volume; the number of empty windows and of windows below 100 records is reported.
- **Compliance endpoint:** a trace's violating-window rate, the mean over its four test weeks, in percent; differences in percentage points. Also reported:
  weeks at or below the 2% target.
- **Cost endpoint:** a trace's mean weekly cost over its four test weeks under the **extended billing model**, central values. The same post-processing applies to
  every policy's schedule and usage (`round3/prism_r3/billing.py`). Prices: the published model's list (US East, N. Virginia); rules read 9 Dec 2026.

| Charge added to Eqs. (8)-(9) | Lower | Central | Upper |
|---|---|---|---|
| Capacity before an added environment is usable (billed from enabling) | 60 s | 120 s | 300 s |
| Initialisation of each added environment, rate | provisioned duration price | on-demand price | on-demand price |
| Recycling: one initialisation per provisioned environment every | never | 8 h | 2 h |
| Rounding of each invocation up to 1 ms | 0 | 0.5 ms | 1 ms |

  A memory change adds the whole new pool. The pool present at the start of a week is not charged. Every comparison is also reported at the lower and upper
  values and under the published model; a conclusion that does not hold at all four is called billing-sensitive. Orchestration charges are reported
  separately. All costs are modelled, not invoices.

## 6. Primary analysis

- **Unit:** the trace. Windows, epochs and records of a trace are never treated as independent.
- **Estimands:** the mean over traces of 100·(cost_PRISM / cost_comparator − 1), and of the difference in violating-window rates. The percentage difference of the
  two mean costs is reported beside the first.
- **Intervals:** two-sided 95% *t* intervals over traces; a percentile bootstrap over traces (10,000 resamples, seed 20261209) is reported beside them.
- **Decisions, per comparison and deadline:**
  - *cost difference*: the 95% interval excludes 0;
  - *cost equivalence*: the 95% interval lies inside ±2% (two one-sided *t* tests, each at 2.5%);
  - *compliance difference* and *similar compliance*: the same with ±0.5 points;
  - a cost difference is called "at similar compliance" only if similar compliance is shown; otherwise the result is a cost-compliance trade-off and neither
    method is called cheaper for the same service.
  An interval that includes 0 is not evidence of equivalence.
- **Rounding:** decisions use unrounded values. Reported: costs in USD to one decimal, percentages and points to two decimals.
- **Margins.** ±2%: on the development traces, moving from the lower to the upper billing values alone shifts the paired differences by 1 to 3 points, so an operator could not act on a
  smaller difference; it is also the margin of the Round-2 protocol. ±0.5 points: a quarter of the 2% target, and 3.4 windows of a 672-window week; below it, the estimate moves with a few bursts.
- **Multiplicity (R2-Maj-24):** the six primary comparisons are one family. The unadjusted intervals are primary. Holm-adjusted *p* values are reported per endpoint
  and over both endpoints, and Bonferroni intervals with joint 95% coverage, as a sensitivity analysis. A difference is shown if its (adjusted) *p* is below 0.05; an equivalence, or
  similar compliance, if the larger of its two one-sided (adjusted) *p* values is below 0.025. Every decision that the adjustment reverses is named.

## 7. Costs at matched compliance (R2-Maj-16)

Every trace's test weeks also run the grids of the plan's `frontier`: PRISM at ε from 0.001 to 0.08, and QuantProv-q90 (*a* 0 to 2.0), Reactive (*u* 0.5 to 2.0) and PredHead+S (*h* 0.2
to 4.0) at 2048 MB, because 1024 MB cannot comply in Configuration B and 3008 MB is dearer and no faster. Per trace and family, the
undominated points (mean cost, mean violating rate) form a frontier; costs between neighbouring points are interpolated linearly, never extrapolated below the
lowest rate reached.
1. At **PRISM's own rate**: the comparator's cost at the rate PRISM's selected setting attained on that trace. One PRISM setting meets a frontier drawn with knowledge of the test
   weeks, so chance favours the comparator.
2. At **fixed rates** of 0.25, 0.5, 1.0, 1.5 and 2.0%: both families from their frontiers, the symmetric comparison. Below the lowest rate on a family's frontier no cost is given; above
   the highest, the cost of its last (cheapest) setting applies; in between, costs are interpolated linearly.
A comparison is made only if both families reach the rate on at least 80% of traces; otherwise the absence of a common operating region is the result.
The frontier settings are fixed here, not chosen from test outcomes; these analyses are prespecified and secondary, and are reported at all four billing levels of section 5.

## 8. Secondary and diagnostic analyses (prespecified)

Code: `round3/analysis/confirmatory.py`, `round3/analysis/diagnostics.py`. Estimates and intervals are emphasised; none of these changes a primary decision.
1. **PRISM+screen** (R2-Maj-07, 12): sizes with a warm miss probability at or above min(1%, ε) leave the search; if none is left, the size with the lowest warm risk at
   its cost-minimal capacity; otherwise the published fallback. Tuned like PRISM. Compared with PRISM as in section 6.
2. **PRISM against PredHead+S**, as in section 6.
3. **Risk model** (R2-Maj-06): predicted against observed deadline risk of each 5-minute epoch of PRISM's selected runs. Three predictions: the value the constraint bounds (at the 0.895 demand
   level), the mean over the demand scenarios, and the model at the realised arrivals (which removes forecast error). Bins of predicted risk with edges 0, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10 and
   100%; observed risk is late records over records entering in the epoch; calibration error is the record-weighted mean absolute difference over bins. Miss probability given 0, 1 and 2 or more cold
   stages, also by load and by capacity (terciles within a week), memory size and demand phase.
4. **Fallback** (R2-Maj-12, R2-Min-11): epochs without a feasible candidate, by cause: *concurrency* (an allowed size has a warm miss probability within the budget, but no level of the grid is
   enough), *memory* (only another size would pass), *risk budget* (no size passes, the best meets the 1% allowance), *execution latency* (every size exceeds the allowance when warm).
5. **Erlang-B by demand phase** (R2-Maj-21): predicted against observed overflow. A minute is a burst minute if its arrivals are at least 1.5 times the median of the previous 60 minutes. An epoch is *burst
   onset* if it holds a burst minute and the previous epoch does not, *burst continuation* if both do, *burst recovery* if it holds none but one of the two previous epochs does, *scale-up* if none of these
   applies and total capacity rose by at least 5%, and *steady* otherwise. The rule reads arrivals and capacity, never overflow.
6. **Violating windows** by cause, the concentration of late records in time, and the effect of smoothing on the optimiser's cost estimate.
Intervals of 3-6 resample whole traces (2,000 draws, seed 20261210).

## 9. Configuration contrast (prespecified secondary)

The first 25 traces of the seed list, with the same split, rules and code, under Configuration A (`confirmatory_A.json`): selected settings on the four test weeks, without the
frontier. `round3/analysis/configuration_contrast.py` gives, for every comparison, PRISM's paired difference under A and under B on the same 25 traces and the per-trace change with its 95%
interval. It shows which conclusions depend on the execution configuration when nothing else differs. The configurations differ in three ingredients, so a difference is attributed to one of them
only through the separate one-ingredient-at-a-time runs on development traces.

## 10. Environment and platform check (R2-Maj-22)

- Windows 11, CPython 3.12.9, the packages of `round3/protocol/environment_lock_windows.txt` (with hashes), one thread per process, `PYTHONHASHSEED=0`; all random streams are
  seeded from the trace seed. The native engine is built from `round3/native/des_engine.c`; source and binary hashes are in the manifest. No container is used (Docker is not
  available).
- **Linux check:** the first three seeds of the list run again on Linux (WSL2 Ubuntu, the same package versions) from the seed to the test weeks, forecaster training included, and every output
  is compared (`round3/analysis/platform_check.py`). Expected: the same selections, decisions, costs and outcomes; calibrated quantiles may differ in the last bit. Any other difference is reported
  with its size. If decisions differ, the check passes only if, on every one of these traces, no primary paired difference moves by more than 1 percentage point in cost or 0.5 points
  in violating windows. It is not used for tuning or selection.
- **Provenance:** a forecast file is used only for the trace, split, lag, workload and forecasting code it was made for. Every stored result records the hashes of plan, code, engine
  binary and forecast file; a result is reused on resumption only if all of them match.

## 11. Exclusions, failures, stopping

- No trace, week, method or deadline is excluded for its outcome.
- A run that fails for a technical reason is repeated with the same inputs. If it fails twice, the trace is removed for every method: it is listed in the run folder's
  `excluded_traces.json` with both failed attempts and the reason, and the analysis reports it. No other file or option removes a trace.
- The number of traces is fixed. Results are analysed once, when all test weeks exist; the driver's log shows no cost or compliance of a test week, and the analysis script refuses to run if a trace, a
  week or the single version of plan and code is missing.
- A defect found after test results exist: keep the original code, outputs and results; log discovery, cause, effect and correction; rerun every method. A change of design
  after results exist is not a correction and loses confirmatory status.

## 12. Deviation log

`round3/protocol/DEVIATIONS_v3.md`, empty at the freeze.
