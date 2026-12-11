#!/usr/bin/env python3
"""Full trace-weeks, Python reference against the native engine, at the code paths of the cross-round sweeps (exact equality).

full_week_equivalence.py checked the engine at the default activation lag (2 min) and the truncated Configuration B start-up (and the
untruncated Configuration A one). The cross-round sweeps (reading_rules_cross_round.md) run Configuration B at lags of 5 and 10 min and
with the start-up untruncated, so the same comparison is made there before any of them runs. The comparison code is
full_week_equivalence.main, unchanged; only the cases differ. Development trace 101 only; no held-out trace.
  python round3/tests/full_week_equivalence_variants.py <report.json>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import full_week_equivalence as F  # noqa: E402

B, WARM = F.B, F.WARM
F.CASES = [
    ("B lag 5", dict(B, lag_min=5), WARM, 101, "val", "stationary", dict(family="PRISM", param=0.02), None),
    ("B lag 5", dict(B, lag_min=5), WARM, 101, "test", "new_spike", dict(family="PredHead", param=1.3, hyst=True), None),
    ("B lag 10", dict(B, lag_min=10), WARM, 101, "test", "bursty", dict(family="PRISM", param=0.02), None),
    ("B lag 10", dict(B, lag_min=10), WARM, 101, "test", "new_spike", dict(family="Reactive", param=0.6), None),
    ("B untruncated", dict(B, init_max_s=None), WARM, 101, "test", "growth", dict(family="PRISM", param=0.02), None),
]

if __name__ == "__main__":
    sys.exit(F.main(sys.argv[1]))
