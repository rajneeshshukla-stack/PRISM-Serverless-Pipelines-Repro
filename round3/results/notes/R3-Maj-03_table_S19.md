# Table S19: why PRISM costs the same at (14.5 s, ε = 0.02) and (12 s, ε = 0.08)

**Evidence class:** development runs (traces 101-105, Configuration B); re-analysis and exact reproduction of submitted results.
**Files:** `tables/R3-T05_table_s19_check_linux.csv`, `tables/R3-T07a_fallback_configuration_B_stored.csv`, `tables/R3-T07b_fallback_C1_C3_stored.csv`.
**Code:** `round3/analysis/table_s19_check.py` (Linux), `round3/analysis/fallback_stored_runs.py`.

## Result

1. **The values are right.** All ten PRISM test weeks of Table S19 were reproduced on Linux, the platform that produced them: cost, violating-window
   rate and every per-epoch decision are identical to the stored files. The abstract's 18.6-19.2% premium stands.
2. **The fallback was never used.** It ran in 0 of 20,160 epochs (ten runs of 2,016).
3. **The schedules are the same, not only the costs.** On traces 101, 103, 104 and 105, the two settings chose the same capacity and memory in all
   2,016 epochs. On trace 102, where the 12 s setting is ε = 0.03, 1,895 epochs differ.
4. **Why: the risk budget does not set the capacity there.**
   - The budget acts on *memory*. At 14.5 s, 1024 MB misses the deadline for 3.28% of fully warm records, above ε = 0.02; at 12 s, for 11.8%, above
     ε = 0.08. Both settings therefore exclude 1024 MB, and PRISM uses 2048 MB in every epoch.
   - At 2048 MB the budget is slack. A fully warm record misses in 0.014% (14.5 s) and 0.12% (12 s) of cases, so almost every capacity level satisfies
     it, and PRISM takes the level with the lowest *estimated cost*. That estimate does not depend on the deadline, so both settings give one schedule.
   - Direct test: with the budget removed (ε = 0.999, sizes 2048 and 3008 MB), not one epoch changes in these nine runs. On trace 102 at 12 s the budget
     does set the capacity, in 1,831 of 2,016 epochs.
   - Compliance differs between the two settings because the same latencies are judged against 12 s instead of 14.5 s.

## What follows for the paper

- PRISM's premium over MemAdapt-q90 at 14.5 s is **not the price of meeting the risk budget**: it is where PRISM's own cost estimate has its minimum.
  In these runs, 2.4-2.7% of overflow requests were cold starts, but the controller's estimate is floored at 10% and sat on that floor in 72-76% of
  epochs, so it overprices overflow and buys more capacity than the cheapest compliant rule. Whether the floor explains the premium is tested separately.
- The tracker's draft explanation (every epoch infeasible, fallback to the highest capacity) is wrong and is withdrawn.

## Fallback use in the rest of that study (R2-Min-11)

| Configuration B, validation grids | Fallback epochs |
|---|---|
| 14.5 s: ε = 0.005 / 0.01-0.03 / 0.05 / 0.08 | 0.10% / 0 / 1.55% / 0.05% |
| 12 s: ε = 0.005 / 0.01 / 0.02 / 0.03 / 0.05-0.10 | 16.6% / 4.27% / 0.25% / 0.04% / 0 |

At every one of these settings at least one memory size has a warm miss probability below ε, so all fallback epochs are **concurrency-limited**: the
capacity grid (up to 1.15 times the largest scenario) ends too low. None is latency-limited. In the C1-C2 test weeks (Configuration A) the fallback ran
in 2.15% of epochs, as the supplement states, and in C3 in 0.65%.
