# R2-Maj-05 — start-up sweep (B3, R3-T16): when provisioned concurrency, and PRISM, pay

Written 2026-12-10, 00:55-00:58Z (cycle 2). **Development evidence:** five development traces (101-105), four scenarios, 20 test weeks per method,
deadline and level; estimates with 95% t intervals over traces; **no decisions**. The held-out evaluation used only the declared 6 s start-up.

## Runs
- Plans `dev_B_startup_05`, `_10`, `_20`, `_30`, `_45`, `_80` (committed at 460e662; frozen runner, code 8cd3c339): Configuration B with `init_mean_1024`
  overridden to 0.5, 1, 2, 3, 4.5 and 8 s. The 6 s level is `03_runs/dev_B` (Configuration B: `init_mean_1024` = 6.0 is the default in config.py at
  460e662 and at a33e8a8, and dev_B.json has no override; run at a33e8a8, simulation code identical). The start-up plans hold four of dev_B's six
  families (PRISM, QuantProv-q90, MemAdapt-q90, Reactive).
- Plan check (`04_results/logs/R3-sweep_plan_check.log`, section B3): every run.log plan hash equals the plan committed at 460e662; each start-up plan
  differs from dev_B only in the override and the family subset; 6 runs, 0 problems.
- Start-up model (PROTOCOL_v3, configuration table): log-normal, shape 0.30, the same mean at every memory size, conditioned on at most 10 s; each level
  includes the platform initialization measured on Lambda (114-116 ms median), and nothing is added for it. After truncation the means are 0.50, 1.00,
  2.00, 3.00, 4.48, 5.82 and 7.11 s (share of the untruncated distribution above 10 s: below 0.01% up to 3 s, 0.25% at 4.5 s, 3.2% at 6 s, 18.6% at 8 s).
- Raw outputs hashed: `03_runs/SHA256SUMS_sweeps_dev_B_startup_{05,10,20,30,45,80}.txt` (61 files each); dev_B: `SHA256SUMS_dev_B.txt`.

## Tables, figure and verification
- `R3-T16_means.csv`, `R3-T16_paired.csv` (summarise_sweep.py at 19b594e, clean; PRISM as base). Log: `R3-T16_startup_sweep.log`.
- Independent recomputation (verify_sweep.py at 19b594e; `R3-T16_verify_sweep.log`): 7 levels; 2,370 numbers and settings compared; largest relative
  difference 4.73e-06; 0 above tolerance or missing; 0 weeks where the 2% rule and the simulator's flag disagree. Self-test on a copy with three planted
  errors: 3 found, exit 1.
- `R3-T16q_*` (post hoc, A2 below): the same runs with QuantProv-q90 as base; means identical to R3-T16's; verified the same way (2,370 numbers, 4.73e-06,
  0, 0). Log: `R3-T16q_startup_sweep_quantile_base.log`.
- Figure `R3-F5_startup_sweep` (sweep_figures.py at 92a8f8e; `R3-F5_startup_sweep_figure.log`): cost and violating windows against the start-up, the
  four tuned methods and on-demand execution at 2048 MB; the violating-window axis is capped at 8% and the three means above it are written at the edge.

## Reading rule (CYCLE_LOG.md, 2026-12-09 22:55Z, fixed before any table of this sweep existed)
Timing (audit of cycle 2, C2-05): when the rule was written (22:55:58Z), dev_B_startup_05, the first of the six levels, had written 17 of its 20 test weeks; none was opened before the rule, and every table was
made after it.
(1) Comparable compliance: PRISM's difference in violating windows within ±0.5 points or favouring PRISM; a cheaper but less compliant setting is a
trade-off. (2) On-demand execution at a size that violates more than 2% of windows is not an alternative. (3) PRISM adds value at a level if its cost
interval lies below 0 against each of QuantProv-q90, MemAdapt-q90 and Reactive at comparable compliance; the operating region is the set of such levels.
(4) Break-even: the interval between adjacent levels where the sign of PRISM's mean cost difference against QuantProv-q90 changes, and, for provisioned
concurrency itself, the interval where on-demand execution at the cheapest size first violates more than 2% of windows; otherwise "no break-even in
0.5-8 s". Both deadlines reported. Whether (1) reads the point estimate or the interval does not change any result below (checked).

