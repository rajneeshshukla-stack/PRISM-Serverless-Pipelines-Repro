# Reading rules of cycle 3: the Configuration A sweeps (D-023)

Committed under D-029 before any run of the plans below starts: no output of dev_A_startup_*, huawei_A, dev_A_recalibration or dev_A_bursts_* exists at
this commit. Every result is development evidence (development traces 101-105; for huawei_A, the arrival series 201-205), read through estimates and 95% t
intervals over traces. No decision is drawn and no held-out trace is used.

## What was known when these rules were written

Configuration A's anchor run (sweeps/dev_A) and its one-ingredient runs were read in cycle 2 (Table R3-T17): at 14.5 s with the default 6 s start-up, PRISM's
cost against QuantProv-q90 under Configuration A was +6.5% [-1.1, +14.1]. The Configuration B versions of the four studies were read in cycle 2 (R3-T16, R3-T18,
R3-T19, R3-T21). These rules were written with that knowledge. None of them was adjusted after any output of the plans it governs existed.

## Configuration, plans and runs

- **Configuration A** is CONFIG_A in round3/prism_r3/runs.py, the defaults of PipelineConfig at 460e662:
  - independent stage times (exec_common_frac 0);
  - the assumed memory scaling of Eq. (2) (exec_scaling "eq2");
  - application start-up log-normal with mean init_mean_1024 at 1024 MB (default 6 s) and shape 0.30, scaled with memory by Eq. (3) (init_scaling "eq3",
    non-scaling share 0.7), not truncated (init_max_s None).
- **Plans**, committed at 460e662 (tag protocol-v3-frozen); SHA-256 of each file, first 16 hex digits:

| Plan | SHA-256 |
|---|---|
| dev_A_startup_05 | 0306d630b4f3d4cd |
| dev_A_startup_10 | ea133f1f288ab1d5 |
| dev_A_startup_20 | 9307f2ceb7775586 |
| dev_A_startup_30 | 8f9a71f0fc87ed35 |
| dev_A_startup_45 | 320411624a7b1fd4 |
| dev_A_startup_80 | 826825a274f31f29 |
| huawei_A | b41445c1946f59d6 |
| dev_A_recalibration | a9d5b8a9f80c8780 |
| dev_A_bursts_six_hourly | 02f45cbc8ed9608d |
| dev_A_bursts_early_week | 1eaadccfad7314ce |
| dev_A | e08268ce4e6332d6 |

- **Runs.** The frozen runner (a worktree at 460e662, clean) executes round3/plans/run_studies.py with the plans in the order below, one plan at a time. It
  runs under the memory guard (2 workers, minimum 2), which pauses under memory pressure and restarts the same command; finished runs are reused with the same
  inputs.
  - Forecasts depend on the arrivals only, not on the configuration. As in the cycle-2 sweeps, the start-up and recalibration plans (published workload,
    warmed split) reuse dev_B's stored forecasts (--forecasts); huawei_A and the burst plans make their own.
- **Order.** Start-up first, because it is the sweep most likely to change a conclusion: dev_A_startup_05, _10, _20, _30, _45, _80; then huawei_A,
  dev_A_recalibration, dev_A_bursts_six_hourly, dev_A_bursts_early_week.
- **Completeness.**
  - Every planned test week must be present.
  - A failed run is reported, never dropped and never replaced by another seed.
  - No plan, seed, grid, deadline or family is changed after a run starts.
  - Any deviation is recorded in round3/protocol/DEVIATIONS_v3.md before the affected outputs are read.

## Analysis

- **Scripts.** The same as for the Configuration B versions: summarise_sweep.py (start-up, Huawei), recalibration_study.py and bursts_study.py, at the commit
  recorded in each log. If a script needs a change to read a Configuration A plan (one deadline instead of two, for example), the change is committed and named
  in the log before its tables are written, and it changes no statistic.
- **Statistics,** as for Configuration B:
  - per trace, the mean over its test weeks, and paired differences over traces;
  - cost differences in percent of the comparator's cost, violating windows in percentage points;
  - 95% t intervals (four degrees of freedom for five traces);
  - no p-value decides anything.
