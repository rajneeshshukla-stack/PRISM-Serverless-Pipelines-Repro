# Reading rules of the cross-round regression phase (after cycle 4)

Committed on the local branch round3-cross-round-regression (from f52253f = tag round3-cycle-4) before any run of the plans below starts and
before any of the reanalyses below is computed: no output of dev_B_lag_05, dev_B_lag_10 or dev_B_untruncated exists at this commit, and none of
the statistics RA-1 to RA-5 has been computed. Every result is development evidence (traces 101-105) or a post hoc description of outputs that
already exist; no decision of the frozen protocol (PROTOCOL_v3, 460e662) is revisited, nothing is tuned on a held-out trace, and no held-out run is
repeated. The phase is governed by V38/prompt2.txt (cross-round regression), not by a new research cycle.

## Why these studies (cross-round gaps found before any run)

- **Activation lag.** [reviewer request removed] (R1.3; R4.3 [reviewer text removed]; R5.M2
  [reviewer text removed]; R7.5). The Round-2 submission answered with a sweep in the
  fast simulator under Configuration A (Supplementary Section S26, Table S30). [reviewer text removed] [reviewer request removed] (R3-Min-02, ER-201). The
  Round-3 primary evidence is Configuration B in the closed-loop event-level simulator, where the lag was never varied.
- **Start-up truncation.** Round-1 R4.8; the Round-2 response said: "We did not compare the truncated and untruncated forms under otherwise
  identical constants. The run plan ... placed that sensitivity with the held-out evaluation, which was not run for this revision." The Round-3
  held-out evaluation ran without it.
