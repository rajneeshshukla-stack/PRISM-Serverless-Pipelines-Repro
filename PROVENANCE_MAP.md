# Provenance map of the sanitized history

**Rewrite**
- Date: 2026-11-29.
- Method: `git fast-export` / `git fast-import` (equivalent to `git filter-repo`).
- Author and committer identities and dates and parents are preserved. Messages are preserved, except the
  10 withheld messages and the 3 messages redacted in the second pass, which are marked below.
- The original history is kept by the authors as a private archive (git bundle and mirror, with SHA-256 checksums).

**Removed from every commit (internal records):**
- `notes/build_dispositions_xlsx.py`
- `notes/decisions_pending.md`
- `notes/dispositions.csv`
- `notes/dispositions.md`
- `notes/manuscript_edit_checklist_20261124.md`
- `notes/manuscript_proposals.md`
- `prism-repro/docs/revision/confirmatory_20261122/TRACKER_CONFLICT_PROPOSALS.md`
- `prism-repro/docs/revision/init_vs_memory/CLOSURE_MAP.md`

**Redacted:** 49 files (versions listed below), in two passes.

**First pass.** Text of the confidential peer reviews was replaced by `[reviewer text removed]`. The rules:
- whole sentences of at least 60 characters;
- quoted passages of at least 40 characters;
- any run of at least 8 words;
- the article's own wording quoted by reviewers is not redacted.

**Second pass.** The second pass applied to the authors' Markdown records, to the docstrings and comments of scripts,
to shell comments, and to commit messages.
- Reviewer-status labels and totals, and the status, remaining-work and closure columns of internal audit tables, were
  replaced by `[status removed]`.
- Passages and sentences that quote or paraphrase a reviewer's request were replaced by
  `[reviewer request removed]`.
- Remaining fragments of quoted reviews were replaced by `[reviewer text removed]`.
- Spelled-out reviewer numbers were replaced by `[reviewer]`.

Line breaks were kept, so line numbers in these files are unchanged. Program code was not changed: the syntax tree
of every changed script, without docstrings, equals the original.

Kept:
- comment identifiers such as R2.14, which the article's supplement uses to cross-reference these records, and the
  directory names derived from them.

Not changed, so that recorded evidence and the repository's own checks stay valid:
- the simulator source (`prism-repro/src/`);
- hash-pinned test data (`prism-repro/tests/data/`);
- generated tables and outputs, data files, logs and patches.

Reviewer numbers remain in these files:
- `apply_phaseD.sh`
- `prism-repro/src/prism_repro/des.py`
- `prism-repro/tests/data/des_stage_major_3bd1f33.py`

In `prism-repro/LICENSE_PENDING.md`, two administrative consent statements were replaced by
`[Administrative consent record removed]`. Every other file of every commit is byte-identical to the original (same
git blob identifier).

**Chronology:** the dates below were recorded by the authors' own git tools. They are not independent timestamps.

