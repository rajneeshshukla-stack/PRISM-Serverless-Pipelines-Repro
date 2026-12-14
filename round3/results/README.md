# Round-3 results

The tables, figures, notes and logs of the Round-3 revision, copied from the working folder in which they were produced. There the folder is
called `04_results/`, so the paths in `provenance_manifest.csv` start with `04_results/`: read them as `round3/results/`.

| Folder or file | Content |
|---|---|
| `tables/` | the 161 result tables (158 CSV, 3 JSON), labelled R3-A* (held-out evaluation under Configuration B), R3-A0* (configuration contrast), R3-D* (diagnostics), R3-T* (reanalyses and development studies) |
| `figures/` | R3-F1 to R3-F5, each as PNG, PDF and the plotted data (CSV); R3-F6, the proposed graphical abstract, with its drawn values (CSV) and drawn texts |
| `notes/` | the 24 notes that read the results, one per question or study |
| `logs/` | the 113 logs of the runs, analyses and independent checks |
| `provenance_manifest.csv` | for each of the 180 tables and figures: SHA-256, producing script, the script's commit, the code the producing log records, configuration, inputs, command and evidence class |
| `run_checksums/` | SHA-256 lists of the raw run outputs of 36 run folders (both held-out runs, the Linux check, the development anchor and every sweep) |
| `SHA256SUMS` | SHA-256 of every file in this folder outside `cross_round/` |
| `cross_round/` | the results of the cross-round regression phase (sweeps under Configuration B, post hoc descriptions of the held-out outputs, reproduction records), with their own `README.md`, provenance manifest and `SHA256SUMS` |

- **Byte identity.** Every table and figure here has the SHA-256 that the manifest records.
- **Logs.** 42 logs contained local paths. In the copies here, those path prefixes are replaced by `<V38>` (the working folder), `<repository>`
  (this repository), `<env>` (the Python environments), `<scratch>` (the scratch folder of the session that ran the self-tests) and `<home>` (the
  user's home folder); nothing else is changed. The planting scripts of the self-tests are in `round3/selftests`. `logs/SANITIZED.csv` gives
  each such file's original and published SHA-256.
- **Not here.** The raw run outputs (about 0.9 GB of per-week JSON and NPZ files) are not in the repository. The commands in `round3/PROVENANCE.md`
  regenerate them from the frozen code, plans and seeds, and `run_checksums/` lets them be checked. The sanitized AWS records are in
  `round3/data/aws_sanitized`; the freeze manifest and its time stamp are in `round3/protocol/freeze_timestamp`.
