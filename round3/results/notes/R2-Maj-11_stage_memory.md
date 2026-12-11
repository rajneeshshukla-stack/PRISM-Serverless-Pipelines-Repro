# R2-Maj-11 — a size per stage against one shared size (C4, R3-T13)

Written 2026-12-10 at 05:15Z (cycle 2). **Development evidence:** five development traces (101-105), four test weeks each; closed-loop event-level
simulator, Configuration B at 14.5 s and 12 s; estimates with 95% t intervals over traces; **no decisions**. **Limited by design:** both arms use one rule
(the offset-scaled q0.9 rule with PRISM's smoothing), sizes are fixed for the whole run, and PRISM is not redesigned for per-stage sizes.
Reading rule fixed in CYCLE_LOG.md at 02:38Z, before the study ran; the verifier was written in 9ffc3b5 before it ran.

## Study, tables and verification
- stage_memory.py on the forecasts of 03_runs/dev_B, 2 workers under mem_watch, 05:01-05:11Z, exit 0, no memory event. For each of the 81 assignments
  of 1024, 2048 and 3008 MB to the four stages: warm miss probability at both deadlines (2,000,000 draws, Configuration B's correlated stage times) and
  GB-seconds per record. Arms: **shared**, the smallest size held by all stages with a warm miss probability of at most 0.5% (the memory-adaptive rule's
  rule); **per stage**, among the assignments with a warm miss probability of at most 0.5% (62 at 14.5 s, 32 at 12 s), the one with the fewest GB-seconds
  per record. Each arm's multiplier tuned on the validation week by the common rule, then the four test weeks run.
  `R3-T13a_stage_memory_assignments.csv` (81), `R3-T13b_stage_memory_runs.csv` (80 runs), `R3-T13c_stage_memory_summary.csv`.
- verify_stage_memory.py: the two arms recomputed from R3-T13a by the stated rule and the summary from the runs: 28 numbers and settings, largest relative
  difference 4.2e-06, 0 above tolerance; self-test: both planted errors found (exit 1). The shared arm against dev_B's stored MemAdapt-q90 test weeks:
  40 of 40 with the same violating windows, largest relative cost difference 4.7e-06. A first run reported 9 of 40 because it compared a percentage kept to
  six significant digits with an absolute 1e-6; corrected in 9cae005 (direct comparison: differences of 0.000 points), logged in the verification log.

## Results by the rule
0. The rule check of the two arms holds (verifier, above).
1. Size per stage minus shared size:

   | Deadline | Per stage (MB) | Shared (MB) | Cost | Violating windows |
   |---|---|---|---|---|
   | 14.5 s | 1024/2048/1024/1024 | 2048 ×4 | +37.1% [+22.4, +51.7] | +1.19 points [−0.34, +2.72] (2.60% vs 1.41%) |
   | 12 s | 2048/2048/2048/1024 | 2048 ×4 | +25.7% [+13.6, +37.8] | −1.24 points [−2.82, +0.35] (3.15% vs 4.39%) |

2. **Per-stage sizing was not cheaper at either deadline**, so it cannot be "at least 2% cheaper at comparable compliance": by the rule, "per stage costs
   more" and sharing one size did not raise cost on these traces. At 12 s the per-stage arm had 1.24 points fewer violating windows at 25.7% more cost
   (interval including zero); at 14.5 s it had more violating windows and cost more. Neither arm met the 2% target at 12 s (3.15% and 4.39%), and
   the per-stage arm did not at 14.5 s (2.60%), so the result is about cost, not about the cost of meeting the target (audit of cycle 2, C2-08).
3. Scope: one rule; PRISM not redesigned. The shared arm reproduces dev_B's MemAdapt-q90 (40 of 40 weeks).

Descriptive (post hoc, not part of the rule): the per-stage assignment needs 6.8% fewer GB-seconds per record at 14.5 s (1.8% at 12 s), but runs closer to
the deadline when warm (warm miss 0.49% against 0.011% at 14.5 s; 0.34% against 0.12% at 12 s), and the q0.9 rule's tuned multiplier rose from 0.2-0.3 to
0.8-1.1 (14.5 s) and from 0.4-0.6 to 0.8-1.0 (12 s).

## Reading for R2-Maj-11
The restriction to one shared size does not hide a cheaper per-stage allocation in this setting: the cheapest per-stage assignment that meets the same
warm-miss allowance spends its savings in execution on capacity, because it leaves less slack for cold starts. This does not show that per-stage
allocation cannot help in general: only fixed sizes, one rule and one workload family were tested.

## Limits
- Five development traces; Configuration B; two deadlines; one rule (the q0.9 rule with PRISM's smoothing); sizes fixed for the run; per-stage
  assignment chosen by execution cost subject to a warm-miss allowance, not by a closed-loop search over the 81 assignments.
- PRISM itself was not run with per-stage sizes.

## Use
- Register: Section VIII, scope of RQ4 (ER-705) and new Section S29f with Table R3-T13 (ER-939).
- Tracker: R2-Maj-11 Partially fixed until the audit of cycle 2; C4's gates.
