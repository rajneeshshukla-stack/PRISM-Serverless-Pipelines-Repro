# R2-Maj-19 — the five Huawei arrival series in closed loop under Configuration B (C6, R3-T21)

Written 2026-12-10 at 04:07Z (cycle 2). **Post hoc arrival-pattern evidence:** five production arrival series (Huawei Private 2023, seeds 201-205),
one validation week and one test week each; closed-loop event-level simulator, Configuration B; estimates with 95% t intervals over the five series;
**no decisions**. Only the arrivals are real: execution times, start-up and prices are those of Configuration B. Reading rule fixed in CYCLE_LOG.md
at 01:27Z, before the run existed.

## Run, tables and verification
- Plan `huawei_B` (committed at 460e662; frozen runner): every family of dev_B (PRISM, PRISM+screen, QuantProv-q90, MemAdapt-q90, PredHead+S,
  Reactive) plus static and scheduled provisioning, tuned by the common rule; on-demand execution at 1024 and 2048 MB as references. 5/5 test weeks;
  21.4 min. Plan check (C6, `--varied=scenarios,seeds,source`): 0 problems. Raw outputs hashed (41 files).
- `R3-T21_means.csv`, `R3-T21_paired.csv` (summarise_sweep.py at 8c3ce6c), recomputed independently (verify_sweep.py): 554 numbers and settings,
  largest relative difference 4.5e-06, 0 above tolerance, 0 flag disagreements; self-test 2 of 2. `R3-T21c_per_series.csv` (per_trace_table.py at
  fe32b97): its means over the series equal R3-T21_means.csv (60 numbers, 0 differences).

## Results (rule: R3-T16 rule 1 for comparable compliance; five series, no decisions)
- Compliance: every forecast-driven family met the 2% target on all five series at both deadlines (PRISM 0.09% at 14.5 s and 0.18% at 12 s;
  QuantProv-q90 = MemAdapt-q90 0.24% and 0.39%; smoothed headroom 0.27% and 0.45%); static 5/5 (0.51%, 0.68%), reactive 4/5 at 14.5 s and 5/5 at 12 s
  (0.77%, 0.74%), scheduled 4/5 (0.95%, 1.34%). On-demand execution: every window violated at 1024 MB (the stage correlation); at 2048 MB 4.58% and
  6.58% of windows, target met on 4 and 3 of 5 series.
- PRISM against the calibrated rules, at comparable compliance: QuantProv-q90 (and MemAdapt-q90, which made the same selections) +6.64%
  [1.82, 11.46] at 14.5 s and +4.43% [−0.81, 9.67] at 12 s, with −0.15 [−0.56, 0.26] and −0.21 [−0.61, 0.20] points; smoothed headroom +7.26%
  [2.37, 12.14] and +5.34% [1.11, 9.57], with −0.18 and −0.27 points. At 14.5 s PRISM cost more than QuantProv-q90 on all five series.
- PRISM against non-predictive provisioning: static −7.68% and −18.12%, scheduled −2.54% and −12.26%, reactive −11.47% and −19.49% (14.5 s, 12 s),
  with −0.42 to −1.16 points; every interval includes zero, because series 204 carries most of their cost (scheduled, static and reactive
  2,014-5,425 USD per week there, against 1,391 for PRISM).
- PRISM+screen made PRISM's selections on every series (identical results).

## Reading for R2-Maj-19
The closed-loop runs under the correlated-stage configuration keep the direction of the submitted fast-simulator replay (Section VI-K, Table S28):
on real arrival patterns PRISM has no cost advantage over the calibrated rules (here it costs 4-7% more, at 14.5 s with an interval above zero) and
its mean cost is lower than that of non-predictive provisioning, without an interval that excludes zero. The wording stays "arrival-pattern evidence".

## Limits
- Five series; one test week each; post hoc; the series are the submitted replay's, not new ones.
- Configuration B's execution, start-up and price model apply to every series; the Huawei functions' own stage times are unknown.
- Two selections sat at the end of their tuning ladders (audit of cycle 2, C2-06): Reactive at u = 4.0 on series 203 at 14.5 s, compliant, with its
  validation cost still falling (USD 932.4 at 3.9, 929.5 at 4.0), so a cheaper Reactive setting may exist and PRISM's difference against Reactive may be
  overstated; Scheduled at 3.0 on series 204 at both deadlines, with no compliant validation setting (4.17%, 6.25%) and the target missed in that
  series' test week (4.17%, 5.51%).

## Use
- Register: Section VI-K, after its last sentence (ER-530); Section S24, a table after Table S28 (ER-936).
- Tracker: R2-Maj-19 Partially fixed until the audit of cycle 2; C6's gates G1-G9, G14, G15 PASS.
