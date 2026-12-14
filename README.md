# PRISM — code and results for the paper

Code, configurations, experiment and analysis scripts, and stored outputs for the article *Joint Cost–SLA Provisioning
of Concurrency and Memory for Serverless Data Pipelines: A Chance-Constrained Formulation and a Simulation Study under
Workload Shift* (R. Shukla, E. Ramasamy, V. Shukla, P. Gupta; under review at IEEE Access).

## Access and license
This repository is public. **The software is licensed under the Apache License 2.0 ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE)),
and the authors' data and results under the Creative Commons Attribution 4.0 International license, CC BY 4.0
([`LICENSE-DATA.md`](LICENSE-DATA.md), which defines which files are software and which are data, and lists the exceptions).**
The derived Huawei trace series are redistributed under their upstream CC BY 4.0 license, with attribution (see the data
READMEs). Third-party dependencies, datasets and the time-stamp authority's files keep their own terms
([`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). What is public, what is withheld and why: [`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md). Records written before the licences were chosen say that no license had
been chosen (`CODE_PACKAGE_README.txt`, row G2 of `prism-repro/ASSUMPTIONS_AND_DECISIONS.md` and a dated note in
`prism-repro/PROVENANCE.md`); these files supersede them, and `prism-repro/LICENSE_PENDING.md` is kept only as a pointer.
Dated notes under `prism-repro/docs/revision`, and comments in `prism-repro/scripts/revision/less_structured_region2.py`, that call
the licence of the Huawei 2025 data unresolved or keep its derived traces local are superseded by
`prism-repro/docs/reproducibility/DATA_SOURCES.md` (licence confirmed on 25 Nov 2026); the ten derived traces were then published
in `prism-repro/data/real/huawei2025_region2_r29/`.

## Sanitized history
The history of this repository was rewritten on 2026-11-29 to remove material that must not be public:
- the authors' internal reviewer-concern trackers and their private communication notes (8 files, removed from
  every commit);
- verbatim text of the confidential peer reviews in research records (marked `[reviewer text removed]`);
- in the authors' written records, script docstrings and comments, and commit messages:
  - reviewer-status notes (`[status removed]`);
  - passages that quote or paraphrase a reviewer's request (`[reviewer request removed]`);
  - spelled-out reviewer numbers (`[reviewer]`);
- two administrative consent statements;
- the messages of ten commits that recorded only internal notes (replaced by a neutral message).

Comment identifiers such as R2.14 are kept: the article's supplement uses them to point to these records.
Executable code, data, configurations and results, favorable and unfavorable, are unchanged; in scripts only
docstrings and comments were redacted. Every file not listed in `PROVENANCE_MAP.md` is unchanged. Author and committer
identities and dates are those of the original commits.

Every commit therefore has a new identifier. [`PROVENANCE_MAP.md`](PROVENANCE_MAP.md) maps each original commit to its
sanitized counterpart with the original dates. Commit dates were recorded by the authors' own tools; they are not
independent proof of chronology. The original history is kept by the authors as a private archive. Recorded hashes
(checksum lists and `PLAN.sha256` files) were computed on the original files; for the redacted files,
`PROVENANCE_MAP.md` lists the original and public SHA-256, so each recorded hash can be matched to the original.

The Round-3 commits were published with the same method. In the commits after the frozen protocol (tag `protocol-v3-frozen`, 460e662),
passages of review text in 8 files and one commit message were replaced by the markers above, and `round3/results/SHA256SUMS`
was updated to match. The frozen protocol commit and every commit before it are unchanged; author and committer identities, dates, order
and all other content are preserved. The Round-3 section of `PROVENANCE_MAP.md` maps each original Round-3 commit to its public
counterpart and gives the original and public SHA-256 of each changed file.

