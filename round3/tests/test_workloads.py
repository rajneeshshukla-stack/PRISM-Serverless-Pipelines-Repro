"""Burst workloads: the new load is where it should be, nothing else changes, and the past of every variant is the same."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from prism_r3 import workloads as W  # noqa: E402

DAY, T0 = 1440, 21 * 1440


class TestBursts(unittest.TestCase):
    def test_distance_from_the_last_known_spike(self):
        for base, vs in (("six_hourly", [15, 30, 60, 120, 240]),):
            known = np.flatnonzero(W.known_spikes(base, 28 * DAY))
            for m in vs:
                new = np.flatnonzero(W.new_bursts(base, f"after_{m}", 1, 28 * DAY))
                self.assertEqual(len(new), 2 * 28)
                self.assertTrue(np.all(new >= T0))
                first = new[::2]
                self.assertTrue(np.all(first - known[np.searchsorted(known, first) - 2] == m))
        new = np.flatnonzero(W.new_bursts("early_week", "other_day", 1, 28 * DAY))
        known = np.flatnonzero(W.known_spikes("early_week", 28 * DAY))
        self.assertGreaterEqual((new - known[np.searchsorted(known, new) - 1]).min(), 29 * 60)
        self.assertEqual(len(new), 24)

    def test_variants_share_their_past_and_the_mean_rate(self):
        for base, vs in (("six_hourly", ["none", "after_60", "irregular"]), ("early_week", ["none", "other_day"])):
            tr = {v: W.burst_trace(102, base, v)["counts"] for v in vs}
            for v in vs[1:]:
                np.testing.assert_array_equal(tr[v][:T0], tr["none"][:T0])
                self.assertGreater(tr[v][T0:].sum(), tr["none"][T0:].sum())
            self.assertAlmostEqual(tr["none"][:T0].mean() / 600, 1.0, delta=0.06)

    def test_huawei_series(self):
        from prism_r3 import runs
        b = W.bundle(dict(kind="huawei2023"), 201, ("real",), runs.WARM_SPLIT, runs.make_cfg())
        t = runs.TraceData.build(201, bundle=b)
        self.assertEqual(t.scenarios, ("real",))
        self.assertEqual(len(t.forecasts[("real", "test")]["y"]), 2016)
        self.assertAlmostEqual(t.counts["real"].mean(), 600, delta=3)


if __name__ == "__main__":
    unittest.main()
