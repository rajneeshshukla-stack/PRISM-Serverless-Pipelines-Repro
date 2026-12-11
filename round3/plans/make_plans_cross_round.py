#!/usr/bin/env python3
"""Plans of the cross-round regression phase (after cycle 4; development traces 101-105, exploratory). Reading rules:
round3/protocol/reading_rules_cross_round.md, committed (d907af0) before any of these plans ran. Each plan changes one ingredient of dev_B.

round3/plans/make_plans.py is part of PROTOCOL_v3's freeze manifest, so it is imported here, never edited. d907af0 first wrote these three plans by
adding the same lines to make_plans.py itself, which `freeze.py verify` then reported as a change to a frozen file; the lines were moved here
unchanged (round3/protocol/DEVIATIONS_cross_round.md, X-1). The plan files they write are byte-identical to those of d907af0, whose SHA-256 the
reading rules list and the runs recorded, so no run is affected.

- Activation lag (Round-1 review R1.3, R3.1, R4.3, R5.M2, R7.5; Round-2 R3-Min-02, R2-Min-14): the Round-2 lag sweep (Supplementary Table S30)
  ran only in the fast simulator under Configuration A; 2 min is dev_B. PredHead+S is kept because Table S30 compares with it.
- Start-up truncation (Round-1 review R4.8; deferred in the Round-2 response "to the held-out evaluation", not run since): the declared 6 s
  start-up without the 10 s truncation of Configuration B (dev_B truncates).
  python round3/plans/make_plans_cross_round.py [--out=<dir>] [name ...]      # default: the three plans, into round3/plans"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_plans as M  # noqa: E402  (frozen; writes nothing on import)

LAGFAM = {**M.CORE, "PredHead+S": M.HEAD}
PLANS = {}
for _lag in (5, 10):
    PLANS[f"dev_B_lag_{_lag:02d}"] = M.dev(families=LAGFAM, overrides=dict(lag_min=_lag))
PLANS["dev_B_untruncated"] = M.dev(families=LAGFAM, overrides=dict(init_max_s=None))


def main(args):
    out = next((a.split("=", 1)[1] for a in args if a.startswith("--out=")), M.HERE)
    for n in [a for a in args if not a.startswith("--")] or PLANS:
        p = os.path.join(out, n + ".json")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(name=n, **PLANS[n]), f, indent=1)
            f.write("\n")
        print(p)


if __name__ == "__main__":
    main(sys.argv[1:])
