# Seven-ID pass (24 Nov 2026): R3.2, R4.4, R4.5, R6.1, R4.10, R5.m5, R7.6

**What was not done:**
- no AWS call, deployment, full confirmatory rerun, commit or push;
- no manuscript, supplement or submitted-figure edit.

**Baseline.** The tracker `PRISM_Tracker_dispositions_billing_recon_datefix_verified_20261124-010546.xlsx` (SHA-256
317081511b40e3cc...) has matching copies, and its totals are [status removed]
.

**Kinds of work:**
- **E**, experiment result;
- **R**, readiness check;
- **D**, draft waiting to be applied in the manuscript pass;
- **S**, source search.

| ID | Exact request | Verified this pass (kind) | Artifact | Remaining action |
|---|---|---|---|---|
| R3.2 | [reviewer request removed] | **S:** no bibliography in any Git ref, so [3] is unconfirmed. **S:** the paper releases only "a subset of our traces" and specifies neither the ARIMA trigger nor the minute-level conversion. The dataset pages call the public trace "small and unspecified" per-application sampling, and they do not address Figures 14-15. No authors' implementation was found. Two third-party reproductions chose uncited triggers (more than 3 out-of-bounds idle times; 50%), and one could not reproduce Figure 15's memory result. **E** (earlier, unchanged): 5 of 7 locked checks passed; A3 and B1 failed. **D:** a reply that keeps the decision-level equivalence separate from any cost or SLA claim, and an unsent inquiry to the authors. | `r32_blocker_20261124/NOTE.md`; `hybrid_reproduction_r32_20261124/` (its README's cost/SLA overstatement corrected) | [status removed] |
| R4.4 | [reviewer request removed] | **R** against code and saved results: one shared size, re-decided hourly (`memory_every` 12), not every epoch; the 8-28% cost difference at identical compliance verified in 3 regimes; PRISM at 13 s used 2048 and 3008 MB; the C3 direction corrected. **D:** an edit checklist with 8 locations. | `notes/manuscript_edit_checklist_20261124.md`; M18(1)-(3) | [status removed] |
| R4.5 | [reviewer request removed] | **R:** use case (SPEC.md), 14.5 s (`config.deadline`) and the AWS quotes verified. **D:** the M7 citation gap fixed (two pages). | checklist; M18(4) | [status removed] |
| R6.1 | [reviewer request removed] | **R:** current code equals the pinned hashes. The affected checks were rerun: self-test 26 of 26 with unclosed-file warnings treated as errors, and the botocore replay check (32 operations). The 81 unit tests were already run after the last change. Matched inputs, the actual PRISM controller, and requested versus readiness-confirmed versus applied settings are covered by named tests. **D:** the run sheet and a sample-size analysis, which shows the run supports only a small-scale demonstration (2 complete 15-minute windows per arm). | `r61_live_plan_20261123/RUN_SHEET_20261124.md`; `local_verification/*_20261124*` | [status removed] |
| R4.10 | [reviewer request removed] | **R:** the draft's inputs equal the Linux T5 new-spike rows exactly; units, intervals and one result set verified; values tabulated for submitted, Windows and Linux. | `graphical_abstract_20261123/`; checklist | [status removed] |
| R5.m5 | [reviewer request removed] | **R:** (a) as R4.10. (b) the title equals the `v1-submitted` CITATION.cff and README title; the older title in `__init__.py` is the likely image title. (c) the caption is narrowed; its last clause is conditional on R2.7 (M18(3)); "1 of 5 traces" is Linux-only. | same | [status removed] |
| R7.6 | [reviewer request removed] | **R:** every number in the reply and K7 checked against the full-precision Linux and Windows outputs (intervals, bracketing, trace counts, ±2%, the pooled and change statistics); the K7 C3 phrasing corrected. | checklist; M18(5) | [status removed] |

**Status.** No row advances under the tracker's rules. No previously open substantive request is newly satisfied:
- R3.2 is blocked.
- R6.1's live validation is unrun.
- R4.4, R4.5, R4.10, R5.m5 and R7.6 are drafts waiting for the manuscript, which stay at their current status by
  precedent.