## Commits (original -> sanitized, in date order)
| Original | Sanitized | Author date | Commit date | Note |
|---|---|---|---|---|
| `9ee61cd7ec8b` | `9ee61cd7ec8b` | 2026-10-30T20:58:54-05:00 | 2026-10-30T20:58:54-05:00 | |
| `1563da72c537` | `ce379d3cf9d3` | 2026-10-30T21:25:32-05:00 | 2026-10-30T21:25:32-05:00 | |
| `28ae9f450377` | `ea08c54b530c` | 2026-10-30T21:42:18-05:00 | 2026-10-30T21:42:18-05:00 | |
| `6988fcd95243` | `0ad18f43154c` | 2026-10-30T21:46:38-05:00 | 2026-10-30T21:46:38-05:00 | |
| `d52f7921c7b4` | `b26cbb9829fa` | 2026-10-31T14:07:31-05:00 | 2026-10-31T14:07:31-05:00 | |
| `b441a24f0956` | `965ad2608db4` | 2026-10-31T18:52:11-05:00 | 2026-10-31T18:52:11-05:00 | |
| `2bd0abd0dc23` | `a809f3f386d8` | 2026-10-31T20:49:54-05:00 | 2026-10-31T20:49:54-05:00 | |
| `3b4bc3318582` | `6f74ff31c4e1` | 2026-11-07T14:32:32-06:00 | 2026-11-07T14:32:32-06:00 | |
| `e28ab919f464` | `67ed52b75dca` | 2026-11-20T19:06:17-06:00 | 2026-11-20T19:06:17-06:00 | |
| `f119bee4ef87` | `0e86a7888e03` | 2026-11-20T19:33:55-06:00 | 2026-11-20T19:33:55-06:00 | |
| `44ef122f0183` | `de314fb9a18d` | 2026-11-20T19:41:10-06:00 | 2026-11-20T19:41:10-06:00 | |
| `8e6f60c2c7a3` | `d448445cf66e` | 2026-11-20T19:48:02-06:00 | 2026-11-20T19:48:02-06:00 | |
| `e160490113eb` | `db0f5df68a89` | 2026-11-20T19:50:27-06:00 | 2026-11-20T19:50:27-06:00 | |
| `e3faa6cedfe1` | `9192899e8bc2` | 2026-11-20T20:03:20-06:00 | 2026-11-20T20:03:20-06:00 | |
| `33d10005cecf` | `9628456c946f` | 2026-11-20T20:27:34-06:00 | 2026-11-20T20:27:34-06:00 | |
| `82463a197827` | `0e77f783a277` | 2026-11-20T20:28:56-06:00 | 2026-11-20T20:28:56-06:00 | |
| `012bc3ec4fb3` | `513fcb16346a` | 2026-11-20T21:26:55-06:00 | 2026-11-20T21:26:55-06:00 | |
| `1ab053cbc763` | `6c65c92556f8` | 2026-11-20T21:35:37-06:00 | 2026-11-20T21:35:37-06:00 | |
| `c7360fe7a49e` | `be16e6147a97` | 2026-11-20T21:43:00-06:00 | 2026-11-20T21:43:00-06:00 | |
| `6cb3eef1c239` | `eb2af4f96212` | 2026-11-20T21:50:32-06:00 | 2026-11-20T21:50:32-06:00 | |
| `2bdeaba0b00e` | `b835724b31aa` | 2026-11-20T22:07:04-06:00 | 2026-11-20T22:07:04-06:00 | |
| `ea84f09957f1` | `32eeb4b150e6` | 2026-11-20T22:36:17-06:00 | 2026-11-20T22:36:17-06:00 | |
| `e9b99c9c5c1a` | `7ffd428b7379` | 2026-11-20T22:36:19-06:00 | 2026-11-20T22:36:19-06:00 | |
| `a0a791620749` | `b9c6ec1dd69a` | 2026-11-20T22:44:47-06:00 | 2026-11-20T22:44:47-06:00 | |
| `131f024ae108` | `630b5890ad08` | 2026-11-20T22:48:48-06:00 | 2026-11-20T22:48:48-06:00 | |
| `be7a91290b83` | `fb8f341178e2` | 2026-11-20T22:54:44-06:00 | 2026-11-20T22:54:44-06:00 | |
| `92d304cf39b8` | `a660e82a8b53` | 2026-11-20T23:01:01-06:00 | 2026-11-20T23:01:01-06:00 | |
| `470244054a5a` | `cefd5e1ceb17` | 2026-11-20T23:05:34-06:00 | 2026-11-20T23:05:34-06:00 | |
| `fb8b3607bd09` | `a45a8f2fbab3` | 2026-11-20T23:07:20-06:00 | 2026-11-20T23:07:20-06:00 | message redacted (second pass) |
| `4c43769e0fe5` | `d2c0eaf679f2` | 2026-11-20T23:09:34-06:00 | 2026-11-20T23:09:34-06:00 | |
| `24bb075f50b0` | `766141660a3e` | 2026-11-20T23:21:47-06:00 | 2026-11-20T23:21:47-06:00 | |
| `637596a69680` | `9bf9d649bab0` | 2026-11-20T23:22:03-06:00 | 2026-11-20T23:22:03-06:00 | |
| `8d8a81626cfd` | `f3edf55e5235` | 2026-11-20T23:59:58-06:00 | 2026-11-20T23:59:58-06:00 | |
| `8bf615204102` | `a044c017ed83` | 2026-11-21T00:01:18-06:00 | 2026-11-21T00:01:18-06:00 | |
| `efcfd1206bb5` | `7b4af38ea266` | 2026-11-21T00:42:41-06:00 | 2026-11-21T00:42:41-06:00 | |
| `bc548e7d8f3a` | `53c3d7203c77` | 2026-11-21T01:01:53-06:00 | 2026-11-21T01:01:53-06:00 | |
| `e95fd8d0e739` | `93c61d5ca78a` | 2026-11-21T01:01:54-06:00 | 2026-11-21T01:01:54-06:00 | |
| `50ac42fb2c19` | `ed052e2b3f3c` | 2026-11-21T01:01:55-06:00 | 2026-11-21T01:01:55-06:00 | |
| `5e44a211f163` | `ef6988d7996b` | 2026-11-21T01:01:55-06:00 | 2026-11-21T01:01:55-06:00 | |
| `69d504942e30` | `07dd42ea458c` | 2026-11-21T01:04:13-06:00 | 2026-11-21T01:04:13-06:00 | |
| `a4187f742002` | `239309a87614` | 2026-11-21T01:20:07-06:00 | 2026-11-21T01:20:07-06:00 | |
| `95163b26f06b` | `790835fc61e2` | 2026-11-21T01:20:43-06:00 | 2026-11-21T01:20:43-06:00 | |
| `eff60f83b7ef` | `34555c487288` | 2026-11-21T01:36:53-06:00 | 2026-11-21T01:36:53-06:00 | |
| `7e1198813ac0` | `1f1007c1cf1d` | 2026-11-21T01:36:53-06:00 | 2026-11-21T01:36:53-06:00 | message withheld |
| `f8d7072d4d12` | `7303ac59a311` | 2026-11-21T01:39:01-06:00 | 2026-11-21T01:39:01-06:00 | message withheld |
| `f77c00cfbf31` | `6b3231274cfa` | 2026-11-21T02:00:19-06:00 | 2026-11-21T02:00:19-06:00 | |
| `91a4d8b59660` | `bbce594882e9` | 2026-11-21T02:28:19-06:00 | 2026-11-21T02:28:19-06:00 | |
| `38f0d6716cc6` | `ed2a499c1a87` | 2026-11-21T02:33:06-06:00 | 2026-11-21T02:33:06-06:00 | |
| `85d909e1ce9a` | `7a21ddfc7265` | 2026-11-21T02:33:17-06:00 | 2026-11-21T02:33:17-06:00 | |
| `bde7d256db36` | `1c07deb90c89` | 2026-11-21T02:45:43-06:00 | 2026-11-21T02:45:43-06:00 | |
| `dc528db4f797` | `25defbc21f23` | 2026-11-21T03:36:17-06:00 | 2026-11-21T03:36:17-06:00 | |
| `a396f40ddb74` | `abbc4d613159` | 2026-11-21T03:36:29-06:00 | 2026-11-21T03:36:29-06:00 | |
| `31b8c5068a54` | `19bb4159cf95` | 2026-11-21T07:02:49-06:00 | 2026-11-21T07:02:49-06:00 | |
| `7980b69d5456` | `46a47496421a` | 2026-11-21T08:10:41-06:00 | 2026-11-21T08:10:41-06:00 | |
| `ccd36495e3b8` | `1ccf6edfbc75` | 2026-11-21T08:23:51-06:00 | 2026-11-21T08:23:51-06:00 | |
| `5d934d45cfc2` | `8c069a3ebfda` | 2026-11-21T08:24:36-06:00 | 2026-11-21T08:24:36-06:00 | message withheld |
| `066f69c31530` | `b867a59d8c4d` | 2026-11-21T08:51:46-06:00 | 2026-11-21T08:51:46-06:00 | |
| `3bd1f3399bf0` | `075675b1873f` | 2026-11-21T08:53:49-06:00 | 2026-11-21T08:53:49-06:00 | message withheld |
| `a2f04b236a75` | `b25aba9502f8` | 2026-11-21T10:36:51-06:00 | 2026-11-21T10:36:51-06:00 | |
| `b3f191f1877a` | `f0e1b45ffd40` | 2026-11-21T10:47:59-06:00 | 2026-11-21T10:47:59-06:00 | |
| `d5191dde7dc2` | `8bbb015be366` | 2026-11-21T11:53:36-06:00 | 2026-11-21T11:53:36-06:00 | |
| `a10efe621d18` | `7c8896d6cbab` | 2026-11-21T11:54:04-06:00 | 2026-11-21T11:54:04-06:00 | |
| `d16fbea0d47f` | `110ae1b28a3c` | 2026-11-21T11:54:54-06:00 | 2026-11-21T11:54:54-06:00 | |
| `3e6021d3418b` | `bcd5b7cd32ec` | 2026-11-21T11:55:53-06:00 | 2026-11-21T11:55:53-06:00 | |
| `878629593386` | `13fb0337e826` | 2026-11-21T11:58:41-06:00 | 2026-11-21T11:58:41-06:00 | message withheld |
| `c6ebc86de751` | `38854a28adf6` | 2026-11-21T11:59:24-06:00 | 2026-11-21T11:59:24-06:00 | message withheld |
| `b9d84bd269bd` | `ff3c72b19652` | 2026-11-21T12:01:13-06:00 | 2026-11-21T12:01:13-06:00 | |
| `1f1d7718f57b` | `23fe84c8529b` | 2026-11-21T12:12:53-06:00 | 2026-11-21T12:12:53-06:00 | message withheld |
| `20ea675ebd95` | `710037b5df02` | 2026-11-21T15:59:16-06:00 | 2026-11-21T15:59:16-06:00 | |
| `58da2ff7d2dd` | `0eb4bbbc34b7` | 2026-11-21T17:00:45-06:00 | 2026-11-21T17:00:45-06:00 | |
| `6d6b6ef1a537` | `adac215481d0` | 2026-11-21T17:51:38-06:00 | 2026-11-21T17:51:38-06:00 | |
| `ea32370f15c6` | `d15f7cbb01ef` | 2026-11-21T19:56:28-06:00 | 2026-11-21T19:56:28-06:00 | |
| `78ba419c427b` | `5632d8256031` | 2026-11-21T23:00:37-06:00 | 2026-11-21T23:00:37-06:00 | |
| `9ffef14ed07c` | `7281af5ee005` | 2026-11-22T07:54:43-06:00 | 2026-11-22T07:54:43-06:00 | message redacted (second pass) |
| `e0116b0cc7fd` | `c5a2ec448713` | 2026-11-22T07:56:28-06:00 | 2026-11-22T07:56:28-06:00 | |
| `0316789c48d1` | `85951da5063e` | 2026-11-22T08:06:06-06:00 | 2026-11-22T08:06:06-06:00 | |
| `d2001a891742` | `fb8f4e6b1b12` | 2026-11-22T08:55:22-06:00 | 2026-11-22T08:55:22-06:00 | |
| `ee24766f8a0f` | `4969d8f285be` | 2026-11-22T09:34:19-06:00 | 2026-11-22T09:34:19-06:00 | |
| `af9c4ea55d27` | `cfedfd25e8a7` | 2026-11-22T10:12:18-06:00 | 2026-11-22T10:12:18-06:00 | |
| `3bf795808638` | `135668a079c0` | 2026-11-22T10:56:09-06:00 | 2026-11-22T10:56:09-06:00 | |
| `fd8b01a19ec1` | `e00bc4ef78fe` | 2026-11-22T15:17:04-06:00 | 2026-11-22T15:17:04-06:00 | message redacted (second pass) |
| `6e0f05ca217a` | `ec07c1b2f6a8` | 2026-11-23T17:40:19-06:00 | 2026-11-23T17:40:19-06:00 | |
| `6613b83ac8a4` | `7fea78e29ecd` | 2026-11-23T17:58:33-06:00 | 2026-11-23T17:58:33-06:00 | |
| `03b23fcf0006` | `68926abd9bcf` | 2026-11-23T17:58:41-06:00 | 2026-11-23T17:58:41-06:00 | |
| `83f2816eca4f` | `9c036f964959` | 2026-11-23T17:59:17-06:00 | 2026-11-23T17:59:17-06:00 | |
| `67e01debaf1f` | `8c8f09b5a6eb` | 2026-11-23T17:59:30-06:00 | 2026-11-23T17:59:30-06:00 | |
| `d6cc440214e9` | `bd30b267ba62` | 2026-11-23T18:00:00-06:00 | 2026-11-23T18:00:00-06:00 | |
| `3edc386fe88e` | `8030df740c93` | 2026-11-23T18:00:24-06:00 | 2026-11-23T18:00:24-06:00 | message withheld |
| `f9660f714119` | `0f7e92c4ae71` | 2026-11-24T20:56:36-06:00 | 2026-11-24T20:56:36-06:00 | |
| `f27fe41d61b8` | `eb074d28840d` | 2026-11-24T20:56:37-06:00 | 2026-11-24T20:56:37-06:00 | |
| `bb3bacfd153d` | `6537a6b84977` | 2026-11-24T20:56:37-06:00 | 2026-11-24T20:56:37-06:00 | |
| `ca63676d4fd1` | `2c985b1b2987` | 2026-11-24T20:56:38-06:00 | 2026-11-24T20:56:38-06:00 | |
| `451dbecfac5c` | `2566a047a523` | 2026-11-24T20:56:38-06:00 | 2026-11-24T20:56:38-06:00 | |
| `561f83be3d59` | `533e1d627980` | 2026-11-24T20:56:39-06:00 | 2026-11-24T20:56:39-06:00 | |
| `87643094ef1d` | `1af53cf2231a` | 2026-11-24T20:56:39-06:00 | 2026-11-24T20:56:39-06:00 | |
| `b6c053e8e80c` | `e5500f9b9e7a` | 2026-11-24T20:56:44-06:00 | 2026-11-24T20:56:44-06:00 | |
| `4985edd8fb6c` | `bc490665e918` | 2026-11-24T20:56:46-06:00 | 2026-11-24T20:56:46-06:00 | |
| `92e3e6885ff2` | `25e4b660f40b` | 2026-11-24T20:56:46-06:00 | 2026-11-24T20:56:46-06:00 | message withheld |
| `bd554d88a293` | `7f551f1a67ef` | 2026-11-25T20:00:51-06:00 | 2026-11-25T20:00:51-06:00 | |
| `be6e35284c4c` | `c63bdacaf794` | 2026-11-25T20:01:10-06:00 | 2026-11-25T20:01:10-06:00 | |
| `dd69b79becf7` | `42b8727fd4c4` | 2026-11-25T20:01:33-06:00 | 2026-11-25T20:01:33-06:00 | |
| `5001bc3b7feb` | `3684604d871d` | 2026-11-25T20:01:59-06:00 | 2026-11-25T20:01:59-06:00 | message withheld |
| `d42d53be8863` | `0aa335ef74ce` | 2026-11-25T20:28:15-06:00 | 2026-11-25T20:28:15-06:00 | |
| `2c1353481b12` | `c87593282c96` | 2026-11-25T21:18:36-06:00 | 2026-11-25T21:18:36-06:00 | |
| `bfe273c49e01` | `3c82c4c03431` | 2026-11-27T19:38:20-06:00 | 2026-11-27T19:38:20-06:00 | |
| `7c522ec15d98` | `7c38c5a2da04` | 2026-11-27T23:49:48-06:00 | 2026-11-27T23:49:48-06:00 | |

