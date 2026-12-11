# R2-Maj-07, R2-Maj-12 — tight deadlines (B5, R3-T17b): where the feasibility screen binds

Written 2026-12-10, 01:22-01:24Z (cycle 2; header time corrected at 01:26Z, it had run ahead of the clock). **Development evidence:** five development traces (101-105), four scenarios, 20 test weeks per method
and deadline; estimates with 95% t intervals over traces; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 01:08Z, before any output of the
run was opened (13 of its 20 test weeks had been written by then; audit of cycle 2, C2-05).

## Run, tables and verification
- Plan `dev_B_tight_deadlines` (committed at 460e662; frozen runner, code 8cd3c339): Configuration B at deadlines of 10, 9 and 8 s; PRISM,
  PRISM+screen and MemAdapt-q90 (QuantProv-q90's rule with tuned memory); on-demand execution at 1024 and 2048 MB as references. 20/20 test weeks,
  no failure. Plan check (R3-sweep_plan_check.log, B5): the first check flagged `deadlines`, the factor this plan varies by design; rerun with
  `--varied=deadlines`: 0 problems. Raw outputs hashed (03_runs/SHA256SUMS_sweeps_dev_B_tight_deadlines.txt).
- `R3-T17b_means.csv`, `R3-T17b_paired.csv` (summarise_sweep.py; PRISM as base): verified by verify_sweep.py, 396 numbers and settings, largest
  relative difference 4.2e-06; self-test 2 of 2 planted errors found.
- `R3-T17b_fallback_by_cause.csv`, `_fallback_by_trace.csv`, `_screen_binds.csv` (tight_deadlines.py, commit d4f36d0), and, added after the first
  run (post hoc, descriptive), `_memory_by_cause.csv` (5865278) and `_warm_bounds.csv` (14fe270); the earlier tables were byte-identical at each
  rerun. Verified by verify_tight_deadlines.py, a second implementation: 787 numbers and settings, largest relative difference 3.9e-06; self-tests
  found every planted error. The cause shares equal the driver's own recorded shares (largest difference 5.6e-17).
- Definitions (frozen controller, round3/prism_r3/policies.py): an epoch is latency-limited when no allowed size's modelled warm miss probability is
  within the budget (for PRISM+screen: below min(1%, ε)), concurrency-limited when a size passes but no capacity level meets the budget.
  "Escalated" = the optimiser's level is above the unconstrained cost minimum at the chosen size; in feasible epochs the same flag means that the
  chance constraint itself raised capacity.

## Results by the rule
1. **Infeasible deadlines (rule 5).** At 8 and 9 s every method and on-demand execution at 1024 and 2048 MB violated every window. At 10 s every
   method violated more than 2% of windows on average (MemAdapt-q90 at 3008 MB 2.75% [2.24, 3.25], 4 of 20 weeks met; PRISM 4.62%; PRISM+screen
   5.74%; on-demand at 2048 MB 59.0%, at 1024 MB 100%). Post hoc (R3-T17b_warm_bounds): even with every record warm, every size violated every window
   at 8 and 9 s in all 20 test weeks; at 10 s, 2048 MB violated more than 2% of windows in 16 of 20 weeks (mean 2.85%) and 3008 MB in 11 of 20
   (mean 2.19%, range 1.04-4.32%). No setting of any method met the target on validation at any of the three deadlines, so the tuning rule chose
   the least violating setting (ties: cheaper, then the more conservative parameter).
2. **Acceptance of task B5 (rule 3): met.** PRISM+screen raised capacity in none of its 80,640 latency-limited epochs (all of its epochs at 8 and
   9 s; none at 10 s). Its capacity there, 133.6 on average (sum over stages), is close to PRISM's at 8 s (133.3).
3. **The screen binds at all three deadlines (rule 4):** on 14 of 15 trace-deadline pairs the selected settings differ (8 and 9 s: 5 of 5; 10 s:
   4 of 5, trace 105 identical).
   - **8 and 9 s.** PRISM's tuning chose budgets of 0.2 to 0.5 (every setting violates every window; the cheapest wins). With them its model judged
     99.995-100% of epochs feasible, so PRISM registered no infeasibility at deadlines that no size can meet. PRISM+screen flagged every epoch
     latency-limited and, as designed, took the size with the lowest warm miss probability, 3008 MB, at the cost-minimal capacity, in every epoch
     (R3-T17b_memory_by_cause; PRISM ran at 2048 MB, or 1024 MB in 20% of epochs at 9 s). So PRISM's cost relative to PRISM+screen was −31.86% [−32.10, −31.61] at 8 s and
     −32.45% [−34.08, −30.83] at 9 s, with the same violating windows (100%). Rule 5: no cost difference at these deadlines is read as a benefit.
   - **10 s.** PRISM chose ε = 0.001 on four traces (the end of its ladder) and 0.01 on one; PRISM+screen 0.01 on all five. With ε = 0.001 the
     controller's code flagged 80% of PRISM's epochs latency-limited (100% on those four traces), and its published fallback raised capacity in
     32,228 of these 32,256 epochs (99.9%), at 299 on average against 259 in its feasible epochs; they carried 80% of its provisioning charge.
     PRISM against PRISM+screen: −1.12 points [−2.08, −0.17] of violating windows at +23.09% [6.59, 39.60] cost: a trade-off (rule 1 of the R3-T16
     reading). The variants chose different budgets, so this difference is not the fallback's alone. Neither met the target in any week.
     PRISM+screen had no latency-limited epoch at 10 s; 30.9% of its epochs were concurrency-limited, and the published fallback raised capacity in
     99.7% of them, as designed.
4. **Against MemAdapt-q90:** at 8 and 9 s PRISM cost 12.5% and 13.3% less, all violating every window (rule 5: not a benefit). At 10 s PRISM
   against MemAdapt-q90: −28.66% [−36.67, −20.65] in cost and +1.88 points [1.49, 2.26] in violating windows: a trade-off; MemAdapt-q90 ran at 3008 MB with multipliers 2.1-2.7 and met the target in 4 of 20 weeks.

## Reading
Where the deadline cannot be met at any size, the screen does what it is for: it never raises capacity when no size can meet the budget warm, and it
registers the infeasibility that the published PRISM, tuned to a large budget, does not. It does not make the infeasible deadline cheaper: its
latency branch moves to the fastest size, which costs about a third more than PRISM's schedule (PRISM 32% cheaper) for no compliance gain. Where a
budget below the 1% allowance is unmeetable warm but the target is still within reach in some weeks (10 s), the published fallback's capacity
increase coincided with fewer violating windows at a higher cost. The description of the fallback in ER-307 ("raises capacity to no purpose")
therefore needs a qualifier: capacity cannot meet the budget, but it can still lower the cold-start part of the risk.

## Limits
- Five development traces; one configuration; three deadlines; no decisions. At 10 s, PRISM's budget sat at the end of its ladder (0.001) on four traces,
  and at 9 s at the other end (0.5) on one; PRISM+screen's sat at 0.001 on every trace at 8 and 9 s (audit of cycle 2, C2-06).
- The four-way cause of ER-307 (concurrency, memory, risk budget, execution latency) needs the modelled warm miss probabilities, which the base
  records of this plan do not hold; the tables use the controller's two-way code. The warm bounds of R3-T17b_warm_bounds are closed-loop window
  rates, not the model's per-record probabilities.
- The provisioning charge is the published price of provisioned capacity times applied concurrency, memory and time; execution and request
  charges are not included.

## Use
- Register: ER-522 (Section VI-B) gains the tight-deadline result; ER-307 gets the qualifier; new supplementary table entry for R3-T17b (ER-932).
- Tracker: R2-Maj-07 and R2-Maj-12 keep "Partially fixed" until the audit of cycle 2 verifies R3-T17b and these entries; B5 gates recorded.
