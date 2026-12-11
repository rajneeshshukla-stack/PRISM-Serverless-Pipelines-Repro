# Platform dependence: source found and removed (R2-Maj-22)

**Evidence class:** platform diagnostic and development runs (trace 101-105); the prespecified held-out Linux check (first three held-out traces, item 7).
**Tables:** `R3-T25_platform_diagnosis.csv`, `R3-T26a-d_dev_B_trace101_windows_linux_*.csv`, `R3-T26e_forecaster_perturbation_development.csv`,
`R3-T26a-d_heldout_B_first3_windows_linux_*.csv`.
**Code:** `round3/analysis/platform_diagnosis.py`, `round3/analysis/platform_check.py`; `clock_decimals` in `prism-repro/src/prism_repro/{config,features}.py`.

1. **Where the platforms part.** Random draws, arrival counts and 18 of 20 feature columns are identical on Windows and Linux. The sine and cosine of the time of
   day differ in the last bit in 3-4% of rows (largest relative difference 2.2e-16): the two platforms' mathematical libraries round them differently.
2. **How it grows.** That bit moves some minutes across a histogram bin edge, so the boosted trees grow differently (first differing tree: number 2 of the q0.99
   model, 4 of q0.9, 19 of q0.1, 26 of q0.5). Single q0.9 forecasts then differ by up to 44%.
3. **Training is deterministic.** Trained on the same feature matrix, all 800 trees are identical on both platforms.
4. **Removed for Round 3.** The two columns are rounded to 12 decimals (off by default, so the submitted results are unchanged). Their bytes are then identical on
   both platforms (test `round3/tests/test_portable_features.py`; run on Linux again at the end of cycle 1: 07_audit/tests_cycle1_linux.log, 4 of 4 passed).
5. **Verified on a whole trace.** Development trace 101 run from the seed on Windows and on Linux (forecasts, tuning of every family at both deadlines, four test
   weeks): 6.3 million values compared; every selection, decision, cost and outcome identical. 176 calibrated quantiles and 3 PRISM summary values differ in the
   16th digit (from one exponential), without effect on any decision.
6. **What such noise does to conclusions.** Rounding is itself a last-bit perturbation of the training, so the development evaluation was run with and without it:
   8 of 40 selections changed, and the five-trace paired differences moved by up to 3.1 points of cost (C1′ at 12 s, where the call moved from "no difference
   shown" to "PRISM costlier") and 0.38 points of violating windows. At 14.5 s no call changed. Training noise of this kind varies between traces anyway and is
   inside the between-trace spread that the held-out intervals over 40 traces measure; this is why five-trace and single-trace comparisons, including the
   Round-2 Windows/Linux difference of 2.11% against 2.62%, should not be over-read.
7. **Held-out check (PROTOCOL_v3, section 10): PASS.** The first three seeds of the held-out list (1429638897, 2299446908, 1184500159) were run again under WSL2
   Ubuntu from the pinned LF clone at 460e662 (clean; the same numpy, scipy and scikit-learn versions as on Windows, CPython 3.12.3 against 3.12.9; native engine
   `libdes_engine.so` built from the same hashed source; the same code hash 8cd3c339), from forecaster
   training to the four test weeks, and compared with the Windows run `confirmatory_B` by `platform_check.py`, once, from the frozen worktree
   (`04_results/logs/R3-T26_heldout_B_first3_windows_linux.log`). 28.3 million values in 75 kinds of output: all 36 selected settings (6 families x 2 deadlines x
   3 traces), every cost (`cost`, `cost_ext`, `ext_parts`), outcome and per-epoch or per-minute decision (capacity, memory, cold starts, late records) identical;
   474 values in 5 kinds differ, all in the last bits (largest relative difference 6.2e-15): 423 calibrated quantiles, 35 summary statistics of the risk model,
   2 mean latencies and 14 entries of the cost breakdown, whose totals are identical. No paired comparison moved (0.000 points of cost and of violating windows on
   every trace), so the check passes under the protocol's rule. Before any Linux test week, the Linux selection files were compared with the committed Windows lock:
   they differ only in their stamps (engine binary, forecast-file hash, finish time); the selected settings and validation costs are equal.
   Run record: 17:25-18:46Z; the WSL memory guard stopped the distribution twice (available commit below 4.0 GB on consecutive samples; D-027 one worker, D-028
   restart at the minimum); every finished run was checkpointed and reused, 0 failures. Outputs hashed: `03_runs/SHA256SUMS_confirmatory_B_linux.txt` (49 files).
8. **Not done.** The Round-2 comparisons were made with the submitted build (without the rounding) and were not rerun on Linux; their platform caveat stays
   (ER-702). No container: Docker is not available on the machine; the frozen environment is the hashed lock `round3/protocol/environment_lock_windows.txt`.