## Redacted files (path: number of distinct original versions redacted)
- `apply_phaseD.sh`: 1
- `prism-repro/KNOWN_ISSUES.md`: 15
- `prism-repro/LICENSE_PENDING.md`: 2
- `prism-repro/docs/revision/REVISION_PROGRESS_20261122.md`: 1
- `prism-repro/docs/revision/audit_20261122/AUDIT.md`: 1
- `prism-repro/docs/revision/aws_live_integration/RESULTS.md`: 1
- `prism-repro/docs/revision/billing_r214_20261123/README.md`: 1
- `prism-repro/docs/revision/calibration_20261124/DECISION_RECORD.md`: 1
- `prism-repro/docs/revision/calibration_inputs_20261124/README.md`: 1
- `prism-repro/docs/revision/closed_loop_families_20261124/PLAN.md`: 1
- `prism-repro/docs/revision/closed_loop_kappa_20261124/PLAN.md`: 1
- `prism-repro/docs/revision/closed_loop_kappa_20261124/README.md`: 1
- `prism-repro/docs/revision/confirmatory_20261122/EVIDENCE_MAP.md`: 1
- `prism-repro/docs/revision/confirmatory_20261122/FINAL_AUDIT_20261123.md`: 1
- `prism-repro/docs/revision/event_severity/README.md`: 1
- `prism-repro/docs/revision/graphical_abstract_20261122/caption.md`: 2
- `prism-repro/docs/revision/grid_studies/README.md`: 1
- `prism-repro/docs/revision/hybrid_histogram_r32_20261122/README.md`: 2
- `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/PLAN.md`: 1
- `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/README.md`: 1
- `prism-repro/docs/revision/less_structured_r29_20261122/PLAN.md`: 1
- `prism-repro/docs/revision/local_technical_pass_20261124/SUMMARY.md`: 1
- `prism-repro/docs/revision/matched_compliance_discrepancy/FINDINGS_20261122.md`: 2
- `prism-repro/docs/revision/optscaler_r32_20261124/PLAN.md`: 1
- `prism-repro/docs/revision/r27_r32_review_20261123/NOTE.md`: 1
- `prism-repro/docs/revision/r27_shift_20261124/PLAN.md`: 1
- `prism-repro/docs/revision/r27_within_run_20261123/NOTE.md`: 1
- `prism-repro/docs/revision/r32_blocker_20261124/NOTE.md`: 1
- `prism-repro/docs/revision/r61_live_plan_20261123/PLAN.md`: 1
- `prism-repro/docs/revision/seven_ids_20261124/SUMMARY.md`: 1
- `prism-repro/docs/revision/stage_demand_e2e/README.md`: 1
- `prism-repro/docs/revision/statistical_meaning/README.md`: 1
- `prism-repro/docs/revision/supplement_tables/README.md`: 1
- `prism-repro/docs/revision/table6_versions/linux_20261124/README.md`: 1
- `prism-repro/docs/revision/technical_pass_20261122/FINAL_PASS_CHECKLIST.md`: 1
- `prism-repro/docs/revision/technical_pass_20261122/README.md`: 1
- `prism-repro/docs/revision/technical_pass_20261122/RUN_PLAN.md`: 1
- `prism-repro/scripts/revision/eps_window_mapping.py`: 1
- `prism-repro/scripts/revision/event_severity_factors.py`: 1
- `prism-repro/scripts/revision/grid_edge_audit.py`: 1
- `prism-repro/scripts/revision/integer_search_gap.py`: 2
- `prism-repro/scripts/revision/lag_init_sensitivity.py`: 1
- `prism-repro/scripts/revision/memadapt_compare.py`: 1
- `prism-repro/scripts/revision/stage_demand_e2e.py`: 1
- `prism-repro/scripts/revision/stage_demand_gap.py`: 1
- `prism-repro/scripts/revision/supplement_pertrace_tables.py`: 1
- `prism-repro/scripts/revision/table6_versions.py`: 1
- `prism-repro/tests/test_analytic.py`: 2
- `prism-repro/tests/test_des_online.py`: 3

## Redacted file versions: original SHA-256 -> public SHA-256
Recorded hashes in this repository (checksum lists, `PLAN.sha256` files) were computed on the original files. For a
redacted file they match the original SHA-256 below, not the public copy.

