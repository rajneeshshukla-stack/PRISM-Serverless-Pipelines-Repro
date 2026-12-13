# Licences of this repository: software, data and results

Two licences apply to the authors' material. Which one applies to a file is decided by the file's type, as follows.

## Software: Apache License 2.0

Files of these types are licensed under the Apache License, Version 2.0 ([`LICENSE`](LICENSE); notices in [`NOTICE`](NOTICE)):

- source code, scripts and tests: files with the extensions `.py`, `.c`, `.h`, `.sh` and `.patch`;
- build and dependency files: `.toml` and `.yml` files, and files named `Makefile`, `Dockerfile`, `requirements.txt`,
  `environment_lock_windows.txt`, `.gitignore` and `.gitattributes`.

This covers the PRISM controller and the baseline policies, both simulators (the Python reference and the C event engine), the
synthetic workload generator, the experiment drivers, the analysis, verification and table and figure scripts, and the tests.

## Data and results: CC BY 4.0

Every other file is licensed under the Creative Commons Attribution 4.0 International licence (CC BY 4.0),
https://creativecommons.org/licenses/by/4.0/legalcode, except the material listed under "Exceptions". This includes:

- the configurations, run plans and selection locks (JSON), stored simulation outputs, result tables, figures, notes and logs;
- the protocols, their deviation records and the authors' freeze manifest;
- the sanitized AWS measurements and billing summaries, which the authors measured on their own account (account identifiers,
  request identifiers and resource names were removed before publication; the raw logs and billing exports are not in the repository);
- the documentation, including the README files and checksum lists.

## Exceptions

0. **`LICENSE`** is the unmodified text of the Apache License 2.0; the authors do not license it.
1. **Huawei-derived traces** (`prism-repro/data/real/huawei_fn*.csv` and `prism-repro/data/real/huawei2025_region2_r29/r2_*.csv`).
   They are adapted from datasets that Huawei's Systems Infrastructure Research lab released under CC BY 4.0
   (https://github.com/sir-lab/data-release). They are shared under CC BY 4.0, and any reuse must keep the upstream attribution
   given in `prism-repro/data/real/README.md` and `prism-repro/data/real/huawei2025_region2_r29/README.md`.
2. **Time-stamp authority material** in `round3/protocol/freeze_timestamp/`: the RFC 3161 reply (`PROTOCOL_FREEZE_MANIFEST.tsr`),
   its text rendering (`PROTOCOL_FREEZE_MANIFEST.tsr.txt`, the output of `openssl ts -reply -text` on the reply) and the authority's
   certificate chain (`tsa_chain.pem`). The time-stamp authority issued the reply and the certificates. They are included unchanged
   so that anyone can verify the time stamp. The authors do not license them.
3. **Aggregates of third-party datasets.** Some result files are aggregates that the authors computed from third-party datasets the
   repository does not redistribute: the Huawei Public Cloud Trace 2025 cold starts and runtime table, the SeBS artifact and the
   Azure Functions Dataset 2019, each released under CC BY 4.0 (for SeBS, the licence of its Zenodo record; the GitHub copy used has
   no licence file, see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)). The aggregates are shared under CC BY 4.0. Reusers should credit
   those datasets as well, as [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) describes.

## Not covered by these licences

These licences do not cover material that is not in this repository: the article and its supplementary material (their licence
is set by the publisher), the peer reviews, the third-party datasets themselves, and the withheld raw AWS logs and billing exports.
Some files in the repository are working records of the revision, such as draft captions, draft table rows, draft replies and
figures that the article also uses. They are licensed as research records under CC BY 4.0. That licence does not license the
article, its supplementary material or the response to the reviewers, whose terms are set separately.

## Attribution

Cite the article ([`prism-repro/CITATION.cff`](prism-repro/CITATION.cff)) and this repository, give the licence, and state any
changes you made. When you redistribute the software, keep `LICENSE` and `NOTICE` with it.
