# Deviations of the cross-round regression phase (after cycle 4)

Recorded on the local branch round3-cross-round-regression. PROTOCOL_v3, its freeze manifest, DEVIATIONS_v3.md and the reading rules of the phase
(reading_rules_cross_round.md, d907af0) are not edited.

## X-1. The phase's three plans were first added to a frozen file (found 2026-12-11 07:01Z, corrected before any sweep table was read)

- **What happened.** d907af0 (05:56:34Z) wrote the plans dev_B_lag_05, dev_B_lag_10 and dev_B_untruncated by adding eleven lines to
  `round3/plans/make_plans.py`. That file is in PROTOCOL_v3's freeze manifest (`freeze.py`, FROZEN), and it had not changed since the freeze
  (460e662) in cycles 1-4: every cycle-3 plan was written before the freeze. `freeze.py verify` on the phase branch therefore reported
  `make_plans.py` as changed since the freeze, besides `round3/analysis/confirmatory.py` (deviation D-1 of DEVIATIONS_v3.md, eb9d643, which the
  research branch at f52253f reports as well).
- **Effect on results: none.** The eleven lines only added three new entries to the dictionary of plans; the 36 frozen plans were regenerated
  byte-identically at d907af0, no frozen plan, seed, grid or rule changed, and the runs read the plan files, not the generator.
- **Correction.** `make_plans.py` restored to its frozen content (byte-identical to 460e662 and f52253f); the same lines moved unchanged to
  `round3/plans/make_plans_cross_round.py`, which imports the frozen generator instead of editing it. The three plan files it writes are
  byte-identical to d907af0's (SHA-256 28b0cca7f42c135d…, 39723301d966c028…, 44ccdcb2ace4d3be…, as listed in the reading rules and recorded by
  the runs at their start). After the correction `freeze.py verify` reports only `confirmatory.py` (D-1), as on the research branch.
- **Found by** the implementing agent while preparing the protocol-integrity gate (Phase M), before the readings of the sweeps.

## X-2. Rule L6 evaluated over both deadlines at once; two Round-1 requests not covered by L1-L8 (found by the independent audit, pass 1, XA-04 and XA-08; corrected before any sweep table existed)

- **What happened.** The mechanical readings (0abdf20) put a lag in L6's value region only if PRISM added value at both deadlines, whereas rule (3)
  of the R3-T16 reading, to which L6 refers, is evaluated per deadline. Rules L1-L8 did not cover Round-1 R1.3(b) [reviewer text removed] or the RQ3 and RQ4 parts of R5.M2, which the phase says E1 answers.
- **Correction.** `reading_rules_cross_round_addendum_1.md` (L6' per deadline; L9 offset by lag; L10 memory by lag; L11 matched-compliance cost not
  computable from development plans), `offset_by_lag.py` with an independent `verify_offset_by_lag.py`, and the readings script updated, all
  committed before any R3X-T01 or R3X-T02 table was computed. 0abdf20 itself was committed when 19 of the 20 dev_B_lag_05 test weeks existed;
  their outcome values had not been read (the run logs report run counts and durations only).

## X-3. One statement of the reading rules is inaccurate for RA-5 (found by the independent audit, pass 1, XA-10)

- The rules say the values of RA-1 to RA-5 "were not known when these rules were written". RA-5's Configuration B shares were known in cycle 4
  (R3-D2_prism_frontier_summary.csv: budget binding 0.00124% and smoothing 57.35% at 14.5 s; ER-605 "0.02% of held-out epochs"), and the development
  value of the cold-hit estimate (0.133, at the floor 59.6%) was in note R2-Maj-25_cold_hit_floor.md. RA-5 under Configuration B therefore recomputes
  known values independently (from the NPZ arrays); RA-1's held-out values and RA-5's Configuration A values were new. The text rules of RA-1 and
  RA-5 do not depend on the values, so no reading changes.

## X-4. The untruncated sweep was interrupted by the host and resumed (2026-12-11; recorded before any of its outputs was read)

- **What happened.** The session that ran the sweeps ended at about 08:09:35Z, while dev_B_untruncated was in its test stage; the supervisor and
  the driver stopped with it (no Python process remained). At that point traces 101-103 had all four test weeks, trace 104 three, trace 105 none;
  validation, selections and the selection lock existed for all five traces. The driver had written no failure; its per-run checkpoints
  (104/partial_test_new_spike, 105/partial_test_stationary) held the runs completed within the unfinished weeks.
- **Resumption.** The same plan file (SHA-256 44ccdcb2…), the same frozen runner (r3_runner at 460e662, clean), the same output folder and the same
  guard (supervise.py, 2 workers) — the driver's own resume path, which reuses a checkpointed run only if plan and code hashes match and leaves
  completed weeks untouched. The simulation is deterministic, so the resumed weeks are those an uninterrupted run would have written.
- **Checks.** SHA-256 of every output file before the resumption (runs/SHA256SUMS_dev_B_untruncated_before_resume.txt) compared after it: every
  earlier file must be unchanged; completeness (5 traces x 4 test weeks) and an empty failures.json are required before the tables are computed.
- **Correction (independent audit, pass 2, XA-19).** The two checkpoint folders (104/partial_test_new_spike, 105/partial_test_stationary) held no file
  at the interruption: the checkpoint record (runs/partial_checkpoints_before_resume.txt) is the SHA-256 of empty input, because the listing found no
  file. Both weeks had started seconds before the host ended (08:09:25-29Z) and none of their runs had completed, so the resumed driver computed both
  weeks in full; it reused only the three completed test weeks of trace 104 (whole-week files, byte-unchanged). The statement above that the
  checkpoints "held the runs completed within the unfinished weeks" is therefore corrected: they held none.
- **Second correction (independent audit, pass 3, XA-30).** The first correction says the resumed driver "reused only the three completed test
  weeks of trace 104". It reused every completed stage: the five validation stages and the 15 completed test weeks (all four of traces 101-103 and
  three of trace 104), each unchanged; of trace 104, only its three completed weeks were reused, and the two interrupted weeks (104 new_spike,
  105 stationary) and 105's other three weeks were computed after the resumption.
