# Data availability

What this repository makes public, what it withholds and why, and how to obtain or regenerate what is not here. Licences:
[`LICENSE-DATA.md`](LICENSE-DATA.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Public in this repository

| Material | Where |
|---|---|
| Code: the PRISM controller, the baselines, the fast simulator and the closed-loop event-level simulator (Python reference and C engine), the synthetic workload generator, experiment drivers, analysis and verification scripts, tests | `prism-repro/`, `round3/prism_r3`, `round3/native`, `round3/analysis`, `round3/tests`, `round3/selftests` |
| The Round-3 protocol, fixed before any held-out trace existed, with its freeze manifest, RFC 3161 time stamp and verification steps; deviations; reading rules; seeds and run plans | `round3/protocol/` (time stamp: `round3/protocol/freeze_timestamp/`), `round3/plans/` |
| Results: every Round-3 table, figure, note and log, with a provenance manifest (SHA-256, script, commit, configuration, inputs and command for each table and figure); cross-round regression results | `round3/results/`, `round3/results/cross_round/` |
| Generators of the article's data-driven tables and figures, and a crosswalk from every table and figure of the final article and supplement to its repository sources | `round3/analysis/article/`, `round3/results/article/` |
| Round-2 code, configurations, stored outputs and reproduction inputs | `prism-repro/` (see `REPRODUCIBILITY.md`) |
| Sanitized AWS Lambda measurements: invocation-level records of the 22 Nov 2026 measurement campaign and the 25 Nov 2026 live replay (data dictionary in the folder's README) | `round3/data/aws_sanitized/` |
| Sanitized summaries of the 25 Nov 2026 billing export and of the CloudTrail export | `prism-repro/docs/revision/r61_live_run_20261125/sanitized_summaries_20261128/` |
| Traces derived from the Huawei Cloud datasets (CC BY 4.0, with attribution) | `prism-repro/data/real/` |
| Environment specifications | `round3/protocol/environment_lock_windows.txt`, `prism-repro/requirements.txt` |

## Not in this repository

| Material | Reason | How to obtain or check it |
|---|---|---|
| Raw outputs of the Round-3 simulation runs (about 0.9 GB of per-week JSON and NPZ files) | size | Regenerate them with the commands in `round3/PROVENANCE.md`. The SHA-256 lists in `round3/results/run_checksums/` identify the original files. Regenerated files carry their own time stamps and an engine binary of their own build, so compare their values, not their bytes (`round3/analysis/platform_check.py`, `round3/tests/full_week_equivalence.py`). The run folders `dev_B_linux`, `dev_B_pilot`, `historical_C1_C3`, `platform_diagnosis` and `concurrency_search`, and the three stopped or failed pilot attempts `failed_dev_B_pilot_*` (together about 0.1 GB), have no public SHA-256 list |
| Raw AWS logs, CloudTrail records and billing exports | they contain account identifiers, request identifiers and resource names | The sanitized records above support the article's AWS values. `round3/analysis/aws_sanitized_verify.py` recomputes 18 of them; the others cannot be recomputed from public data. Repeating the measurements needs an AWS account, and charges apply |
| Third-party datasets used for published aggregates (Huawei Public Cloud Trace 2025 cold starts and runtime table, SeBS artifact, Azure Functions 2019) | not redistributed here | Sources, versions and per-file SHA-256: `prism-repro/docs/reproducibility/DATA_SOURCES.md` and `third_party_inputs.tsv` |
| Reviewer comments, reviewer identities and editorial correspondence | confidential | - |
| Panel (a) of Supplementary Fig. S1 | carried from the first resubmission | `round3/results/article/final_numbering_crosswalk.csv`. Supplementary Figs. S2 to S4 are Round-2 figures that `prism-repro/docs/reproducibility/make_figures.py` regenerates |

Synthetic traces are not stored: they are regenerated deterministically from the seeds in the protocol and in `round3/plans/`.
