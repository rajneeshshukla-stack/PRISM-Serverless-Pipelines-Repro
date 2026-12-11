# Final verification of references, notation, versions and cross-references (R2-Min-24, R2-Q4)

Checked 9 Dec 2026 against the submitted LaTeX source and the submitted supplement PDF. Table: `../tables/R3-T23_reference_check.csv`.

| Check | Result |
|---|---|
| 25 references with a DOI, against Crossref | all 25: title, authors, venue, volume, issue, pages and year agree |
| 15 references without a DOI, against the publisher's page (arXiv, USENIX, NeurIPS, JMLR, AWS) | all agree; the AWS pages still carry the cited titles |
| [37] Kleinrock (book) and [42] Claude (product page) | not checked online: no DOI; the product page was not reachable from this machine |
| Citations against the bibliography | 42 cited, 42 listed; none missing, none uncited |
| References to supplementary tables, sections and figures | manuscript 167, supplement 154; every target exists (Tables S1-S34, Sections S1-S30, Figs. S1-S8) |
| Software versions | Python 3.12.9, NumPy 2.4.4, SciPy 1.17.1, scikit-learn 1.8.0: the same in manuscript, supplement and the pinned environment (`01_inventory/environment_lock_windows.txt`) |
| Notation | ρ(m) denotes the miss probability given a cold start; the value "ρ ≈ 0.996" is a correlation. The proposed text gives the correlation no symbol (ER-401), so ρ keeps one meaning |
| AWS INIT rule [39] | re-read: on-demand INIT is billed at the standard on-demand duration price from 1 Aug 2025; provisioned-concurrency functions already included INIT in their billed duration |

Still to do at final proof (by the authors): the access dates of the AWS pages [11], [12], [14], [38], [40] should be updated to the date of the final check.
