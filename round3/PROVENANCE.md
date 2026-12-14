# Round 3: where every result comes from

Each principal table and figure of the Round-3 revision, with the code, configuration, inputs and command that produce it. Run folders are created by
`round3/prism_r3/driver.py`; every stored result records the hashes of its plan, code, engine binary, forecast file and (test weeks) selection lock.
Environment: `round3/protocol/environment_lock_windows.txt` (Windows 11, CPython 3.12.9, one thread per process, `PYTHONHASHSEED=0`); the engine is built from
`round3/native/des_engine.c` with `round3/native/build.py`.

## Held-out evaluation under Configuration B (prespecified)

| Result | Produced by | Configuration and inputs |
|---|---|---|
| Protocol, seeds, plans | `round3/protocol/PROTOCOL_v3.md`, `seeds_v3.json`, `round3/plans/confirmatory_{B,A}.json` | frozen at the commit tagged `protocol-v3-frozen` (460e662); the freeze manifest, its RFC 3161 time stamp and the steps to verify it are in `round3/protocol/freeze_timestamp` |
| Runs | `python round3/prism_r3/driver.py run round3/plans/confirmatory_B.json <out> --confirm=<plan sha256> --stages=forecast,val`, then `--stages=test --lock=<sha256 of selection_lock.json>` | 40 seeds from `SeedSequence(20261209)`; Configuration B |
| Paired comparisons, Holm, frontiers, matched compliance (tables R3-A_*) | `python round3/analysis/confirmatory.py <out> <tables> --prefix=R3-A` | the run folder above |
| Risk model, fallback, Erlang-B by phase, violating windows (R3-D_*) | `python round3/analysis/diagnostics.py <out> <tables> --prefix=R3-D` | the same |
| Configuration contrast (R3-A0_*) | `python round3/analysis/configuration_contrast.py <B run> <A run> <tables>` | `confirmatory_A.json`: first 25 seeds, Configuration A |
| Linux check (R3-T26*) | the same driver commands on Linux for the first three seeds; `python round3/analysis/platform_check.py <Windows run> <Linux run> <tables> --label=...` | WSL2 Ubuntu, the same package versions |
| Figures (R3-F1 to R3-F3) | `python round3/analysis/figures.py <tables> <figures>` | the tables above |
| Proposed graphical abstract (R3-F6) | `python round3/analysis/graphical_abstract.py <tables> <figures> --label=R3-F6` | R3-A1_*, R3-A0_paired_A_and_B.csv, R3-T10a (C1 of Round 2) |

## Reanalyses and development studies