- **Independent recomputation.** Every table is recomputed by separate code (verify_sweep.py, verify_recalibration.py, verify_bursts.py) before it is read.
  That code's self-test must detect planted errors.
- **Naming.** "Configuration A" and "Configuration B" only.

## Rules quoted unchanged from the cycle-2 readings

**Start-up reading** (R3-T16; 2026-12-09 22:55Z), rules (1)-(4):

(1) Comparable compliance: PRISM's difference in violating windows against a family lies within ±0.5 points (the protocol's margin) or favours PRISM; a family whose selected setting is cheaper but violates more windows is a trade-off, not a cost benefit. (2) Infeasible alternative: on-demand execution at a size whose violating windows exceed the 2% target is not an alternative, whatever its cost. (3) PRISM adds value at a level if, against each tuned family (QuantProv-q90, MemAdapt-q90, Reactive), its cost interval lies below 0 at comparable compliance; the operating region is the set of such levels, or none. (4) Break-even: the tested interval between adjacent levels where the sign of PRISM's mean cost difference against QuantProv-q90 changes, and, for provisioned concurrency itself, the interval where on-demand execution at the cheapest size first violates more than 2% of windows; if no sign change occurs, the result is 'no break-even in 0.5-8 s'. Both deadlines are reported.

**Readings of 2026-12-10 01:27Z:**