| File | Original SHA-256 | Public SHA-256 |
|---|---|---|
| `apply_phaseD.sh` | `536332274ca88c24b55d46dd1faff2633aa7803fda363dfeb5ac43b297ef2551` | `0a8192555a2e8d49ffc5a8885170184e608ab510832a2914810ce40b988d36fb` |
| `prism-repro/KNOWN_ISSUES.md` | `2a071252184a5c772fa575a14bdcc41880d8c67138dfba5bec31dbaeade8d77a` | `ef6763ff094a757d29cba263ce937066c5533979dc843bb864876d15179836be` |
| `prism-repro/KNOWN_ISSUES.md` | `b487cc2d6face24eb0352d5fca99b5aa7f13f07cf31fa149a56ec0c5290d825c` | `94797e547e6238233ec98efa936e73af3101b2fff2e27d0bd007473cc3b8b08b` |
| `prism-repro/KNOWN_ISSUES.md` | `91586e11e626727b15c136282548c2ab7d195e6ae8b24db161c099b8b5165fe4` | `ac6ffb4bc5e80392ceae3072c35a99be1e6fd7b565d40cd60fee16594e58b5bf` |
| `prism-repro/KNOWN_ISSUES.md` | `9cdbcde10ea73f7c1073a4637cb5f2226e2d6299124093e1a7c1937e00f189b2` | `6447f80865b4a13d824e2f53df72bca48865c2af7aad1417e2930c9f7348dd33` |
| `prism-repro/KNOWN_ISSUES.md` | `c828884cd3d336ad81c8e1af1abc357661923a99aa0918eedd8bb248e624ac1f` | `4b9842de9d07e655a30e6980db5a3d6ac23818a8cdefe01f8623d8cbbfaedc49` |
| `prism-repro/KNOWN_ISSUES.md` | `cb869187e893ed6c340b2e40d77460c1214820318ab226a8aa1b8bba985b1df1` | `3ab4d149c6e655092942ded1b0fc591fa683a844d294dee643f2cd796aa0bc8a` |
| `prism-repro/KNOWN_ISSUES.md` | `da0fb6a9c941b0a152a4632668fac1486a2e785aaec9b6020c70cf7717bd77a1` | `4adbce1bca3228529f2544286b572d1f4120ab78b9abf2cd7c8d48129c3ad151` |
| `prism-repro/KNOWN_ISSUES.md` | `00cce9ea76b197c3525f3e9f78f4ea404e42aae108a994d2e0a7d3a437a1a6b2` | `f4fe6727f03bf96ecb9a241d6ec32ddf521b80331603312a94180d204024b086` |
| `prism-repro/KNOWN_ISSUES.md` | `fa01a499d5214dab7c53d177a5d52fbf709e083dd205b180e25e76b1daf027d8` | `5c73ddc459773d1a5f374f1246f2a9941302453721e4d07c0b2c0015296ce273` |
| `prism-repro/KNOWN_ISSUES.md` | `db747848b34c315f4d90a647140c3c060e75f0a4406e049a6bc2af1afd5073de` | `30b0379df13aa7423a9fa274fac6ff45d7ad4d35a1c2a9103070d062a0094c3e` |
| `prism-repro/KNOWN_ISSUES.md` | `46c75b5b2efea07d5625a924e7c07af334462aaa0f505d66a9f3acba6abddec7` | `48070904d9c60fa5c78b33302b988d8bd666e71dc91d9df5433f400c5eddd17d` |
| `prism-repro/KNOWN_ISSUES.md` | `1a10302e72b213bdbe1a378b85943aeecb5771d8a1856d1abcff22f57a5432ba` | `b546bbbcb88a48b9d664b1598075c3fdbc9b7cd697c15b8487e233632cc1f6e8` |
| `prism-repro/KNOWN_ISSUES.md` | `557d4b8193c565bf867d4286fb6250c33dad76888aa46ae6729c508cfb2ed65b` | `f1f6066b56d253e325bb11e728e9bdda207363a740d8290e972c0bd363fe12aa` |
| `prism-repro/KNOWN_ISSUES.md` | `a10a6c4f0c1eb899117892e4e67863aabf85243eb7b43a4f63fc75ed8cc27b22` | `ee3f35b77d2950a49c64c036f1eb183759cb4ac89cf760c48525db200c15befe` |
| `prism-repro/KNOWN_ISSUES.md` | `92c017df6c5ecf11c7e531f3258d2f3d3d557f33743c6e6c6138f0b9f78ccbbf` | `c2f35a235dd28077fab12abd3eec1c1bd5d4652d17e7cb727785bc25e9dffdc6` |
| `prism-repro/LICENSE_PENDING.md` | `3e9d98d5f42a8a685f1b702235577ec3df0fe49d56e7ebf7f0a9a740c8d402e1` | `02caa260afb3216bcb71121ca65c1df81a4b9643f215aa63581c237ea2c6389c` |
| `prism-repro/LICENSE_PENDING.md` | `b71e32029ffa139983b4acb6d1fdb62626e723aad7e63fc7cb15a53aaa92b853` | `949b543cc127b6854f9830b0e8478e59dba9183ea2d39b3d3d42e7d7d6e93744` |
| `prism-repro/docs/revision/REVISION_PROGRESS_20261122.md` | `183925c0bd9dcdc3f050931306a8806569c7ee2b66661b004a8c0312e0ed7271` | `fd317d236efe6e7aa8309579402c81aeee25da8abb55bc716b8fa37991fef1dc` |
| `prism-repro/docs/revision/audit_20261122/AUDIT.md` | `4c3a930a93bb6f92a067e5179aef2471cc957a6791bc11dbe146dd266587910c` | `fe4cc092d90f6e8de67a81be5652268846fc000ec7c6cf13a47559a8087c152e` |
| `prism-repro/docs/revision/aws_live_integration/RESULTS.md` | `3da5e77cb1e311fec81b3a4b7fa605b217111266cfdcaac5be4c26ce9eedfd53` | `5314c03ee298ecdf4287b52e89487bd38b701d53ebf8cf17f32a67b35d897238` |
| `prism-repro/docs/revision/billing_r214_20261123/README.md` | `7e43c0b4a3149afeecfdbfe4cef6dab770d4b235b71b9bc4dcbace84047072cf` | `b7864f6748a3c107a649ca7e100ccafc49e3102b1c1611f7819264bf1ec52d9a` |
| `prism-repro/docs/revision/calibration_20261124/DECISION_RECORD.md` | `adffaf29c671e16904ffdd5ac72216ae6e6e17f84b23570f2324426f58097220` | `d5122b6001cf2243d4a407d6ae76484603dc88ac90d443fed292876866017cfa` |
| `prism-repro/docs/revision/calibration_inputs_20261124/README.md` | `06ce747b55570c177167d244559e2f1e274f312cc357f7141021a76a8e0ff568` | `f6b629dd2d26622138f68867f8f26c4036df192b95c0f8ef0363a6a553316346` |
| `prism-repro/docs/revision/closed_loop_families_20261124/PLAN.md` | `b01ccc398ae81b9a69cc25bc1aef71ac7e431b468b0350cfcdb2a092788dafdc` | `5dae160acb9bee5b9d2d36fd72ca2586234747df41514e6111a875a17d84fad8` |
| `prism-repro/docs/revision/closed_loop_kappa_20261124/PLAN.md` | `3b44c31ffcc437a00f8960fcb249a6fc5684e8059bad808aade44175a8d22633` | `03ec551201564f3f5b7ad71330356cf11d4a92a5fd50455a226700be4dd015ce` |
| `prism-repro/docs/revision/closed_loop_kappa_20261124/README.md` | `32fe227602660f2919187fa38e81785b22c4065500b9f4e76472b7a9cfdd5c9e` | `ff90d1f9deac030f11451bcb430cba3400262737e89e35d669d58d00023fe105` |
| `prism-repro/docs/revision/confirmatory_20261122/EVIDENCE_MAP.md` | `6129b4368b794b3aba0188195ba86be3444c2b1870598ab47a0e576a331eff5e` | `64bf75377696b0d6bd9ea8e4ed15295b75a1dd6c2057af449ee8ad7176b03f02` |
| `prism-repro/docs/revision/confirmatory_20261122/FINAL_AUDIT_20261123.md` | `0174a198db1d3e09a696edc53dc0fe93604b8e6d7f8412961e68659c5ff6350a` | `ac55f3cf2549cc9d834c14abdc06e9155ee9a4cd9f6c279a40d65235fa1316ef` |
| `prism-repro/docs/revision/event_severity/README.md` | `5e3eecb09bfdd9a8d5da1c07812ee67a1dcf22696c0734c3b04e13c8fd53d994` | `a9ed4ab0f6d3558710606a35a8c7945f323dc43bb2691f25d983fad675ecda95` |
| `prism-repro/docs/revision/graphical_abstract_20261122/caption.md` | `3daaa817c54d16e12af9a95115d3c1b170c5cd1a42b5b339ebb6ab8428756a63` | `2da6e3c1b5d63f474ed043d54952316dc7d88d99ec2cc2ebe6368c0ad10e0376` |
| `prism-repro/docs/revision/graphical_abstract_20261122/caption.md` | `729d721eeb9f3afbb916b453e9dcff1b00750c922f4794e189fbdd2af61481fd` | `e91da20e5d8364f14ff08b3b1b71e87b6f134df45f534df2d491e1c2f0978990` |
| `prism-repro/docs/revision/grid_studies/README.md` | `b63a53a43dd8081dad33a0c8d31cd893f16e806b4509c89fb6457d813205c045` | `d872a2928861ca58c52701c6a7552e97cd95f6ec988f823bee3388b61afb4554` |
| `prism-repro/docs/revision/hybrid_histogram_r32_20261122/README.md` | `5ef6f34a1e2c7c6267a7e567ab1325e2b775dcf3826063966dbe54ec55e248be` | `a73fefe2cc7eb59e1a10ebd89efb4bfe82aad74d6c378887fe690245990435ab` |
| `prism-repro/docs/revision/hybrid_histogram_r32_20261122/README.md` | `46ce11e575aa2f16b1efdbb05a137252b8e46f67984aa5b2db0d2c952919bdc7` | `5c68a4d2d207c4c31722a78b4e9a8a0127f9ddef4345cad23bc3dc18df865a88` |
| `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/PLAN.md` | `26d3f5e50a89d3c5515b257811886a677ffe16fd905e49f8a84945a7ced698b8` | `a98ab8bc45bd7e71de2b9960673e4baa9899cd2f4f5c5e075263c42a623d117f` |
| `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/README.md` | `74752e7f290509626f2ee3b311eee31eb21ba81468b0e05a57865db71fd5ebcc` | `a644e08c9f5aaf9c5abb4e6995af8d4a5986c7e6b862ee2881e9e53ae67d6889` |
| `prism-repro/docs/revision/less_structured_r29_20261122/PLAN.md` | `977e806ac996b4e4cec197c036e8d8d6a8cf0e5cc0f1270e6277c975a47e78a2` | `8d76514891c826f08d4016dee6a879f1ae704b2b21d4453f57a3ef946170163c` |
| `prism-repro/docs/revision/local_technical_pass_20261124/SUMMARY.md` | `421d05e13f1b66e8059be0bada11ad2a488f4af72bb5d8e37dbb7030f65af484` | `292a6b3e3a9c4549c06fc580268729f6ebdf92723432735b7dc528b10b1f8cb1` |
| `prism-repro/docs/revision/matched_compliance_discrepancy/FINDINGS_20261122.md` | `79a8a57844d1772f34a82b2ca5c3c97a351e2d814e2377ab667de482ce5a2627` | `132c486cbc7d0a977c44761c7c09d3991b0bbd7a89ed31a3c7f67ddfe783889a` |
| `prism-repro/docs/revision/matched_compliance_discrepancy/FINDINGS_20261122.md` | `53393164be59f3c6e9191442fd6818cad58a1f575ab5b98fcfdaaa5f5d00e6d9` | `907472bbedc797904f73c86fcb41200ed5ac8321ffd9e86174bd907dd64ad183` |
| `prism-repro/docs/revision/optscaler_r32_20261124/PLAN.md` | `df7bded6b174758d0a61789138190442a5339d5e6dc10536608c2440bcc6c56e` | `fd32b89d0ce22176b0a013b3b6b890e2af623a5673063f46aa981928152b65c3` |
| `prism-repro/docs/revision/r27_r32_review_20261123/NOTE.md` | `24bee73ca1f9b02e48ac487524468679fbb5bce90217648ff821a7c6636c50cf` | `cd820ac98c0eb77dbdc69402150a1702a10971dfe95d1d04a2a8b34b6a6fd6e6` |
| `prism-repro/docs/revision/r27_shift_20261124/PLAN.md` | `12e161fb3c68a912e0a8afa6d97fb2475dcce1f4c1370af1be804caa22715e3e` | `2f320da94b86c3d547b28c9e991fcd83168edab9b5f4c2271a16628a1949e886` |
| `prism-repro/docs/revision/r27_within_run_20261123/NOTE.md` | `de8b9292ab83310b497416d277201507baa32379be911d8c0fb4e919733e8b39` | `32d80fb40f1a3cad02bccbcea0732e150cbc63b53e354127a818dd1e60cb6993` |
| `prism-repro/docs/revision/r32_blocker_20261124/NOTE.md` | `7b03c23845e0d3002e17f43f77705ea0fc8ab868a2be647082d24c7f76b881a8` | `6007389c4bd58ab6c97217294dce0fba89cbab8f74365f7319e9085b6af59e5c` |
| `prism-repro/docs/revision/r61_live_plan_20261123/PLAN.md` | `1f78e9744165defde88447fddf72fd47a3d85bbfca251508b836e4c4cf588787` | `560ca7204a212daf521d1117fc05c60b3794238f54c9a12a9197af8a7526555d` |
| `prism-repro/docs/revision/seven_ids_20261124/SUMMARY.md` | `b5d4eaae07726e250122a410e6303f0f3ac8cd6c07b3b39854b28ce4f3ae7bc7` | `a1db2625a1579bc602f538aaf69d3b808aebcc033dccc7bcddca157645ca4ab4` |
| `prism-repro/docs/revision/stage_demand_e2e/README.md` | `8b426f2fb824661074709d0dde6d8863608223d9b1f38202e9d8a904949ef5a3` | `609d4d313cfb57e0d020a5d1d9523fbf4212b229cd9d75791708bf5916bede53` |
| `prism-repro/docs/revision/statistical_meaning/README.md` | `7ef15915b35bb0b94a179139b3ebe9b45fc9c035477c8770f066381ba949341c` | `d7403cb2d7dd93575d9730c18d876deefadd2e991657fc62c5b882da93cd7a3e` |
| `prism-repro/docs/revision/supplement_tables/README.md` | `6f97101f4a8cb58262b958c992211f510e5020b2956a13ede194a8a3976e4356` | `0bd27a5d1ec7e80ed5a80fa452f524996cdd58069772d8ff8cf1a5cf32a90fbc` |
| `prism-repro/docs/revision/table6_versions/linux_20261124/README.md` | `4c95b0e9f648f49a69bdba19259ee5857a1b8f860523b944b8b7c907bf634191` | `299917da98cc5198ebbc97ddd30a7d3db3c5c3169ed745776ad3b585958f915c` |
| `prism-repro/docs/revision/technical_pass_20261122/FINAL_PASS_CHECKLIST.md` | `fc2d9d71998faf6b14117871c930963b8e6e6104925907933974b019bb307573` | `7abdf6a2736df95aa8289210c2f820e885b9fd88225558e6ac2ab3b9c97f1ee4` |
| `prism-repro/docs/revision/technical_pass_20261122/README.md` | `5b1cb26118f78024b589d3a5f6fac642cb32ee345852a1bd720ee09d1d8e034d` | `8924c571502f637794db847fb777bbdb58e4a04ce3cba839fe9cd37b273de6e0` |
| `prism-repro/docs/revision/technical_pass_20261122/RUN_PLAN.md` | `1e81e766259db9fb7fbebf37a4e140eed8501cfa79658733e4d44dcac6f8ea08` | `9762c0efcf0b9d76e7b889c4b0a85d51d36cf0e4abf769850e655b5ca5c34391` |
| `prism-repro/scripts/revision/eps_window_mapping.py` | `a85ae1b180ba2cf1f7afa37008433ab5a7647642ad739ea3b71b7bc433199614` | `f6bd8522aed22c1d35643dff436a1d8cebd3047b8162d6c6289ea976d58d2193` |
| `prism-repro/scripts/revision/event_severity_factors.py` | `220858c4a578c31c5cc82913d9cd53a54b2d114a7369f54c58a2b1da19e0fe47` | `159a7fcf1cddf03846e4a9933c7db548a6d7288c54b8e4a6efb459bf4b74ae20` |
| `prism-repro/scripts/revision/grid_edge_audit.py` | `a1ca4741316246b116bb6f310aadfd3ce7b2aa9f21363c8bf945a6b3c2427d99` | `d8c414a11bc45f08a598b7f7e0c570099765346295ccf6d1bad5e4ab5bbcc9e0` |
| `prism-repro/scripts/revision/integer_search_gap.py` | `f12cd85467bac16ac374735e4d450187c20deb468580aa1106604b03da21ff9d` | `96de69ac40e192af8c892866809b01647cb405b277cdd9d8d6a7b09ee2b0dba2` |
| `prism-repro/scripts/revision/integer_search_gap.py` | `3c78d5f329283374b07304d118ed8e87afd24444f905d9717d9a230c5a2a3689` | `fb118eaca3d39235421ce2176aca652a67e2dcdb6336a512c094327b37fee932` |
| `prism-repro/scripts/revision/lag_init_sensitivity.py` | `163aafc797744df8da694592464748c5a8f423c0bda3ec7189bae90994e8a599` | `a39591daf9443406689df9de14ef065541bd5940a712888f6bb01fcb580a35bd` |
| `prism-repro/scripts/revision/memadapt_compare.py` | `98e1c677f557a04664a5c5c96ab354d671526043db7fa858ca727d5f978820a5` | `f609b5543a994d02e3e470d0310f74e9899bc6fc74afc07fbbf9eff594584aa8` |
| `prism-repro/scripts/revision/stage_demand_e2e.py` | `287519f4921f5d1d9365968a8fc05e4f8eda1dedf37d0f3186adeab21cb146b1` | `5383e3ad3e11d5be15a736ddbdb50941a1df03d6be9fd0a2101be0710e87260c` |
| `prism-repro/scripts/revision/stage_demand_gap.py` | `1eb4babfc2cb712799068d13991e06725faffccce80473bf8214b7e278abf95a` | `446e31f9adf0be55528cf2a6c23cb64116da5a7757715085b3825d3bb0e8754a` |
| `prism-repro/scripts/revision/supplement_pertrace_tables.py` | `9bda48bf72478a4c8af143e32a923021bf0ba59728742f754a0be3a2e1bdacce` | `b10620ceb635ddd3e87dae2291701eb42d41b2c94d9df6048424944f537d1d51` |
| `prism-repro/scripts/revision/table6_versions.py` | `5ad048b4399c3931529658dd33e546bf4d3df4e9a8a38b754ef1725e84f23dc7` | `58037ec63a0b3bb48a695c35cdb89c61c92609d26e001f42e8447657adfbca21` |
| `prism-repro/tests/test_analytic.py` | `22de38e66767bb17952d04ee2d890c754ab27abfb553e2305d1efbe37fa97654` | `e45b415729ba0902a1d10561c43ef233e1229cbb412cba834b92b999487cbcf1` |
| `prism-repro/tests/test_analytic.py` | `ee6f797073c995f65ef46c1ae989801210c8be5a898e6e376e6c79f377404edb` | `60cca394dbb5e8808b426a67add4cde32b688cc08530bf7b3a547936adf2b25f` |
| `prism-repro/tests/test_des_online.py` | `02b13186aff3ea6560b366058dd939ab2d840aa599b87b1b1ba404920bb3aba4` | `24f8b8ff64884de904ca5e7fdbd91dc18981febc7d284df11537524bae58faa6` |
| `prism-repro/tests/test_des_online.py` | `86b1f05b4fae926b0551650c0115d215def5078a1e551fa218e09d19c1b2c712` | `796b2a86458c8b48bdc92900d63d20bcadf31c2ccbdff35d521ee24d1ebc33a9` |
| `prism-repro/tests/test_des_online.py` | `4621cb48a65424e9ccb2d271a9812155341d4809f7acb18aa9474fdce7349e29` | `09587345249ff3ec110f2399f0e4d17bee4b2b0a011ad17d5e509cdeb763a7c8` |