| Result | Produced by |
|---|---|
| C1-C3 under the extended billing model (R3-T10a-c) | `round3/analysis/historical_recost.py run <work>` then `analyse <work> <tables>`; refuses unless all 350 stored weeks are reproduced exactly |
| Table S19 check, Table VIII reproduction (R3-T05, R3-T24) | `round3/analysis/table_s19_check.py`, `round3/analysis/table_viii_reproduction.py` (Linux) |
| Table VIII intervals (R3-T28) | `round3/analysis/table_viii_intervals.py` |
| Closed-loop retuning study, Table S34 additions (R3-T03, R3-T04) | `round3/analysis/closed_loop_retuning_study.py`, `round3/analysis/table_s34_additions.py` |
| Sweeps of correlation, start-up, configuration ingredients, recalibration, bursts, Huawei arrivals | `python round3/plans/run_studies.py <runs> --workers=N [--forecasts=<dev_B forecasts>] <plan> ...`; summaries `round3/analysis/summarise_sweep.py`, `recalibration_study.py`, `bursts_study.py`; figures `sweep_figures.py` |
| Restricted capacity search (R3-T09) | `round3/analysis/concurrency_search.py <dev_B run> <tables> --n=240` |
| Quantile crossing, tail (R3-T11, R3-T12) | `round3/analysis/forecast_checks.py crossing|tail` |
| Static per-stage memory, memory switching (R3-T13, R3-T14) | `round3/analysis/stage_memory.py`, `round3/analysis/switching_study.py` |
| Platform diagnosis (R3-T25) | `round3/analysis/platform_diagnosis.py dump|compare` |
| Warm-miss probability against stage correlation (R3-T08) | `round3/analysis/dependence_warm_miss.py` |
| AWS values recomputed from sanitized records (R3-T01, R3-T02) | `round3/analysis/aws_sanitized_verify.py round3/data/aws_sanitized <tables>` |
| Regional list prices (R3-T22) | `round3/analysis/list_prices.py` |
| Consolidated table of experiments (R3-T20) | `round3/analysis/evidence_map.py` |
| Regime table (R3-T27, R3-T27b) | `round3/analysis/regime_table.py` |
| Readings of the development studies by the rules committed before their runs (`round3/protocol/reading_rules_cycle3.md`) | `round3/analysis/startup_reading.py`, `recalibration_reading.py`, `recalibration_operating_points.py`, `bursts_reading.py`, `family_reading.py`, `configuration_dependence.py`, `selection_edge_check.py` |
| Tight deadlines (R3-T17b), smoothing pairs of the closed-loop retuning study (R3-T03f), tail means (R3-T12b) | `round3/analysis/tight_deadlines.py`, `s31_smoothing_pairs.py`, `tail_means.py` |
| Figures of the sweeps (R3-F4, R3-F5) | `round3/analysis/sweep_figures.py` |
| Independent checks | `round3/analysis/verify_*.py` (17 verifiers), each with its log in `round3/results/logs` |

The tables, figures, notes and logs are in `round3/results`. Its `provenance_manifest.csv` gives, for each table and figure, the SHA-256, the producing
script and its commit, the code the producing log records, the configuration, inputs and command. The raw run outputs (about 0.9 GB) are not in the
repository: the commands above regenerate them, and their SHA-256 lists are in `round3/results/run_checksums`.

## Cross-round regression phase (development and post hoc)

| Result | Code | Plans and rules | Raw outputs |
|---|---|---|---|
| R3X-T01, R3X-T01o, R3X-T01r: activation lag 2, 5 and 10 minutes, Configuration B (development) | `round3/analysis/summarise_sweep.py`, `cross_level_pairs.py`, `offset_by_lag.py`; verified by `verify_sweep.py`, `verify_cross_level.py`, `verify_offset_by_lag.py` | `round3/plans/dev_B_lag_05.json`, `dev_B_lag_10.json` (frozen runner 460e662); `round3/protocol/reading_rules_cross_round.md` and addendum 1 | SHA-256 lists in `round3/results/cross_round/run_checksums` |
| R3X-T02: declared 6 s start-up without the 10 s truncation, Configuration B (development) | as above | `round3/plans/dev_B_untruncated.json` | as above |
| R3X-T03 … R3X-T06: cold-hit estimate, severity of violating windows, risk budget against violating windows, what sets PRISM's capacity (post hoc, stored held-out outputs) | `round3/analysis/cross_round_reanalysis.py`; verified by `verify_cross_round_reanalysis.py` | — (stored outputs of the held-out runs) | the held-out runs' lists in `round3/results/run_checksums` |

Tables, readings and logs: `round3/results/cross_round`, with `provenance_manifest_cross_round.csv` (each file's SHA-256, script, commit,
configuration, inputs and evidence class). Deviations of the phase: `round3/protocol/DEVIATIONS_cross_round.md`.

## Final article and supplement numbering (V42)

The crosswalk `round3/results/article/final_numbering_crosswalk.csv` maps every table and figure of the final article and
supplement to the repository files it is built from. The generators of the article's data-driven tables and figures are in
`round3/analysis/article/`; `round3/results/article/README.md` gives their commands and how each output was checked against the
final file. The results keep their original producing commits in `round3/results/provenance_manifest.csv`.