## Contents
- **Public:** the code, configurations, experiment and analysis scripts; stored outputs of Round-2 simulations
  (`prism-repro/results`, `prism-repro/docs/revision`; not the Linux run listed below) and every Round-3 table, figure,
  note and log (`round3/results`); the derived Huawei 2025 traces; and sanitized summaries of the AWS measurements, billing
  exports and CloudTrail records. The raw outputs of the Round-3 simulation runs (about 0.9 GB) are not stored; the
  commands in `round3/PROVENANCE.md` regenerate them, and `round3/results/run_checksums` identifies the original files,
  except for the run folders that [`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md) lists as having no public SHA-256 list.
- **Not public:** raw AWS logs and billing exports and account-level records; the outputs of the Linux
  integer-search run behind the reported 1.92% (a Windows reconstruction, 1.88%, is public); the function
  identifiers of the Huawei selection.
- **Partially available:** the cold-hit sensitivity (26 of 40 planned weeks). (Round 2 did not run held-out comparisons
  under the AWS-informed execution model; Round 3 did: see below.)
- **AWS charges:** the final AWS charges attributable to the measurement runs were not determined: that would require the
  final bill (Cost and Usage Report), which was not compared, by the authors' decision (Supplementary Table S33). No
  compared cost depends on them; every compared cost is modeled at a fixed price list. The AWS cost figures in this
  repository are usage-based estimates and provisional billing exports, not final charges.

## Version cited in the article
The article's Data and Code Availability statement cites commit `d08a7ed9e276bd0ad40569b688a584cdadb9287f` (tag
`round3-resubmission`), the scientific snapshot of the submission. The later commits on `main` change documentation only (this
README); code, data, configurations, results and checksums are those of `d08a7ed`. In the README of `d08a7ed`, two statements
are superseded by the "Contents" section above: that stored outputs of every reported simulation are public (the raw Round-3 run
outputs are not stored and are regenerated), and that the final AWS charges were "not yet available" (they were not determined).

## Round 3 (revision, December 2026)
The folder `round3/` holds the work of the third round of review (tag `round3-resubmission`).
- **Protocol:** `round3/protocol/PROTOCOL_v3.md`, fixed before any held-out trace of Round 3 existed, at the commit tagged `protocol-v3-frozen`
  (460e662). The freeze manifest, its RFC 3161 time stamp and the steps to verify them are in `round3/protocol/freeze_timestamp`; deviations are
  in `round3/protocol/DEVIATIONS_v3.md`, and the reading rules of the development studies in `round3/protocol/reading_rules_cycle3.md`.
- **Configurations:** Configuration A (assumed constants, independent stage times) and Configuration B (correlated stage times, execution scaling
  measured on AWS Lambda, declared 6 s start-up). The held-out evaluation of Round 3 uses Configuration B.
- **Code:** the run driver and policies (`round3/prism_r3`), the event engine (`round3/native`), the run plans (`round3/plans`), the analyses and
  their independent checks (`round3/analysis`), and the tests (`round3/tests`).
- **Results:** `round3/results` holds every table, figure, note and log of Round 3, with a provenance manifest that gives each table and figure
  its SHA-256, script, commit, configuration, inputs and command; `round3/PROVENANCE.md` maps the principal results to their commands.
- **AWS measurements:** sanitized invocation-level records and billing summaries in `round3/data/aws_sanitized`, without account identifiers,
  request identifiers and resource names; the raw logs and billing exports are withheld because they contain these identifiers.
- **Not in the repository:** the raw outputs of the Round-3 runs (about 0.9 GB), which the commands in `round3/PROVENANCE.md` regenerate; their
  checksums are in `round3/results/run_checksums`.
- **Licence:** Apache License 2.0 for the software, CC BY 4.0 for the data and results (see "Access and license").
- **Table and figure numbers:** records written during the revision use the numbers of earlier versions; `round3/results/article/final_numbering_crosswalk.csv` maps every table and figure of the final article and supplement to its sources.

## Builds named in the article
| Role | Commit (original identifier) |
|---|---|
| Original submission | tag `v1-submitted` |
| Reporting build (Windows 11, pinned versions) | e00bc4e (fd8b01a) |
| Frozen prespecification (21 Nov 2026) | 110ae1b (d16fbea) |
| Closed-loop development runs (Linux) | 8030df7 (3edc386) |
| Build of Table VIII: development runs under Configuration B (Linux, with the published patch) | 25e4b66 (92e3e68) |
| Reproducibility index | c875932 (2c13534) |
| Sanitized evidence summaries | 3c82c4c (bfe273c) |
| Per-week outputs of the development runs under Configuration B | 7c38c5a (7c522ec) |
| Frozen protocol of Round 3 (9 Dec 2026) | 460e662, tag `protocol-v3-frozen` (no original identifier) |

Reproduction: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) and `prism-repro/REPRODUCE.md`. Stored records cite
original commit identifiers; translate them with `PROVENANCE_MAP.md`. Known limitations:
`prism-repro/KNOWN_ISSUES.md`.

## Correction to a stored record
`prism-repro/docs/revision/confirmatory_20261122/README.md` (line 76) says that PRISM plans with the effective load
of Eq. (14). The code and the article use Erlang-B at the mean load (`src/prism_repro/optimizer.py`, line 39). The
record is kept unchanged.