## Checksum and plan-hash files that name a redacted file (mismatch with the public copy expected)
- `prism-repro/CHECKSUMS.sha256`
- `prism-repro/docs/revision/billing_r214_20261123/SHA256SUMS`
- `prism-repro/docs/revision/calibration_20261124/SHA256SUMS`
- `prism-repro/docs/revision/calibration_20261124/SHA256SUMS.lf`
- `prism-repro/docs/revision/closed_loop_families_20261124/PLAN.sha256`
- `prism-repro/docs/revision/closed_loop_families_20261124/SHA256SUMS`
- `prism-repro/docs/revision/closed_loop_kappa_20261124/PLAN.sha256`
- `prism-repro/docs/revision/closed_loop_kappa_20261124/SHA256SUMS`
- `prism-repro/docs/revision/confirmatory_20261122/SHA256SUMS`
- `prism-repro/docs/revision/confirmatory_20261122/SHA256SUMS.lf`
- `prism-repro/docs/revision/graphical_abstract_20261122/SHA256SUMS`
- `prism-repro/docs/revision/hybrid_histogram_r32_20261122/SHA256SUMS`
- `prism-repro/docs/revision/hybrid_histogram_r32_20261122/SHA256SUMS.lf`
- `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/PLAN.sha256`
- `prism-repro/docs/revision/hybrid_reproduction_r32_20261124/SHA256SUMS`
- `prism-repro/docs/revision/less_structured_r29_20261122/PLAN.sha256`
- `prism-repro/docs/revision/less_structured_r29_20261122/SHA256SUMS`
- `prism-repro/docs/revision/less_structured_r29_20261122/SHA256SUMS.lf`
- `prism-repro/docs/revision/local_technical_pass_20261124/SHA256SUMS`
- `prism-repro/docs/revision/optscaler_r32_20261124/PLAN.sha256`
- `prism-repro/docs/revision/optscaler_r32_20261124/SHA256SUMS`
- `prism-repro/docs/revision/optscaler_r32_20261124/SHA256SUMS.lf`
- `prism-repro/docs/revision/r27_r32_review_20261123/SHA256SUMS`
- `prism-repro/docs/revision/r27_shift_20261124/PLAN.sha256`
- `prism-repro/docs/revision/r27_shift_20261124/SHA256SUMS`
- `prism-repro/docs/revision/r27_shift_20261124/SHA256SUMS.lf`
- `prism-repro/docs/revision/r27_within_run_20261123/SHA256SUMS`
- `prism-repro/docs/revision/r32_blocker_20261124/SHA256SUMS`
- `prism-repro/docs/revision/r61_live_plan_20261123/SHA256SUMS`
- `prism-repro/docs/revision/r61_live_plan_20261123/SHA256SUMS.lf`
- `prism-repro/docs/revision/seven_ids_20261124/SHA256SUMS`
- `prism-repro/docs/revision/table6_versions/linux_20261124/SHA256SUMS`
- `prism-repro/docs/revision/technical_pass_20261122/SHA256SUMS`
- `prism-repro/docs/revision/technical_pass_20261122/SHA256SUMS.lf`
- `prism-repro/docs/revision/verification_20261122/SHA256SUMS`
- `prism-repro/docs/revision/verification_20261122/SHA256SUMS.lf`