**C2, recalibration (R3-T18; R2-Maj-09; recalibration_study.py).** (1) At each deadline and each matched violating-window rate that both variants reach on at least 4 of 5 traces (the script's rule), recalibrated minus not-recalibrated cost: recalibration improves the attainable trade-off if the interval lies below 0 at one rate or more and above 0 at none; worsens it if above 0 at one or more and below 0 at none; only shifts the operating point if every common-rate interval lies within ±2% while the tuned selections differ by more than 0.5 points in violating windows; otherwise "not resolved on five development traces". (2) Rates reached by fewer than 4 traces of either variant lie outside the common region and are not compared. (3) The tuned selections (R3-T18c) are read with rule (1) of the R3-T16 reading. (4) Section VI-G, Table VI and Table S21 follow this reading.

**C5, unseen bursts (R3-T19; R2-Maj-18; bursts_study.py on dev_B_bursts_six_hourly and dev_B_bursts_early_week).** (1) Each tuned method's violating windows and cost per scenario (offsets of 15-240 min after a known spike, irregular, another day, none). (2) PRISM's advantage over an unsmoothed rule (its paired difference in violating windows) came from retained capacity if it is smaller by more than 0.5 points at 240 min than at 15 min; if the two differ by at most 0.5 points the runs show no sign of retained capacity (consistent with adaptation); if it is larger at 240 min, retained capacity does not explain it. (3) Smoothing: each rule against its unsmoothed twin per scenario. (4) The text separates adaptation from retained capacity accordingly; R2-Maj-18's other clauses follow the tables.

**C6, Huawei arrivals (R3-T21; R2-Maj-19; huawei_B).** (1) The five real arrival series under Configuration B in closed loop, every family tuned by the same rule; per series and pooled: cost, violating windows, weeks meeting the target; PRISM's paired differences against each family with intervals over the five series. (2) Read with rule (1) of the R3-T16 reading; with five series no decision is drawn. (3) The wording stays "arrival-pattern evidence": the series give arrivals, not the stage times or costs of those workloads.

## R3-T16A: start-up under Configuration A (R2-Maj-05, R2-Maj-25)

- **Levels.** Mean application start-up at 1024 MB of 0.5, 1, 2, 3, 4.5 and 8 s (plans dev_A_startup_*: Configuration A with init_mean_1024 overridden,
  scaled with memory by Eq. (3), not truncated), and 6 s = sweeps/dev_A (Configuration A's default).
- **Deadline.** 14.5 s only, because the Configuration A start-up plans hold one deadline; rule (4)'s "both deadlines" therefore reads "14.5 s". The 12 s results
  of sweeps/dev_A at 6 s are reported beside, as a single level.
- **Families.** Rules (1)-(4) apply with QuantProv-q90, MemAdapt-q90 and Reactive as the tuned families. The plans hold no PRISM+screen or PredHead+S, so at 6 s
  those two families of sweeps/dev_A are left out.
- **On-demand references.** The plans' references (on demand at 1024 and 2048 MB) are read under rules (2) and (4) now, not afterwards.
- **(5) Configuration dependence.**
  - If rule (3) finds no level under Configuration A, the conclusion "no start-up at which PRISM is cheaper than every tuned method" holds under both
    configurations.
  - If it finds one or more, the operating region under Configuration A is reported beside Configuration B's, and the texts that state the start-up result
    (ER-001's clause, ER-930, ER-608) must say that it depends on the configuration.

## R3-T21A: Huawei arrivals under Configuration A (R2-Maj-19)

- **Rules.** C6 rules (1)-(3), with Configuration A in place of Configuration B, at both deadlines. Static and Scheduled are read as the non-predictive
  families.
- **(4) Configuration dependence.** Per deadline, PRISM's paired cost difference against QuantProv-q90 under Configuration A is set beside R3-T21's under
  Configuration B.
  - "The same reading under both configurations" if both intervals include 0, or both exclude it with the same sign.
  - Otherwise, "the reading depends on the configuration".
- **Label.** As for R3-T21: development evidence, post hoc.

## R3-T18A: recalibration under Configuration A (R2-Maj-09)

- **Rules.** C2 rules (1)-(3), at 14.5 s (the plan's one deadline).
- **(4)** Section VI-G, Table VI and Table S21 follow the readings under both configurations.
- **(5) Closed-loop check of the submitted claim.**
  - The submitted claim (Section VI-G and Table VI; fast simulator, Configuration A, ε held at the validation-selected value): removing recalibration raises
    the violating-window rate (every scenario, every trace) while saving 7.1-12.3% of cost.
  - Table S21 (fast simulator; both variants tuned by the common rule; offset cold-started) gives the variant without recalibration 2.98% of windows at USD
    1,048.1, against PRISM's 1.78% at USD 1,150.1.
  - In closed loop, PRISM is compared with the variant without recalibration (the sign convention of R3-T18c), paired over the five traces.
  - **(5a) Operating points.** On each trace, at PRISM's validation-selected ε, both variants are read from their test frontiers. A trace whose selected ε lies
    outside the frontier grid (0.001-0.08) is named and left out, and the count is stated.
    - Confirmed in closed loop if PRISM's violating-window interval lies below 0 and its cost interval above 0.
    - Contradicted if either interval lies entirely on the other side of 0.
    - Otherwise, not resolved on five development traces.
  - **(5b) Tuned selections** (rule (3)).
    - Confirmed if PRISM's cost interval lies above 0 and it violates more than 0.5 points fewer windows.
    - If PRISM is costlier (interval above 0) while the violating windows differ by at most 0.5 points, the closed-loop result differs: recalibration is
      costlier at comparable compliance.
    - Any other pattern is reported as it is.
  - The texts say "confirmed in closed loop" only for a confirmed part; for any other part, they state how the closed-loop result differs.

## R3-T19A: unseen bursts under Configuration A (R2-Maj-18)

- **Rules.** C5 rules (1)-(4), at 14.5 s (the plans' one deadline).
- **(5) Configuration dependence,** on the irregular-burst scenario and on the 15- and 240-minute offsets. PRISM's paired differences against QuantProv-q90,
  in violating windows and in cost, under Configuration A are set beside R3-T19's at 14.5 s. For each quantity:
  - "The same reading under both configurations" if both intervals include 0, or both exclude it with the same sign.
  - Otherwise, "the reading depends on the configuration".
- **(6) Smoothing.** The smoothing clauses of ER-105, ER-808 and the R2-Maj-18 response follow rule (3) under both configurations. The earlier closed-loop check
  under Configuration A stays reported as it is (R3-T03d, new spike: headroom's violating windows -6.5 points, -13.5 to +0.6).

## Regime table (R3-T27)

- One row per Configuration A sweep, labelled Configuration A, computed as the Configuration B rows are.
- The conclusion of ER-608 changes only if a rule above finds a level or scenario at which PRISM is cheaper than every tuned method at comparable compliance.

## After each sweep

- Summary, independent recomputation with a self-test, checksums of the raw outputs, plan check, acceptance gates and provenance.
- The register and the tracker follow the readings.
- The audit of cycle 3 compares this commit's time with the times of the outputs.