## Results by the rule
1. **1024 MB is never an alternative (rule 2).** With every record warm it violated every validation window at every level and both deadlines, on all
   five traces (the stage correlation; a start-up does not enter a warm run). On-demand execution at 1024 MB violated every test window (100%) at
   every level and both deadlines. *(Corrected at 00:58Z before any use: a first draft of this note and of the figure's note said "96.8% to 100%" /
   "97-100%", which are PRISM's paired differences against it, not its rate.)*
2. **Break-even, provisioned concurrency itself (rule 4, read literally).** The cheapest size is 1024 MB, and on-demand execution there already violates
   more than 2% of windows at 0.5 s: the interval lies below the tested range, because of the stage correlation, not the start-up. (See A1 for 2048 MB.)
3. **Break-even, PRISM against QuantProv-q90 (rule 4): none in 0.5-8 s at either deadline.** PRISM's mean cost difference was positive at every level:

   | Start-up (s) | 12 s: cost % [95% CI]; viol. points | 14.5 s: cost % [95% CI]; viol. points | Weeks met, PRISM vs QuantProv-q90 (12 s; 14.5 s) |
   |---|---|---|---|
   | 0.5 | +7.57 [7.34, 7.80]; 0.00 | +7.57 [7.34, 7.80]; 0.00 | 20 vs 20; 20 vs 20 |
   | 1 | +9.45 [9.12, 9.79]; 0.00 | +9.45; 0.00 | 20 vs 20; 20 vs 20 |
   | 2 | +12.69 [12.26, 13.11]; 0.00 | +12.69; 0.00 | 20 vs 20; 20 vs 20 |
   | 3 | +15.86 [15.11, 16.60]; −0.15 | +15.86; 0.00 | 20 vs 20; 20 vs 20 |
   | 4.5 | +21.53 [18.31, 24.75]; −1.06 [−1.31, −0.82] | +21.71 [18.02, 25.41]; −0.20 | 20 vs 14; 20 vs 20 |
   | 6 (Config. B) | +18.20 [9.10, 27.31]; −2.39 [−3.52, −1.26] | +28.04 [21.09, 34.99]; −0.98 [−1.19, −0.77] | 12 vs 2; 20 vs 17 |
   | 8 | +0.79 [−8.05, 9.62]; −0.07 [−1.30, 1.15] | +33.19 [23.93, 42.46]; −2.57 [−3.15, −2.00] | 4 vs 5; 20 vs 5 |

   Up to 3 s both met the target in every test week; from 4.5 s PRISM bought fewer violating windows at a higher cost (a trade-off). At 8 s and 12 s both
   violated more than 2% of windows on average (PRISM 3.18%, QuantProv-q90 3.26%). MemAdapt-q90 made QuantProv-q90's selections at every level (2048 MB).
   The rule reads the sign of the mean: at 8 s and 12 s the interval (−8.05% to +9.62%) includes zero, so these runs cannot exclude a break-even
   there, where both methods were above the target (audit of cycle 2, C2-07).
4. **PRISM against Reactive.** Up to 3 s (both deadlines) and at 4.5 s (14.5 s) PRISM cost more: +7.76% [7.40, 8.12], +9.18%, +10.24%, +10.52% and
   +11.58% [7.94, 15.22], with no more violating windows (0 to −0.34 points). It cost less at 4.5 s and 12 s (−29.47% [−34.19, −24.76], −1.39 points
   [−2.24, −0.54]), at 6 s and 14.5 s (−25.71% [−31.86, −19.56], −1.50) and at 8 s and 14.5 s (−31.31% [−36.66, −25.95], −0.67 [−1.06, −0.28]). At 12 s
   from 6 s it was cheaper but violated more windows (6 s: −35.11%, +0.51 points [0.25, 0.76]; 8 s: −35.67%, +1.34 [0.30, 2.38]): trade-offs.
5. **Operating region (rule 3): none.** At no level was PRISM's cost interval below 0 against QuantProv-q90 (or MemAdapt-q90), so no level satisfies the
   rule. Against Reactive alone, PRISM was cheaper at comparable compliance at 4.5 s (12 s) and at 6 and 8 s (14.5 s).

## Additions after the tables were read (post hoc; descriptive; labelled as such wherever used)
- **A1. On-demand execution at 2048 MB**, the smallest size that met the target with every record warm at every level: 0.00% of windows violated up to
  2 s; 0.18% (12 s) and 0.01% (14.5 s) at 3 s; 4.47% and 0.39% at 4.5 s; 15.28% and 3.65% at 6 s; 26.81% and 10.57% at 8 s. It first exceeds 2% between
  3 and 4.5 s at 12 s and between 4.5 and 6 s at 14.5 s; below these, provisioned concurrency is not needed for the target at this size. Where it met
  the target, PRISM cost more than it: +1.62% [1.33, 1.91] at 0.5 s, +3.41% at 1 s, +6.47% at 2 s, +9.44% [8.91, 9.97] at 3 s, +14.89% at 4.5 s (14.5 s).
- **A2. Provisioning by the tuned q0.9 rule against on-demand execution at 2048 MB (R3-T16q).** Wherever on-demand execution met the target, the q0.9
  rule (multipliers 0.2-0.3 of its forecast) cost 5.5% less with the same violating windows: −5.53% [−5.81, −5.25] at 0.5 s, −5.52% at 1 and 2 s,
  −5.54% at 3 s, −5.60% [−5.85, −5.35] at 4.5 s. Above, it also violated fewer windows (14.5 s: −5.70% and −2.23 points at 6 s, −4.77% and −6.99 points
  at 8 s; 12 s: −5.60% and −2.79 points at 4.5 s, +2.30% [−3.37, 7.98] and −10.89 points at 6 s, +29.00% and −23.55 points at 8 s). Under the price
  model (USD 1.66667e-5 per GB-s on demand; 4.1667e-6 per provisioned GB-s plus 9.7222e-6 per GB-s of execution on it), provisioned capacity busy more
  than 60% of the time costs less than on-demand execution; Supplementary Section S5 of the submission states the same 60% break-even.
- **A3. Sign of PRISM's mean cost difference against Reactive** changes between 3 and 4.5 s at 12 s and between 4.5 and 6 s at 14.5 s (rule 4 defined
  the break-even against QuantProv-q90 only).
