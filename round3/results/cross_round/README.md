# Cross-round results (Round 3, cross-round regression phase)

The tables, readings and verification records of the cross-round regression phase, copied byte for byte from the working folder in which they
were produced (there `09_cross_round_regression/analyses/` and `runs/`). The code that produced them is in `round3/analysis`, the plans in
`round3/plans`, and the reading rules, fixed before any run, in `round3/protocol/reading_rules_cross_round.md` and its addendum 1.

| Folder or file | Content |
|---|---|
| `tables/` | R3X-T01, R3X-T01o, R3X-T01r: activation-lag sweep (development, Configuration B); R3X-T02: start-up truncation sweep (development, Configuration B); R3X-T03 … T06: post hoc descriptions of the stored held-out outputs (cold-hit estimate, severity of violating windows, risk budget against violating windows, what sets PRISM's capacity) |
| `notes/` | the readings of the two sweeps by the prespecified rules (L1-L11, T0-T4) |
| `logs/` | the producing, verification and self-test logs; `attempts/` keeps the two superseded attempts of the post hoc reanalysis (a float32 floor defect; a frontier restriction), whose tables were replaced; HIP-R1 and HIP-R1b record the bit-for-bit reproduction of the published simulator; R3X-K1 and R3X-K2 are independent rechecks of two Cycle-4 tables |
| `run_checksums/` | SHA-256 lists of the raw outputs of the three sweep runs (about 38 MB; not in the repository) and of the interrupted run before it was resumed (deviation X-4) |
| `provenance_manifest_cross_round.csv` | for each table and reading: SHA-256, producing script, its commit (public identifier, and the original one that the logs cite), configuration, inputs and evidence class |
| `SHA256SUMS` | SHA-256 of every file in this folder |

- **Evidence classes.** The sweeps are development evidence (estimates with 95% t intervals over five traces; no decisions); R3X-T03 … T06 are
  post hoc descriptions of prespecified runs. Neither is confirmatory.
- **Commit identifiers.** The logs cite the commits as they were made; `PROVENANCE_MAP.md` (Round-3 section) maps each to its public identifier.