- **Reanalyses RA-1 to RA-5** answer commitments of the Round-2 response that were never recomputed on later evidence (R2.3 and R7.3: the mapping
  from the risk budget to violating windows "was not recomputed on the regenerated results"; R2.4: the severity analysis "remains open for the
  revised table"; R2.12 and R5.M5: the cold-hit estimate's floor; R1.1: the operator margin; R4.1: what PRISM reduces to).

## What was known when these rules were written

- dev_B (Configuration B, lag 2 min, start-up truncated at 10 s) was read in cycles 1-2: PRISM costs about 28% more than QuantProv-q90 and
  MemAdapt-q90 at 14.5 s (R3-T17, R3-T29) and, at the declared 6 s start-up, less than Reactive (R3-T16), with more violating windows at 12 s from 6 s.
- The fast-simulator Configuration A lag sweep (Table S30): relative to 2 min, PRISM's cost +2.8% (5 min) and +1.5% (10 min); about 25% below
  Reactive (25.0%, 24.5%); within 1.7% of QuantProv-q90; PRISM's violating windows 1.78%, 1.90%, 1.77% (target met in 12, 11, 14 of 20 weeks);
  Reactive 1.93%, 1.73%, 1.58% (9, 13, 16 of 20); smoothed headroom 2.77%, 3.09%, 2.84%.
- The held-out evaluation's tables (R3-A, R3-A1, R3-D, R3-D2) were read in cycles 1-4. RA-1 to RA-5 compute new statistics from its stored raw
  outputs; their values were not known when these rules were written.
- None of these rules was adjusted after any output it governs existed.

## Plans and runs

| Plan | One change from dev_B | SHA-256 (first 16) |
|---|---|---|
| dev_B_lag_05 | activation lag 5 min (lag_min 5) | 28b0cca7f42c135d |
| dev_B_lag_10 | activation lag 10 min (lag_min 10) | 39723301d966c028 |
| dev_B_untruncated | declared start-up not truncated (init_max_s none) | 44ccdcb2ace4d3be |

- Families: PRISM, QuantProv-q90, MemAdapt-q90, Reactive (steps of 0.1, as every sweep), PredHead+S; on-demand at 1024 and 2048 MB as references;
  deadlines 14.5 and 12 s; the four scenarios; traces 101-105; every family tuned on the validation week by the common rule with the common
  expansion rule (tuning.py at 460e662).
- Runs: the driver of the frozen runner (worktree at 460e662, clean, engine binary SHA-256 63c20a5a...) under supervise.py (2 workers, minimum 2),
  one plan at a time in the order lag 5, lag 10, untruncated. Each plan makes its own forecasts (the lag changes the forecasters' feature window).
  dev_B_untruncated's forecasts are then compared byte for byte with dev_B's (same arrivals, split and lag): a free determinism check.
- Completeness: every planned test week must be present; a failed run is reported, never dropped or replaced; no plan, seed, grid, deadline or
  family is changed after a run starts; any deviation is recorded before the affected outputs are read.
- Outputs: V38/09_cross_round_regression/runs/<plan>; checksums of every raw output file; provenance (plan SHA-256, code identity, commit).

## Statistics (as every Round-3 sweep)

Per trace, the mean over its test weeks; paired differences over traces; cost in percent of the comparator's cost, violating windows in points;
95% t intervals (4 degrees of freedom); no p-value decides anything. Tables: summarise_sweep.py at f52253f (code of the cycle-3 sweeps), with the
lag levels 2 = V38/03_runs/dev_B, 5, 10, and the truncation levels truncated = dev_B, untruncated. Every table is recomputed by verify_sweep.py
(separate code, relative agreement below 1e-5) and the verifier's self-test must detect planted errors before the table is read. Labels R3X-T01
(lag) and R3X-T02 (truncation).

## Reading of the lag sweep (R3X-T01)

(L1) Comparable compliance is rule (1) of the R3-T16 reading: PRISM's violating-window difference against a family lies within +-0.5 points or
favours PRISM; a cheaper family that violates more windows is a trade-off, not a cost benefit.
(L2) PRISM against Reactive. Table S30's claim "about 25% below reactive provisioning at 5 and 10 minutes" is *reproduced under Configuration B*
if PRISM's cost interval against Reactive lies below 0 at both longer lags and both deadlines; *reproduced at comparable compliance* if (L1) also
holds at each of them; otherwise the texts state at which lag and deadline it fails, and how.
(L3) Reactive's compliance with the lag. ER-201's sentence (retuned Reactive met the target in 9, 13 and 16 of 20 weeks at 2, 5 and 10 min) is
*the same direction under Configuration B* if, at a deadline, Reactive's weeks meeting the target at 10 min are at least those at 2 min; otherwise
*it differs*. Both deadlines are reported.
(L4) PRISM against PredHead+S. Table S30's "PRISM stays more compliant than smoothed headroom at every lag" is *reproduced* if PRISM's
violating-window interval against PredHead+S lies below 0 at every lag and deadline; *same direction, not distinguishable* if every mean is at
most 0 but some interval includes 0; *not reproduced* otherwise.
(L5) PRISM's own cost. Per lag and deadline, PRISM's cost at 5 and 10 min relative to its cost at 2 min, paired over traces (percent, 95% t
interval). *Consistent with Table S30 (at most 2.8%)* if both point estimates lie within +-2.8% at both deadlines; *larger change* otherwise.
(L6) Value region (rule (3) of the R3-T16 reading): PRISM adds value at a lag if, against each tuned family (QuantProv-q90, MemAdapt-q90,
Reactive), its cost interval lies below 0 at comparable compliance; the region is the set of such lags among 2, 5, 10 min, or none. ER-608's
conclusion changes only if the region is not empty.
(L7) Configuration and evaluator dependence. For each Table S30 claim read in (L2)-(L5), the texts that state it (ER-201, the lag sentence of
Section VIII "External validity", the Table S30 caption or Section S26) give the Configuration B closed-loop result beside the fast-simulator
Configuration A result. A claim not reproduced under Configuration B is stated as holding only in the fast simulator under Configuration A.
(L8) The regime table gains one row per lag, computed as the R3-T27b rows.

## Reading of the truncation sweep (R3X-T02)

(T0) Prespecified from the configuration, not from outputs: under the untruncated log-normal (mean 6 s, shape 0.30), P(start-up > 10 s) =
1 - Phi((ln 10 - ln 6 + 0.045) / 0.30) = about 3.2%, and the mean is 6.0 s against about 5.8 s truncated.
(T1) For each family and deadline, its untruncated minus its truncated result (cost %, violating windows in points), paired over traces.
(T2) For PRISM against each family, the reading class under both forms: cost (interval below 0 / above 0 / including 0) and compliance
(comparable by (L1), PRISM fewer, PRISM more). *The truncation does not change the comparison* if both classes are the same under both forms;
otherwise *it changes the reading*, and the texts that state the 10 s truncation (ER-401, ER-903, ER-921, ER-929, ER-930) name the effect.
(T3) On-demand at 1024 and 2048 MB: violating windows under both forms (rule (2) of the R3-T16 reading: an alternative above the 2% target is not
feasible).
(T4) R4.8's question is answered with (T1)-(T3); nothing is selected from it.

## Reanalyses of existing outputs (post hoc, descriptive; no selection, no decision)

All read the raw run files of V38/03_runs (JSON and NPZ written by the frozen runner); each table is recomputed by separate code before it is read.

- **RA-1, cold-hit estimate (R2.12, R5.M5; Section VIII "Internal validity", Section S9).** For PRISM's validation-selected runs in confirmatory_B
  (both deadlines) and confirmatory_A (14.5 s and 12 s): the mean of the per-epoch estimate kappa and the share of epochs at its floor 0.1, per
  trace and over traces (mean, 95% t interval). Text rule: Section VIII and S9 state the Configuration B values beside the Configuration A values;
  the sentence "after epsilon is retuned, neither freezing it nor lowering the floor changes cost distinguishably" is limited to Configuration A, and
  the Configuration B result of R3-T29 (S29e) is stated beside it.
- **RA-2, severity and persistence of violating windows (R2.4; R2-Maj-07).** For each family's validation-selected run in
  confirmatory_B, per test week: violating windows (attainment below 99%), the longest run of consecutive violating windows, the lowest window
  attainment; over all weeks: the share of violating windows that have no violating neighbour, the share with attainment of at least 98% (a
  shortfall of at most one point below the 99% threshold) and below 95%, and the weeks meeting the 2% target. Text rule: descriptive; the response
  to R2-Maj-07 and the closure of R2.4 report the values as found, favourable or not.
- **RA-3, risk budget against violating windows (R2.3, R7.3; R2-Maj-07).** For PRISM in confirmatory_B, per trace and
  each epsilon of the validation grid that the test frontier also ran: the validation week's violating-window rate and the four test weeks' rates.
  At each epsilon: the 95% prediction interval for a trace's rate from the 40 validation rates (mean +- t(0.975, 39) * sd * sqrt(1 + 1/40),
  truncated at 0), the share of the 160 test weeks inside it, and the largest epsilon whose upper bound is at most 2%; at the selected epsilon,
  the share of test weeks above 2% among traces whose validation week was at most 2%. Text rule: descriptive mapping only; no epsilon is selected,
  recommended or reported as a guarantee.
- **RA-4, operator margin (R1.1; Section VIII "Operator margin").** From the verified R3-A1 tables: PRISM's test weeks meeting the target at its
  selected settings, per deadline. Text rule: the paragraph's last sentence says that the closed-loop Configuration B evaluation exists, what it
  shows without any margin, and that a production margin still needs a longer live check.
- **RA-5, what PRISM reduces to under Configuration B (R4.1, R5.M5, R6.7; Section IV-D).** For PRISM's selected runs in confirmatory_B: the share
  of epochs whose capacity equals the unconstrained cost minimum at the chosen size ('free'), the share whose applied capacity exceeds the
  optimiser's (smoothing), and the memory sizes used. Recomputed from the NPZ arrays independently of frontier_summary.py (R3-D2). Text rule:
  Section IV-D's paragraph keeps its fast-simulator statement and adds one sentence on Configuration B as found.

## After each study

Summary, independent recomputation with a self-test, checksums of the raw outputs, provenance, acceptance gates (CROSS_ROUND_ACCEPTANCE_GATES.csv),
and register and tracker entries following the readings (the Cycle-4 register and tracker V5 are not edited; the phase writes regression-audited
copies).
