# Stage correlation: model computation and closed-loop sweep (R2-Maj-02)

**Evidence class:** development (traces 101-105), closed-loop event-level simulator, Configuration B with the stage correlation ρ varied and the stage-time marginals
held fixed; the model computation is analytic (development). Not confirmatory; 5 traces, so intervals are wide.
**Tables:** `R3-T15_means.csv`, `R3-T15_paired.csv` (summarise_sweep.py, repository at 70a4c32, log `04_results/logs/R3-T15_stage_correlation_sweep.log`);
model `R3-T08a-c`. **Figure:** `R3-F4_stage_correlation_sweep`.
**Runs:** `03_runs/sweeps/dev_B_rho_000`, `_020`, `_030`, `_060`, `_090` (plans dev_B_rho_*.json: dev_B with `exec_common_frac` = ρ, without PRISM+screen and PredHead+S and
without per-epoch detail; code 8cd3c339 at 460e662; 20 of 20 test weeks each, 0 failures; selections from the validation week); ρ = 0.998, the workload's own value,
is the development evaluation `03_runs/dev_B` (run at a33e8a8; simulation, tuning and billing code identical to 460e662).

## Results
1. **Model (R3-T08).** At 14.5 s the warm miss probability at 1024 MB is 0.22% at ρ = 0 and 3.31% at ρ = 0.998; it crosses 0.5% at ρ = 0.162 and the 1% window allowance at
   ρ = 0.355 (Monte Carlo s.e. 0.002). At 13 s and 12 s it exceeds 1% already at ρ = 0 (3.38% at 12 s). At 2048 MB it stays at or below 0.012% (14.5 s) and 0.12% (12 s) at every ρ.
2. **Memory in closed loop, 14.5 s.** On-demand execution at 1024 MB violates 38.0% of windows at ρ = 0, 47.8% at 0.2, 65.7% at 0.3 and every window from ρ = 0.6.
   MemAdapt-q90 (the smallest size with warm miss at most 0.5%) keeps 1024 MB only at ρ = 0 (2.51% violating windows; 7 of 20 weeks meet 2%) and runs at 2048 MB from
   ρ = 0.2, as the model's 0.5% crossing (0.162) predicts. PRISM runs below 2048 MB in 99.6% of epochs at ρ = 0 (2.09%; 9 of 20 weeks), at 2048 MB or more in 80% of epochs at
   ρ = 0.2 and in every epoch from ρ = 0.3.
3. **The tuned q0.9 rule chooses 2048 MB at every ρ**, ρ = 0 included, where it is also the cheapest tuned setting (USD 1,088 a week against MemAdapt-q90's 1,443 at
   1024 MB). Under Configuration B's measured execution scaling 2048 MB is the cheaper size for this rule whatever the correlation; the correlation decides whether
   1024 MB is feasible, not which size is cheaper. (The one-ingredient runs, R3-T17, separate the ingredients.)
4. **12 s.** Every tuned family runs at 2048 MB at every ρ and on-demand 1024 MB violates every window even at ρ = 0: at the shorter deadline 1024 MB fails through its
   execution latency, independently of the correlation.
5. **Paired costs (PRISM minus comparator, 95% t intervals over 5 traces).** Against QuantProv-q90 at 14.5 s: +36.4% [26.8, 46.0] at ρ = 0 (PRISM mostly below 2048 MB, the
   rule at 2048 MB; violating windows +0.71 points [−0.04, +1.47]), +42.4% and +46.9% at ρ = 0.2 and 0.3, +29.9%, +28.0% and +28.0% at ρ = 0.6, 0.9 and 0.998, with
   0.9-1.1 points fewer violating windows from ρ = 0.3. Against MemAdapt-q90 at ρ = 0 (both mostly at 1024 MB): +3.3% [−5.4, +11.9], −0.42 points [−1.51, +0.66], no
   difference shown. At 12 s against QuantProv-q90: +43.6% at ρ = 0 to +16.6% and +18.2% at ρ = 0.9 and 0.998, with 2.1-3.5 points fewer violating windows; the rule meets
   the 2% target in 1-3 of 20 weeks. Against reactive provisioning PRISM is cheaper at every ρ and both deadlines (−13.1% to −35.2%).

## Reading
- The tested interval in which 1024 MB becomes infeasible at 14.5 s: in closed loop, between ρ = 0.2 and ρ = 0.3. The tuning rule's bound with every record warm
  (selection.json, size_bounds, validation week) violates no window at 1024 MB at ρ = 0 and 0.2, 5.7% to 8.0% of windows at ρ = 0.3 on the five traces (above the 2% target,
  so the rule skips 1024 MB: "violates the target even if every record is warm") and every window from ρ = 0.6. This is earlier than the model's 1% crossing (ρ = 0.355),
  which concerns the average warm miss probability rather than the share of windows. At 12 s 1024 MB is infeasible at every ρ (every window violated even when warm).
  *Correction (cycle 2, 2026-12-09 22:53Z): this bullet first gave the interval as ρ = 0.3 to 0.6, reading infeasibility from on-demand execution violating every window;
  the warm bound against the 2% target is the definition the tuning rule uses, and it places the change between 0.2 and 0.3. No number of R3-T15 changes.*
- No ρ level restores the Round-2 C1 reading (costs not distinguishable) under Configuration B's other ingredients: with the comparator's memory tuned, the q0.9 rule at
  2048 MB is 28-47% cheaper than PRISM at 14.5 s at every ρ, and PRISM's selected settings are the more compliant from ρ = 0.3. The configuration contrast on held-out
  traces (R3-A0) reached the same conclusion for Configuration A as a whole.
- Limits: development traces only (5), one workload generator, two deadlines; the fixed-1024 MB comparators of Round 2 were not part of these plans (their behaviour under
  Configuration B, ρ = 0.998, is in the held-out references: 100% violating windows).
