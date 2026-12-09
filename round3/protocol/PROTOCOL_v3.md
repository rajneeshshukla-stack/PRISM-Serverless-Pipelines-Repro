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

PRISM is the published controller (Erlang-B at the mean load, δ = 0.1, published fallback, smoothing, memory decided hourly).
The variant PRISM+screen is a separate method (section 8). Smoothed headroom (PredHead+S, memory chosen on validation) is
reported as a further comparator, outside the primary family.

## 2. Execution configurations

| Ingredient | Configuration A | Configuration B | Source for B |
|---|---|---|---|
| Stage times of one record | independent | correlated: log time = 0.30·(√ρ·z_record + √(1−ρ)·z_stage) − 0.045, **ρ = 0.998** | Property of the synthetic workload (every stage's work is proportional to document length). ρ is the shared-variance share 1 − (0.0144/0.30)² estimated from 34 records (`p2_dependence_20261124`). The measured correlation of log stage times was 0.996 |
| Execution time by memory | Eq. (2), α = 0.5 | measured factors per stage and size, relative to 1024 MB (`calibration_20261124/exec_factor_measured.json`) | 20,992 AWS Lambda invocations, 22 Nov 2026 |
| Start-up | mean 6 s at 1024 MB, Eq. (3), not truncated | mean 6 s at every size, log-normal shape 0.30, **truncated at 10 s** (mean 5.83 s) | Declared, not measured. It includes the platform initialisation measured at 114-116 ms (median); nothing is added for it |
| All other constants | Supplementary Table S1 | the same | assumed or declared |

Both use the closed-loop event-level simulator: before epoch *k* a policy sees telemetry of minutes up to 5*k* − 2 only. B is a second
configuration, not a calibration of A. The primary evaluation uses B.

## 3. Traces, split and calibration start

- **Traces:** {N} new synthetic traces from the published generator with its published settings (`WorkloadParams()` defaults), scenarios
  stationary, growth, bursty and new spike. Seeds: `numpy.random.SeedSequence(20261209).generate_state({N}, uint32)`, listed in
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
- **Why {N} traces.** {PRECISION}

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
- **Lock:** every selection is written to disk, hashed and committed before any test week is simulated.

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
- **Margins.** ±2%: about the size of what the billing model leaves open between policies, so smaller differences could not be acted on; it is also the margin of
  the Round-2 protocol. ±0.5 points: a quarter of the 2% target, and 3.4 windows of a 672-window week; below it, the estimate moves with a few bursts.
- **Multiplicity (R2-Maj-24):** the six primary comparisons are one family. The unadjusted intervals are primary. Holm-adjusted *p* values are reported per endpoint
  and over both endpoints, and Bonferroni intervals with joint 95% coverage, as a sensitivity analysis; a decision that changes is named.

## 7. Costs at matched compliance (R2-Maj-16)

Every trace's test weeks also run the grids of the plan's `frontier` (PRISM; QuantProv-q90, Reactive and PredHead+S at 2048 MB). Per trace and family, the
undominated points (mean cost, mean violating rate) form a frontier; costs between neighbouring points are interpolated linearly, never extrapolated below the
lowest rate reached.
1. At **PRISM's own rate**: the comparator's cost at the rate PRISM's selected setting attained on that trace. One PRISM setting meets a frontier drawn with knowledge of the test
   weeks, so chance favours the comparator.
2. At **fixed rates** of 0.25, 0.5, 1.0, 1.5 and 2.0%: both families from their frontiers, the symmetric comparison. Above the rate of a family's cheapest setting its cost stays at that
   setting's cost: PRISM has no setting that gives up more compliance for a lower cost.
A comparison is made only if both families reach the rate on at least 80% of traces; otherwise the absence of a common operating region is the result.
The frontier settings are fixed here, not chosen from test outcomes; these analyses are prespecified and secondary.

## 8. Secondary and diagnostic analyses (prespecified)

Code: `round3/analysis/confirmatory.py`, `round3/analysis/diagnostics.py`. Estimates and intervals are emphasised; none of these changes a primary decision.
1. **PRISM+screen** (R2-Maj-07, 12): sizes with a warm miss probability at or above min(1%, ε) leave the search; if none is left, the size with the lowest warm risk at
   its cost-minimal capacity; otherwise the published fallback. Tuned like PRISM. Compared with PRISM as in section 6.
2. **PRISM against PredHead+S**, as in section 6.
3. **Risk model** (R2-Maj-06): predicted against observed deadline risk per epoch, in fixed bins, for three predictions (constraint, expected, at realised
   demand); miss probability given 0, 1 and 2 or more cold stages, by load, capacity (terciles within a week) and memory.
4. **Fallback** (R2-Maj-12, R2-Min-11): frequency and cause: concurrency, memory, risk budget or execution latency.
5. **Erlang-B by demand phase** (R2-Maj-21): steady, scale-up, burst onset, continuation, recovery, by the rule in `diagnostics.py`, which reads arrivals and
   capacity only.
6. **Violating windows** by cause, the concentration of late records in time, and the effect of smoothing on the optimiser's cost estimate.
Intervals of 3-6 resample whole traces.

## 9. Configuration contrast (prespecified secondary)

The first 25 traces of the seed list, with the same split, rules and code, under Configuration A (`confirmatory_A.json`): selected settings on the four test weeks, without the
frontier. It shows which conclusions depend on the execution configuration when nothing else differs. The configurations differ in three ingredients, so a difference is attributed to one of them
only through the separate one-ingredient-at-a-time runs on development traces.

## 10. Environment and platform check (R2-Maj-22)

- Windows 11, CPython 3.12.9, the packages of `round3/protocol/environment_lock_windows.txt` (with hashes), one thread per process, `PYTHONHASHSEED=0`; all random streams are
  seeded from the trace seed. The native engine is built from `round3/native/des_engine.c`; source and binary hashes are in the manifest. No container is used (Docker is not
  available).
- **Linux check:** the first three seeds of the list run again on Linux (WSL2 Ubuntu, the same package versions) from the seed to the test weeks, forecaster training included, and every output
  is compared (`round3/analysis/platform_check.py`). Expected: the same selections, decisions, costs and outcomes; calibrated quantiles may differ in the last bit. Any other difference is reported
  with its size. If decisions differ, the check passes only if no primary paired difference of these traces moves by more than 1 percentage point in cost or 0.5 points in violating
  windows. It is not used for tuning or selection.

## 11. Exclusions, failures, stopping

- No trace, week, method or deadline is excluded for its outcome.
- A run that fails for a technical reason is repeated with the same inputs. If it fails twice, the trace is removed for every method and reported.
- The number of traces is fixed. Results are analysed once, when all test weeks exist; the driver's log shows no cost or compliance of a test week.
- A defect found after test results exist: keep the original code, outputs and results; log discovery, cause, effect and correction; rerun every method. A change of design
  after results exist is not a correction and loses confirmatory status.

## 12. Deviation log

`round3/protocol/DEVIATIONS_v3.md`, empty at the freeze.
