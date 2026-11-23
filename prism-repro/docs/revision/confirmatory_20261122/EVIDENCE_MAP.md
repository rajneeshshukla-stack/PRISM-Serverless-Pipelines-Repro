# Reviewer-to-evidence map for the 13 target comments (22-23 Nov 2026)

**Sources:**
- Wording: `review-inputs/detailed review comments.txt`.
- Baseline tracker: `PRISM_Tracker_dispositions_aws_ce_requery_verified_20261122-160015.xlsx`, SHA-256
  `aacfc8da...`, with an identical copy in `PRISM_tracker_backups`. Totals: [status removed]
.
- Branch `closed-loop` at fd8b01a.

ID case is preserved: R5.M7 is [reviewer], and R5.m4 and R5.m5 are minor comments 4 and 5.

**Criterion (tracker About sheet):**
- **[status removed]:** at least one substantive request resolved, another open.
- **[status removed]:** substantive work or verification remains, and no substantive request is resolved.
- **Fixed:** only when the full request is satisfied, including any manuscript edit.

The manuscript is not in the repository, so no comment can be Fixed in this pass.

**Labels:**
- CONF: prespecified confirmatory (C1-C3, seeds 106-130).
- EXPL: exploratory.
- POST HOC: uses test-week knowledge.
- PRE-CAL: assumed constants.

All results below are PRE-CAL.

| ID | Reviewer wording (key clause) | Subrequest | Evidence (artifact: result) | Still needed | Criterion for "addressed" |
|---|---|---|---|---|---|
| R2.1 | [reviewer request removed] | [reviewer request removed] | `run/summary.txt`, `run/tables/` (CONF): C1-C3 in the closed-loop event-level simulator. `checks/smoke_check_101.json`: exact attainment and telemetry cutoff verified | [status removed] | [status removed] |
| R2.1 | | [reviewer request removed] | not pursued; (a) is taken | [status removed] | [status removed] |
| R2.18 | [reviewer request removed] | [reviewer request removed] | 25 confirmatory traces (seeds 106-130) in C1-C3, plus the C3 configuration (12 s deadline); traces checked against the manifest (`trace_verification.json`) | [status removed] | [status removed] |
| R2.18 | | [reviewer request removed] | prespecification frozen in d16fbea, before any run on seeds 106-130; every output here carries its label | [status removed] | [status removed] |
| R3.3 | [reviewer request removed] | [reviewer request removed] | C1-C3 (CONF) at event level. `checks/r33_match_check.json`: the event-level evaluation is bit-identical when the matched-draw parameter changes 0.45 to 0.90, while the fast simulator's changes (README, R3.3) | [status removed] | [status removed] |
| R3.3 | | [reviewer request removed] | proposal K3 | [status removed] | [status removed] |
| R3.6 | [reviewer request removed] | [reviewer request removed] | `../regeneration_20261122/`: tables regenerated at fd8b01a in one environment, compared table by table with the stored ones | [status removed] | [status removed] |
| R3.6 | | [reviewer request removed] | repository prepared locally | [status removed] | [status removed] |
| R4.2 | [reviewer request removed] | [reviewer request removed] | closed loop: tests 30/30 and the smoke check (cutoff 5k-2 at every decision; no lookahead with GBM forecasts). Exact attainment: smoke check B (6,122,799 of 6,122,799 requests counted). Primary evaluation: C1-C3 (CONF) | [status removed] | [status removed] |
| R4.10 | [reviewer request removed] | [reviewer request removed] | `../graphical_abstract_20261122/`: inputs verified against Table V | [status removed] | [status removed] |
| R4.11 | [reviewer request removed] | [reviewer request removed] | REPRODUCE.md, KNOWN_ISSUES.md and PROVENANCE.md hold it; proposal E10 | [status removed] | [status removed] |
| R4.11 | | [reviewer request removed] | C1-C3 give the primary evaluation and main table (K1, K2) | [status removed] | [status removed] |
| R5.M7 | [reviewer request removed] | [reviewer request removed] | audit in `../regeneration_20261122/` (R5.M7 section), against the tables the reviewer cites, on regenerated and confirmatory values | [status removed] | [status removed] |
| R5.m4 | [reviewer request removed] | [reviewer request removed] | `../regeneration_20261122/` per-trace tables, with the missing combinations run | [status removed] | [status removed] |
| R5.m5 | [reviewer request removed] | [reviewer request removed] | `../graphical_abstract_20261122/`: inputs, title, caption | [status removed] | [status removed] |
| R6.4 | [reviewer request removed] | [reviewer request removed] | C1 (CONF), PRISM against QuantProv-q90: same GBM forecaster and conformal offset, same 0.85 scale-in rule (smoke check D: forecast arrays identical) | [status removed] | [status removed] |
| R6.5 | [reviewer request removed] | [reviewer request removed] | C1-C3 on 25 traces, paired 95% t intervals (df 24), direction counts, prespecified criteria | [status removed] | [status removed] |
| R7.6 | [reviewer request removed] | [reviewer request removed] | C1-C3 (CONF) classifications by the prespecified criteria; the 1.0% matched-compliance comparison regenerated (POST HOC) | [status removed] | [status removed] |
| R7.6 | | [reviewer request removed] | as (a) | [status removed] | [status removed] |