## Checksum files that list a removed file (the file is absent from the public history)
- `prism-repro/docs/revision/confirmatory_20261122/SHA256SUMS`
- `prism-repro/docs/revision/confirmatory_20261122/SHA256SUMS.lf`

## Round 3: original -> public commits (publication of the Round-3 history)

Method as above (`git fast-export` / `git fast-import`), applied only to the commits after the frozen protocol commit 460e662 (tag
`protocol-v3-frozen`), which is unchanged with every commit before it. Passages of review text were replaced by the markers above in the
8 files listed below and in one commit message; `round3/results/SHA256SUMS` was updated in the same commits so that it matches the
published files. Identities, dates, order and all other content are preserved. Records written during the revision (logs, provenance
manifests, notes, commit messages) cite the original identifiers; this table translates them.

| Original | Public | Date (author) | Subject |
|---|---|---|---|
| 93a1b52 | de1807c | 2026-12-09 | Round 3: regime table built from the verified tables [R2-Maj-25] |
| 9cae005 | 923d207 | 2026-12-09 | Round 3: stage-memory verifier compares violating windows at the table's precision [R2-Maj-11] |
| c80fcd9 | 0e85b2d | 2026-12-09 | Round 3: regime table states the stage-memory reading [R2-Maj-11, R2-Maj-25] |
| 3a82864 | 985ce9a | 2026-12-09 | Round 3: evidence map rows for the stage-memory and switching studies as run [R2-Min-21, R2-Maj-11, R2-Maj-13] |
| 0d77390 | 06cf76a | 2026-12-09 | Round 3: independent check of the figure data against the verified tables [R2-Maj-16, R2-Min-20] |
| 86ea83e | e156a36 | 2026-12-09 | Round 3: test of the tail variants used by the forecast-tail study [R2-Min-07] |
| 6bb4e05 | 1b3f753 | 2026-12-09 | Round 3: regime table adds the restricted-search row and the tail reading [R2-Maj-25, R2-Min-07] |
| 127bff9 | eddd6aa | 2026-12-09 | Round 3: check of the regime table against the tables its rows cite [R2-Maj-25] |
| b04342d | f1321ac | 2026-12-09 | Round 3: regime table computes the on-demand start-up limits and cost range from R3-T16q [R2-Maj-25] |
| 3cc8d85 | aba486e | 2026-12-09 | Round 3: regime-table check derives every result number again, in order [R2-Maj-25] |
| acf259f | 2c05560 | 2026-12-09 | Round 3: regime-table check reads the tail column by name [R2-Maj-25] |
| d648861 | 5c1b6e8 | 2026-12-09 | Round 3: evidence map cites every Round-3 table on the row of the experiment it re-examines [R2-Min-21, R4-Q3] |
| a145a91 | 9049dee | 2026-12-10 | Round 3: diagnostics and figure checks compare relative to the value itself [F-03, R2-Maj-06, R2-Maj-16] |
| eff244a | 02b031c | 2026-12-10 | Round 3: crossing recount also recomputes the two sorting columns of R3-T11 [R2-Min-08; audit C2-04] |
| 1ee96ed | fa1076f | 2026-12-10 | Round 3: crossing recount accepts a single stored offset as well [R2-Min-08] |
| 900a497 | cb4c51f | 2026-12-10 | Round 3: means of the forecast-tail study as a table, with an independent check [R2-Min-07; audit C2-04] |
| 68e385b | 45e2f7e | 2026-12-10 | Round 3: crossing recount no longer reuses the bundle's name for a level [R2-Min-08] |
| 790c7bd | 5dfd757 | 2026-12-10 | Round 3: stage-memory and switching checks report every column's difference, relative to the value [R2-Maj-11, R2-Maj-13; audit C2-11] |
| dd8ec18 | fbab7e1 | 2026-12-10 | Round 3: stage-memory and switching checks keep max(1, /value/) for their units [R2-Maj-11, R2-Maj-13; audit C2-11] |
| 2e0f2b0 | f173afb | 2026-12-10 | Round 3: regime table names the two conditions where PRISM was costlier and less compliant; billing scope [R2-Maj-25; audit C2-02, C2-13, C2-11] |
| a2f1816 | f331510 | 2026-12-10 | Round 3, cycle 3: reading rules of the Configuration A sweeps, fixed before any of their runs [D-029; R2-Maj-05, R2-Maj-09, R2-Maj-18, R2-Maj-19, R2-Maj-25] |
| 27a7a20 | 67cec06 | 2026-12-10 | Round 3, cycle 3: start-up reading rules (1)-(4) applied mechanically, written before the Configuration A tables exist [R2-Maj-05, R2-Maj-25] |
| f8bcc96 | c5d3f52 | 2026-12-10 | Round 3, cycle 3: rule (5a) of the recalibration reading as code, and its independent check, before the Configuration A run exists [R2-Maj-09] |
| f273add | 7968622 | 2026-12-10 | Round 3, cycle 3: configuration dependence read by code, before the Configuration A tables exist [R2-Maj-18, R2-Maj-19] |
| 3db1e16 | d107147 | 2026-12-10 | Round 3, cycle 3: check of tuned selections that end at the hard limit of their expansion [R2-Maj-05] |
| 1e4e2f2 | ddfee4d | 2026-12-10 | Round 3, cycle 3: the edge check also gives the cheapest compliant setting at a smaller size [R2-Maj-05] |
| 12ca2c6 | 58497ba | 2026-12-10 | Round 3, cycle 3: rule (1) of the start-up reading for tables with a named factor, before the Huawei Configuration A tables exist [R2-Maj-19] |
| 92ee11d | 8794c0a | 2026-12-10 | Round 3, cycle 3: the recalibration readings as code, before the Configuration A tables exist [R2-Maj-09] |
| cf02819 | eb674a8 | 2026-12-10 | Round 3, cycle 3: the unseen-burst readings as code, before the Configuration A burst runs exist [R2-Maj-18] |
| 9424dd9 | d0365d2 | 2026-12-10 | Round 3, cycle 3: Configuration A rows of the regime table, before the Configuration A burst tables exist [R2-Maj-25] |
| 2f9f912 | bfedb4e | 2026-12-10 | Round 3, cycle 3: the Configuration A burst row of the regime table, after the R3-T19A reading [R2-Maj-25 R2-Maj-18] |
| 4dc9e97 | b06dc07 | 2026-12-10 | Round 3, cycle 3: regime table shows one number where a range's ends agree to the decimal shown [R2-Maj-25] |
| b1fbcf8 | 058370b | 2026-12-10 | Round 3, cycle 3: evidence map cites the Configuration A versions of four development studies [R2-Min-21, R4-Q3, R2-Maj-20] |
| e3aa03f | 09de801 | 2026-12-10 | Round 3, cycle 3: smoothed against unsmoothed headroom in the closed-loop retuning study, and its independent check [R2-Maj-18, R4-Maj-03] |
| 0a7ef68 | 292d1cd | 2026-12-10 | Round 3, cycle 3: regime table states each configuration's burst result and names the stage correlation without a symbol [R2-Maj-25, R2-Min-24] |
| f69d808 | c3efb72 | 2026-12-10 | Round 3, cycle 3: evidence map names the smoothing pairs of the closed-loop retuning study [R2-Min-21, R4-Q3] |
| a64e008 | 79036f2 | 2026-12-10 | Round 3, cycle 4: proposed graphical abstract drawn from the verified held-out tables, and its independent check [R2-Maj-20, R2-Min-20, R3-Min-06, R2-Q3] |
| d2cc8df | 9121549 | 2026-12-10 | Round 3, cycle 4: graphical-abstract check uses the six-digit tolerance of the other verifiers [R2-Maj-20, R2-Min-20, R3-Min-06] |
| eb672f4 | 88d84a1 | 2026-12-10 | Round 3, cycle 4: freeze manifest and its RFC 3161 time stamp added to the repository beside the protocol [R2-Maj-23, R2-Q2, R2-Maj-26] |
| 8173f0e | 3ea54ee | 2026-12-10 | Round 3, cycle 4: graphical abstract and its check after the audit of cycle 4 [R2-Maj-20, R2-Min-20, R3-Min-06, R2-Q3] |
| 24a9e69 | 8dc5a5e | 2026-12-10 | Round 3, cycle 4: the Round-3 results in the repository; README, provenance map and freeze folder prepared for publication [R2-Maj-26, R4-Min-02, R2-Maj-23, R2-Q2] |
| f52253f | 3f45932 | 2026-12-10 | Round 3, cycle 4: published logs without the session's scratch paths; the self-tests' planting scripts beside the results [R2-Maj-26] |
| d907af0 | 3552921 | 2026-12-10 | Cross-round regression phase: plans of the lag and start-up truncation sweeps and the reading rules of all its studies, before any run [R1.3 R4.3 R4.8 R5.M2 R2.3 R2.4 R7.3 R3-Min-02 R2-Maj-07] |
| c57caf5 | b60a4a6 | 2026-12-11 | Cross-round regression phase: reanalysis RA-1/2/3/5 of the stored held-out outputs, its independent verifier, and the engine check at the sweeps' code paths [R2.3 R2.4 R2.12 R5.M5 R4.1 R1.1 R2-Maj-07] |
| ad88f00 | b7287fc | 2026-12-11 | Cross-round reanalysis RA-1: compare the float32-stored cold-hit estimate with float32(0.1), not 0.1 [R2.12 R5.M5] |
| 0736ea7 | 24e7ec5 | 2026-12-11 | Cross-round reanalysis RA-3: count test weeks below and above the prediction interval (post hoc split of the prespecified coverage) [R2.3 R7.3 R2-Maj-07] |
| bcec158 | 93bf13d | 2026-12-11 | Cross-round sweeps: each family against itself across the levels (reading rules L5, T1), with an independent verifier from the raw files [R1.3 R4.3 R4.8 R5.M2] |
| 0abdf20 | 5fee8ff | 2026-12-11 | Cross-round sweeps: the prespecified reading rules L2-L6, L8 and T0-T3 applied mechanically to the verified tables [R1.3 R4.3 R4.8 R5.M2 R7.5 R3-Min-02] |
| 33d6638 | 3c229bc | 2026-12-11 | Cross-round phase: the three sweep plans moved out of the frozen make_plans.py into make_plans_cross_round.py (deviation X-1) |
| 3bd2d0c | b3280c7 | 2026-12-11 | Cross-round phase: reading-rule addendum 1 (L6 per deadline; L9 offset by lag; L10 memory by lag; L11) and its code, before any sweep table [R1.3 R5.M2 R4.3] |
| 50452c4 | 4d39b39 | 2026-12-11 | RA-3: transfer at the selected budget from every trace's validation-selected run; prediction bound capped at 100% [R2.3 R7.3 R2-Maj-07] |
| 32b51af | 6c829a2 | 2026-12-11 | Cross-round phase: deviation X-4 recorded before the interrupted untruncated sweep is resumed |
| 73893e2 | 5125d17 | 2026-12-11 | Deviation X-4 corrected: the interrupted weeks' checkpoint folders were empty, so both weeks were computed in full (audit pass 2, XA-19) |
| f47ee17 | 9a1a413 | 2026-12-11 | Deviation X-4: second correction of the wording on what the resumed driver reused (audit pass 3, XA-30) |
| 5ca62e2 | 86c7fcd | 2026-12-13 | Licences: Apache-2.0 for the software, CC BY 4.0 for the authors' data and results [R2-Maj-26, R4-Min-02, R4-Min-03] |
| b338f26 | b1f8e0f | 2026-12-13 | Citation metadata: root CITATION.cff and the repository address of this repository [R2-Maj-26] |
| ad9bde3 | 965072f | 2026-12-13 | Licence notices: corrections after the re-verification of the licensing change [R2-Maj-26, R4-Min-02] |
| baf3671 | 1cbaf0b | 2026-12-13 | Regime table: the unseen-burst reading as verified in V42 (V40-S38) [R2-Maj-25] |
| c1b69b5 | b396bb5 | 2026-12-13 | R3-T27b regenerated at baf3671: the unseen-burst reading (V40-S38); numbers unchanged [R2-Maj-25] |
| cf5fb5b | 9fb055a | 2026-12-13 | Cross-round regression results in round3/results/cross_round (development and post hoc) [R2-Maj-01, R2-Maj-23, R2-Maj-26] |
| afc9e42 | a42e193 | 2026-12-13 | Graphical-abstract check adapted to author decision AD-3 [R2-Maj-20, R2-Min-20, R3-Min-06] |
| 00da77a | 2efde3d | 2026-12-13 | Article generators and the crosswalk to the final V42 numbering [R2-Maj-26, R4-Min-02, PUB-04] |
| 239dd5a | ee7d8c4 | 2026-12-13 | Data availability statement and byte-for-byte checkout of every file [R2-Maj-26, R4-Min-02, R4-Min-03] |
| 183bf1b | 389b931 | 2026-12-13 | Freeze-gate output of the protocol freeze, as recorded at the freeze [R2-Maj-23] |
| 03cc738 | 24e5118 | 2026-12-13 | Corrections after the independent verification of the release candidate [PUB-04, R2-Maj-26] |
| 0e5ff2c | bf7c2f0 | 2026-12-13 | Data availability: the run folders without a public SHA-256 list, and the confidential material, stated exactly [R2-Maj-26] |

