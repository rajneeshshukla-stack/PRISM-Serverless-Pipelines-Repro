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
