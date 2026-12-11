# R2-Maj-18 — unseen bursts at set distances, irregular and on another day (C5, R3-T19)

Written 2026-12-10 at 03:48Z (cycle 2). **Development (exploratory) evidence:** five development traces (101-105); closed-loop event-level simulator,
Configuration B; estimates with 95% t intervals over traces; **no decisions**. Reading rule fixed in CYCLE_LOG.md at 01:27Z, before the runs existed;
the verifier (verify_bursts.py) was committed in 56fd2f0 before the runs existed.

## Runs, tables and verification
- `dev_B_bursts_six_hourly` (scenarios: none, a burst 15, 30, 60, 120 or 240 min after a known spike, irregular bursts; 35 test weeks) and
  `dev_B_bursts_early_week` (none, a burst on another day; 10 test weeks); plans committed at 460e662, frozen runner. Families: PRISM, QuantProv-q90,
  PredHead+S and Reactive as in dev_B, and the unsmoothed twins PRISM (no smoothing), QuantProv-q90 (no smoothing) and PredHead, all with the same
  actuation, each tuned by the common rule. Plan check (C5, `--varied=scenarios,source`): 0 problems. Raw outputs hashed (101 and 51 files).
- `R3-T19a_bursts_means.csv` (126 rows) and `R3-T19b_bursts_paired.csv` (144 rows) from bursts_study.py at 38e515c. The first run (9ffc3b5)
  wrote the comparison "PRISM vs PRISM, no smoothing" twice (it is in both pair lists): 18 identical duplicate rows, found because the verifier
  recomputed 144 rows against 162; fixed (38e515c), rerun: R3-T19a byte-identical, R3-T19b equal to the first table without the duplicates. The
  verifier now counts a repeated row as an error (8c3ce6c; self-test on the first table: 18 errors). Verification of the tables as written:
  2,160 numbers, largest relative difference 4.7e-06, 0 above tolerance; self-test 2 of 2 planted errors found.

## Results by the rule
1. **Violating windows by scenario (rule 1).** At 14.5 s every method stayed below 1.5% at every offset and on the other day (PRISM 0.62-0.77%,
   QuantProv-q90 0.83-0.98%, headroom 0.83-1.07%, reactive 0.95-1.43%); under irregular bursts all rose (PRISM 1.73%, the others 2.38-3.18%).
   At 12 s: PRISM 1.64-2.23%, QuantProv-q90 2.02-2.50%, headroom 2.05-2.65%, reactive 1.76-2.44%; irregular: PRISM 3.63%, QuantProv-q90 5.30%,
   headroom 6.37-6.46%, reactive 3.04%.
2. **Retained capacity (rule 2).** PRISM's lead over the unsmoothed rules at 15 and 240 min (violating-window points, PRISM minus the rule):

   | Against | 14.5 s, 15 min | 14.5 s, 240 min | 12 s, 15 min | 12 s, 240 min |
   |---|---|---|---|---|
   | PredHead (unsmoothed headroom) | −0.24 [−0.45, −0.03] | −0.18 [−0.33, −0.02] | −0.24 [−0.52, 0.04] | −0.39 [−0.85, 0.08] |
   | QuantProv-q90, no smoothing | −0.30 [−0.48, −0.11] | −0.15 [−0.33, 0.04] | −0.30 [−0.77, 0.17] | −0.09 [−0.37, 0.19] |
   | PRISM, no smoothing | +0.03 [−0.05, 0.11] | −0.03 [−0.11, 0.05] | +0.09 [−0.41, 0.59] | +0.15 [−0.37, 0.67] |

   Every change between 15 and 240 min is within 0.5 points, so the runs show **no sign of retained capacity** (consistent with adaptation). This
   test has little power here: the lead at 15 min is at most 0.3 points, so it could not shrink by the 0.5-point margin; what the runs do show is
   that the lead does not depend on the distance from the known spike.
3. **Smoothing (rule 3).** Each rule against its unsmoothed twin: QuantProv-q90 at most 0.09 points (14.5 s) and 0.18 (12 s) in any scenario;
   PredHead+S at most 0.18 (14.5 s) and 0.39 (12 s; +0.30 [0.01, 0.59] at 120 min, smoothing slightly worse); PRISM within 0.03 points at every
   offset at 14.5 s and 0.65 points fewer [−1.19, −0.12] under irregular bursts, at 12.6% higher cost; at 12 s no difference shown. Smoothing's
   cost: PRISM +2.4% to +3.3% (14.5 s), the others at most 1% or not distinguishable from 0.
4. **Irregular, non-recurring bursts** give PRISM its largest lead: at 14.5 s 1.28 to 1.46 points fewer violating windows than headroom, the q0.9
   rule (with or without smoothing) and reactive provisioning, at 23.7% to 41.1% higher cost; at 12 s 1.67 to 2.83 points fewer than the
   calibrated rules and headroom, but PRISM exceeded the 2% target (3.63%) and was not more compliant than reactive provisioning (+0.60 points
   [−1.00, 2.20]). At every other placement PRISM cost 15.2% to 17.9% more than the q0.9 rule and headroom at 14.5 s (6.3% to 11.8% at 12 s).

## Reading for R2-Maj-18
On these traces PRISM's small compliance lead under unseen bursts does not depend on how far the burst is from a known spike, and smoothing hardly
contributes to it: retained capacity does not explain it. The lead is largest for irregular bursts, where it is paid for with 24-41% more cost. The
fast-simulator account of the new-spike scenario (smoothing holds about 61% of the earlier spike's capacity) is not reproduced in closed loop
under Configuration B, where smoothing changed the calibrated rules' and headroom's compliance by at most 0.18 points at 14.5 s.

## Limits
- Five development traces; Configuration B only; bursts as defined by the burst source of the plans (six-hourly and early-week bases).
- The burst workloads are their own base traces, so their costs are not comparable with dev_B's.
- The retained-capacity test is insensitive when the lead itself is small (see 2).

## Use
- Register: Section VI-D after the second observation (ER-517b); new Supplementary Section S29d with Table R3-T19 (ER-935).
- Tracker: R2-Maj-18 Partially fixed until the audit of cycle 2; C5's gates G1-G9, G14, G15 PASS.