The other 29 Round-3 commits, from the first after 460e662 up to the one before the first change, keep their identifiers.

### Round 3: changed files (versions: original SHA-256 -> public SHA-256)

- `round3/analysis/regime_table.py` (93a1b52 -> de1807c): c0c5c3cf7bffd762039ac60cf63a384095feaf9598bb5255b4b378be91c1d3a6 -> 08c77de16e0d3445f065622a8d39cca515f88917f4f65df0fef768a4797a05cd
- `round3/analysis/regime_table.py` (c80fcd9 -> 0e85b2d): 5b6029590bc780d424dae8f76dca79502aab6cfea0770d642827af3fd83a93bd -> 15307b5b41f8b83671124149dae4a6a8dbc85a1744803491eaee404639e85aa5
- `round3/analysis/regime_table.py` (6bb4e05 -> 1b3f753): e2abd257d8a7b111c83c895f6cd33b4f95939d9bb7160750cd255cc8049f294c -> 4bc6695e7c04d3a6c3e767872466414ff54070e1fcd324d19d5db93660e8c69b
- `round3/analysis/verify_regime_table.py` (127bff9 -> eddd6aa): 4a329d45dcd839b399e71b63add92b2754b8e19209e2993b86258565742ce7c1 -> f9d7056f813506aaa2333acf8693348c9b565d68c5e014d3473edcfb173d35db
- `round3/analysis/regime_table.py` (b04342d -> f1321ac): 2d39c19898c553039e63c0e68872aada1ae83d741b0d4aa6173ce640fec24f7c -> ee40cf2e7bb8080d5b7688192f36a0002c35ac95d370e21455f6f9287abb6fe0
- `round3/analysis/verify_regime_table.py` (3cc8d85 -> aba486e): 7661fc8742145335b81def8a48060b6b5b1455957dea45a530fafdb1c2463748 -> 175de844df2c683fbd1a07fd7651949e185e93dabbaeecc8348c0dc1134b3744
- `round3/analysis/verify_regime_table.py` (acf259f -> 2c05560): 55bf65f31ecf2add8ff3ed87aed3c2c8ca663ec86eaa9ab3ad89136e7170096f -> 61b4fe044c543b0cfd4496f3889b539b8c0a2075196fe3c953b22592b841b9bc
- `round3/analysis/regime_table.py` (2e0f2b0 -> f173afb): 7df3c262856fd10f18746e5875c773c6017f31e7f1851770b6ce6b5ce62c8584 -> f966e140f5591eaf210f60ef410bfdb23a2b417247c584d605cb551676082d12
- `round3/analysis/verify_regime_table.py` (2e0f2b0 -> f173afb): 28531ef7e49eb2aef702f2ac124527b063f6e1a1035995340ad18b63c3d38faf -> ae40ba93bf57023070cb449a574a09b4a01759850bef99d76f1d57a9e44650f8
- `round3/analysis/regime_table.py` (9424dd9 -> d0365d2): 9b1ed2a9454aeffb196215a38b4e3a99e10f0057decf44408ef4d34f37e2dc53 -> d2ef13aad220d11e1b591b7ce97a05e18f294b2a9108115dd1b55accb5acef0c
- `round3/analysis/verify_regime_table.py` (9424dd9 -> d0365d2): c2bf60c414e0928b336cc73cea70b3d519063f95d7ceefd981f3ce35df838d2b -> cf5d9642f6717ba165b2ec9acd158b9eb674a964a2d3823d450fb585be5b1865
- `round3/analysis/regime_table.py` (2f9f912 -> bfedb4e): 27bb8c0b0f189a6478e4e493969f0f21e87e6f73b3e11ef6c538c41c1a93d9e0 -> 7c80f21d0a44e4f1cb2597304cc37da7705f14886013d2edd430c34c0a5dcd4b
- `round3/analysis/regime_table.py` (4dc9e97 -> b06dc07): 5d4ed14cc5433904cfbded91c6bec85e19250866ec05cdb691b74cae4ced810a -> 9ed3c73df2cce8d586b03d92314ae3a8f8177bf61ff1c4e3af7ac8618b9ad071
- `round3/analysis/verify_regime_table.py` (4dc9e97 -> b06dc07): a3e3139777859de58dd2ae3734dcd597840153881fcc3b3a4e14686231036bf4 -> 8903b4283fbc39d4f66f6d2c690d63a4e2e372fb739996ee37bfc99425c200cb
- `round3/analysis/regime_table.py` (0a7ef68 -> 292d1cd): 62d1c13bd4ba72709743122db723d000e189d1f90ac46bf11c0879e10c794f80 -> c0260cc05814aecf486062f1bdfc30957995001859dea606600a59873df24b60
- `round3/results/notes/R2-Maj-06_heldout_diagnostics.md` (24a9e69 -> 8dc5a5e): 0f09b36601ea7a6f70b4dbcad5e0982462b14c848e1dfa728425d5bee1cc050d -> bed63c336284a6ce670d6eb655e3f5f1205292b1c1d584e0afefad888d525fa4
- `round3/results/logs/R3-Ddev_dev_B.log` (24a9e69 -> 8dc5a5e): 21639ddca0b7dd1193e1c77f0c87979c08396450706229672682513c5e4ee37e -> bb8e3ec4c3511bbbcc348473aa7f624c27db85292812e6145c441caf8160bd12
- `round3/results/notes/R2-Min-24_final_checks.md` (24a9e69 -> 8dc5a5e): eb3b78c5edd8ab7ae80d68f6a199bd0d9a2ed696f82cf8e7c9967e624c0ea655 -> d625bd616b53d97d0303e2e4ed134cde1587db49f135ae9da7ec62856acc1d7f
- `round3/results/SHA256SUMS` (24a9e69 -> 8dc5a5e): bb67104db2b12ff4672e1afb99309ac56f2a63a45d71b0d482f1a8b46e8cd15f -> 306edab937ed77b9a5fe4687270e30fa6dbfbfa7e954fb8816efd78afabe0b92
- `round3/results/SHA256SUMS` (f52253f -> 3f45932): e5da99adb4119af15287c736f4672583ea5d618abe7a472a0183efc1547c54ac -> 3de0be6249c5a2ea374166e699ca767b0ced4c79b4c90964429d549776f0df97
- `round3/protocol/reading_rules_cross_round.md` (d907af0 -> 3552921): 781ebb38742e22931ce5932ef83789d5d62a3804c226a8c7a15b49e979a4f05e -> f3bf41d994c375df7749d8f39a63c8550b529f83264a1172b395efe91c534a41
- `round3/protocol/reading_rules_cross_round_addendum_1.md` (3bd2d0c -> b3280c7): 5b5c838b0d063a22a0bf6bdca7991fd275a6e664826ae7ac3acf9d4a1a6ba12b -> f4686a083e1476d3fb72344cc85586386f91dd0d37b338923f1356b0ddead31c
- `round3/protocol/DEVIATIONS_cross_round.md` (3bd2d0c -> b3280c7): ce946325e54d573e4572f9884608b9cbb49ba84cbcd55b35b8b785b9b7cc3cc3 -> f53a65020b7e49457e4e5ab208ee3507bb4da180e6994074881fba6631eae646
- `round3/protocol/DEVIATIONS_cross_round.md` (32b51af -> 6c829a2): 14946b8e7fc01a72dc382af4288a4564e4611671fba0749c987ccd9c20d5a975 -> d684811d9d71278965c981210271e989dba36eafcfb968e60e2c24768fd039a7
- `round3/protocol/DEVIATIONS_cross_round.md` (73893e2 -> 5125d17): f28450ee5a0a8f26a3d58d23a8d7aa3abfaeae72e8289848ae4d31ab95c8e6f7 -> 6d5519cd98c0abc8d85f88eaf45bb2abf279022830dba5ddb474f6f338bac416
- `round3/protocol/DEVIATIONS_cross_round.md` (f47ee17 -> 9a1a413): 568e634ed5079144ed71dcce1b3c9b6a7620a53caa7b096374e7c1937cd63ad2 -> 862b6c1e3f68ee3752fd5ac2cccd1a24d26e2224e02130df26ef7f932275b1cc
- `round3/analysis/regime_table.py` (baf3671 -> 1cbaf0b): 8dab84efe83dab715f11f24073599a6f07f4c85e0592460123c8ce72c91d55c0 -> 31c5287ed37afcb2bf6f5eb95cb6d01e93c1f7675147e15202e69229cb503f5a
- `round3/results/SHA256SUMS` (c1b69b5 -> b396bb5): d34535a439b1ada711b70ec05392a36efe7fbffb8a22426f213bf104fa71119f -> 7341845808136556c276b170f1ee6e98fab2413b6f4aaff01e90267450c1b063
- `round3/results/SHA256SUMS` (cf5fb5b -> 9fb055a): 1c8ba8e6ce77398de943ecb1bf8c5e0cb53c659ce9bb6e3713112931eef81e0a -> 307711cba9f21401f7beec5917b4ef8d759ecd2ef3c738d94930cd5b4eb70b57
- `round3/results/SHA256SUMS` (00da77a -> 2efde3d): e2d4f09e6808a8357b797b7dda7251f7a130eeb6a920021625d145481ca66276 -> 24a1a7a18b008dda27e7890707b3911bcb073dc646b63f86070d38d32f3d0cea
- `round3/results/SHA256SUMS` (03cc738 -> 24e5118): 18263a500344dacc75bf68258dc779aa4ae12fee5a70366a443863dabcd3c596 -> 8339b08ab2da374cdebbcbaa8185e862c42879cfc11313c075e2acf0f98a68e6
- `round3/results/SHA256SUMS` (0e5ff2c -> bf7c2f0): fc39f34212bddf834028bc98be3cf7a37ccfec730edbc74ac1b3225511a8d6ab -> 1def01454daaec38fbb1faf09a220ee229ca4be9e523000eea7ab03e2b725d9d

