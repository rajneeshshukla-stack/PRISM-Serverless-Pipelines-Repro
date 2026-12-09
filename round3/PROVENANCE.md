# Round 3: where every result comes from

Each principal table and figure of the Round-3 revision, with the code, configuration, inputs and command that produce it. Run folders are created by
`round3/prism_r3/driver.py`; every stored result records the hashes of its plan, code, engine binary, forecast file and (test weeks) selection lock.
Environment: `round3/protocol/environment_lock_windows.txt` (Windows 11, CPython 3.12.9, one thread per process, `PYTHONHASHSEED=0`); the engine is built from
`round3/native/des_engine.c` with `round3/native/build.py`.

## Held-out evaluation under Configuration B (prespecified)

| Result | Produced by | Configuration and inputs |
|---|---|---|
| Protocol, seeds, plans | `round3/protocol/PROTOCOL_v3.md`, `seeds_v3.json`, `round3/plans/confirmatory_{B,A}.json` | frozen at the commit tagged `protocol-v3-frozen`; manifest and RFC 3161 time stamp kept with the outputs |
| Runs | `python round3/prism_r3/driver.py run round3/plans/confirmatory_B.json <out> --confirm=<plan sha256> --stages=forecast,val`, then `--stages=test --lock=<sha256 of selection_lock.json>` | 40 seeds from `SeedSequence(20261209)`; Configuration B |
| Paired comparisons, Holm, frontiers, matched compliance (tables R3-A_*) | `python round3/analysis/confirmatory.py <out> <tables> --prefix=R3-A` | the run folder above |
| Risk model, fallback, Erlang-B by phase, violating windows (R3-D_*) | `python round3/analysis/diagnostics.py <out> <tables> --prefix=R3-D` | the same |
| Configuration contrast (R3-A0_*) | `python round3/analysis/configuration_contrast.py <B run> <A run> <tables>` | `confirmatory_A.json`: first 25 seeds, Configuration A |
| Linux check (R3-T26*) | the same driver commands on Linux for the first three seeds; `python round3/analysis/platform_check.py <Windows run> <Linux run> <tables> --label=...` | WSL2 Ubuntu, the same package versions |
| Figures (R3-F*) | `python round3/analysis/figures.py <tables> <figures>` | the tables above |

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

The tables themselves, with SHA-256 checksums and the commit that last changed each producing script, are listed in the provenance manifest delivered with the
revision materials.
