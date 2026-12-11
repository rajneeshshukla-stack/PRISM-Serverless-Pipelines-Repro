# R2-Maj-18 — unseen bursts under Configuration A (C5A, R3-T19A)

Written by 06_working/gen_texts_R3-T19A.py from the verified tables (every number computed, none typed), cycle 3. **Development evidence:** five
development traces (101-105), 14.5 s (the plans' one deadline), one test week per trace and scenario; estimates with 95% t intervals over traces;
**no decisions**.

## Runs, rules and checks
- Plans `dev_A_bursts_six_hourly` and `dev_A_bursts_early_week` (committed at 460e662; SHA-256 02f45cbc8ed9 and 1eaadccfad73, as in the rules file).
  Plan checks C5A: against their Configuration B twins they differ only in the configuration and the deadlines; against sweeps/dev_A the scenarios, the
  burst source and the deadlines differ by design and every shared family is defined identically (0 problems each). Runs 11:29-12:40Z, 35/35 and 10/10
  test weeks, 0 failures, no memory-guard event; raw outputs hashed (101 and 51 files).
- Rules committed before the runs (a2f1816): C5 rules (1)-(4) at 14.5 s; (5) configuration dependence on the irregular bursts and the 15- and 240-minute
  distances, cost and violating windows against QuantProv-q90; (6) the smoothing clauses of ER-105, ER-808 and the R2-Maj-18 response follow rule (3)
  under both configurations. Reading code: bursts_reading.py (cf02819) and configuration_dependence.py (f273add), committed before any table existed.
- Tables R3-T19A_a/b (bursts_study.py, unchanged since 38e515c; repository at 9424dd9, clean) verified by verify_bursts.py: 1,080 numbers, largest
  relative difference 4.65e-06, 0 differences; self-test with four planted errors (one a 0.1% error on a paired difference of 0.12 points): 4 found.

## Results by the rules (R3-T19A_reading.log)
- Rule (2), PRISM minus each unsmoothed rule, violating windows by distance: headroom 15 min −0.09; 30 min −0.12; 60 min +0.18; 120 min +0.06; 240 min +0.21; the q0.9 rule
  15 min 0.00; 30 min −0.03; 60 min +0.09; 120 min 0.00; 240 min +0.27 points. **No lead to explain**; by the rule, no sign of retained capacity, a test of little power.
- Rule (3), smoothing: no interval excludes zero for any rule in any scenario; the largest mean change is 0.42 points; smoothing raised the mean
  cost by 0.4% to 5.6%. Under Configuration B the one interval below zero was PRISM's under irregular bursts (0.65 points at 14.5 s).
- Against QuantProv-q90: no difference in cost or violating windows in any of the nine scenarios (at the five distances PRISM's mean cost
  +4.01% to +6.72%; irregular +8.04% [-12.48, 28.56], violating windows
  −0.18 [-1.92, 1.57]).
- Irregular bursts: every method exceeded 2% (3.81% to 5.27%, no week meeting the target); PRISM against smoothed headroom
  +21.66% [12.38, 30.94] with −1.25 [-4.01, 1.51] points; against reactive
  provisioning −1.15% [-14.10, 11.79]. Under Configuration B PRISM met the target in 5 of 5 irregular weeks.
- Rule (5): all six readings depend on the configuration (Configuration B: PRISM costlier and more compliant than QuantProv-q90 at 15 and 240 minutes and
  under irregular bursts; Configuration A: no difference shown in either quantity).

## Use
- ER-517b (Section VI-D) and ER-935 (Section S29d, Table [R3-T19A]) gain the Configuration A paragraph; ER-105 (Section I) and ER-808 (Section IX)
  give both configurations, and their smoothing clauses now follow rule (3) under both (rule 6), naming Configuration B's one interval below zero, which
  they had left out; the reason of ER-001 records why the abstract's words do not change. Tracker R2-Maj-18: Partially fixed until the audit of cycle 3.

## Correction after the audit of cycle 3 (C3-03)
Rule (5) of the cycle-3 rules labels a reading "depends on the configuration" when one configuration's interval excludes zero and the other's
does not. That is a difference in readings, not an estimate of the difference between the configurations, which these runs do not estimate
except where the auditor computed it (07_audit/INDEPENDENT_AUDIT_CYCLE_3.md, C3-03). The texts therefore report each configuration's result
and claim no dependence: under Configuration B PRISM violated fewer windows than the q0.9 rule at a higher cost at 15 and 240 minutes and under irregular bursts; under Configuration A neither difference was shown.