- **A4. Representativeness** (R3-T06, Huawei Public Cloud Trace 2025, five regions, 31 days, field totalCost_cold_start; another platform than Lambda):
  15.7% of cold-start events and 3.65% of functions' median start-ups (functions with at least 20 cold starts) are 4.5 s or longer; 12.3% and 2.7% are
  6 s or longer; median event 1.29 s, 90th percentile 7.07 s.

## Checks of selections at the edge of the expansion
- PRISM at 14.5 s and 0.5, 1 and 2 s (at_hard_limit on 5 of 5 traces each): a tie, not a missed cheaper setting. On every trace every risk budget from
  0.001 to 0.03 had the same validation cost, and the only cheaper budgets (0.05, 0.08) violated every window (they admit 1024 MB).
- Reactive at 0.5-3 s (both deadlines) and at 4.5 s (14.5 s), 5 of 5 traces: u = 4.0, the last value of its ladder, compliant, with the cost still
  falling (0.2-0.7% below u = 3.9). A wider ladder might give a cheaper compliant Reactive setting, so PRISM's extra cost against Reactive at these levels
  is, if anything, understated.

## Limits
- Five development traces; development evidence; no decisions. The thresholds depend on the slack between this synthetic pipeline's execution time and
  the deadlines (12 s, 14.5 s); what transfers is the comparison of the start-up with that slack, not the seconds.
- The start-up is the same at every memory size (Configuration B); the size-dependent start-up of Configuration A (Eq. 3) was not swept.
- The 8 s level's mean is 7.1 s after truncation at 10 s. The start-up's spread (shape 0.30) is assumed, not measured.
- PRISM+screen and PredHead+S are not in the start-up plans. Costs are the extended billing model's central values, as in R3-T15 and R3-T17.

## Use (register and tracker)
- New Supplementary Section S29c (ER-930): Table R3-T16 (with R3-T16q and R3-T06) and Fig. R3-F5, with results 1-5 and A1-A4.
- Clauses that limit the summary to this evidence: abstract (ER-001), Section I (ER-105), second conclusion (ER-806, the explicit break-even
  statement), fourth conclusion (ER-806c: the cost-stability clause limited to fixed schedules, which is what Table V shows); pointers in Section VI-L
  (ER-512) and Supplementary Section S5 (ER-931).
- Tracker R2-Maj-05: Partially fixed until the audit of cycle 2 has verified R3-T16, R3-T16q, R3-F5 and these entries.