### Lines of `prism-repro/CHECKSUMS.sha256` that do not match the published file (expected)

`prism-repro/CHECKSUMS.sha256` is the package manifest generated on 31 Oct 2026 for the second submission (tag `v1-submitted`); it is kept
unchanged. At the published head `python scripts/build_manifest.py --verify` reports 25 mismatches: the 23 below that were present already at
2eca5f1, and the two files whose licence metadata the Round-3 release changed. Each file's cause:

- `prism-repro/.gitignore`: changed after the manifest was generated by public commit(s) 67ed52b
- `prism-repro/CITATION.cff`: licence and repository metadata added by public commit(s) 86c7fcd, b1f8e0f
- `prism-repro/KNOWN_ISSUES.md`: redacted in the first rewrite (docstrings or comments); changed after the manifest was generated by public commit(s) 0e77f78, b9c6ec1, 630b589, fb8f341, a660e82, cefd5e1, a45a8f2, d2c0eaf, 9bf9d64, f3edf55, 7b4af38, 07dd42e, 790835f, bbce594, 25defbc, 46a4749, 1ccf6ed, b867a59, f0e1b45, 7c8896d, ec07c1b
- `prism-repro/LICENSE_PENDING.md`: redacted in the first rewrite (docstrings or comments)
- `prism-repro/README.md`: changed after the manifest was generated by public commit(s) a044c01
- `prism-repro/THIRD_PARTY_NOTICES.md`: licence notice corrected by public commit(s) 86c7fcd
- `prism-repro/docs/TEST_REPORT.md`: changed after the manifest was generated by public commit(s) 513fcb1, b835724, 32eeb4b, a044c01, 07dd42e, 34555c4
- `prism-repro/experiments/run_experiments.py`: changed after the manifest was generated by public commit(s) 1c07deb, ec07c1b
- `prism-repro/patches/README.md`: changed after the manifest was generated by public commit(s) 513fcb1
- `prism-repro/scripts/analyze.py`: changed after the manifest was generated by public commit(s) ec07c1b
- `prism-repro/scripts/build_manifest.py`: changed after the manifest was generated by public commit(s) 7b4af38
- `prism-repro/scripts/revision/pc_billing_bounds.py`: changed after the manifest was generated by public commit(s) 9628456
- `prism-repro/src/prism_repro/config.py`: changed after the manifest was generated by public commit(s) 0e86a78, 6c65c92, b9c6ec1, 630b589, a660e82, cefd5e1, ed2a499, 1c07deb, 19bb415; also changed in Round 3 (10d3c74, a33e8a8)
- `prism-repro/src/prism_repro/des.py`: changed after the manifest was generated by public commit(s) 9192899, 9628456, 32eeb4b, b9c6ec1, 07dd42e, 1c07deb, b25aba9, f0e1b45; also changed in Round 3 (10d3c74)
- `prism-repro/src/prism_repro/experiment.py`: changed after the manifest was generated by public commit(s) fb8f341, a660e82, cefd5e1, a45a8f2, ed2a499, abbc4d6, 19bb415; also changed in Round 3 (a33e8a8)
- `prism-repro/src/prism_repro/features.py`: changed after the manifest was generated by public commit(s) fb8f341; also changed in Round 3 (a33e8a8)
- `prism-repro/src/prism_repro/forecast.py`: changed after the manifest was generated by public commit(s) fb8f341, cefd5e1
- `prism-repro/src/prism_repro/latency.py`: changed after the manifest was generated by public commit(s) 6c65c92, b9c6ec1, 630b589, 1c07deb; also changed in Round 3 (10d3c74)
- `prism-repro/src/prism_repro/optimizer.py`: changed after the manifest was generated by public commit(s) de314fb, 1c07deb
- `prism-repro/src/prism_repro/policies.py`: changed after the manifest was generated by public commit(s) 9628456, 1c07deb, abbc4d6
- `prism-repro/src/prism_repro/simulator.py`: changed after the manifest was generated by public commit(s) 9628456, 6c65c92, b9c6ec1, 1c07deb; also changed in Round 3 (10d3c74)
- `prism-repro/tests/test_analytic.py`: redacted in the first rewrite (docstrings or comments); changed after the manifest was generated by public commit(s) b9c6ec1, 630b589
- `prism-repro/tests/test_controller.py`: changed after the manifest was generated by public commit(s) 0e86a78, de314fb, d448445, 513fcb1, be16e61, b835724, fb8f341, a660e82, cefd5e1, ed2a499, 19bb415
- `prism-repro/tests/test_des_online.py`: redacted in the first rewrite (docstrings or comments); changed after the manifest was generated by public commit(s) db0f5df, 32eeb4b, 07dd42e
- `prism-repro/tests/test_simulation.py`: changed after the manifest was generated by public commit(s) a45a8f2, d2c0eaf, 7661416, 9bf9d64
