"""The tail variants of forecast_checks.py (R2-Min-07, R3-T12): with the published tail the study's scenario builder equals the production
scenarios; the alternatives move only the 0.999 knot, so only the scenarios above q0.99 change (the highest of the 100 levels, 0.995)."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))

import forecast_checks as FC  # noqa: E402
from prism_repro import forecast as F  # noqa: E402


class TailBuilder(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(7)
        self.Q = [np.sort(rng.gamma(2.0, 50.0, 4)) for _ in range(300)]
        self.Q += [np.array([5.0, 4.0, 9.0, 8.0]), np.zeros(4), np.full(4, 3.0), np.array([0.0, 0.0, 1.0, 50.0])]   # crossed, zero, flat, steep
        self.lv = F.stratified_levels(100)

    def test_published_tail_equals_production(self):
        f = FC.with_tail(1.0)
        for q in self.Q:
            np.testing.assert_allclose(f(q), F.scenarios(q), rtol=0, atol=1e-12)

    def test_only_scenarios_above_q099_change(self):
        g = FC.with_tail(1.0)
        self.assertEqual(int((self.lv > 0.99).sum()), 1)
        for k in (0.0, 3.0):
            f = FC.with_tail(k)
            for q in self.Q:
                np.testing.assert_allclose(f(q)[self.lv <= 0.99], g(q)[self.lv <= 0.99], rtol=0, atol=1e-12)

    def test_knot(self):
        top = self.lv > 0.99
        for q in self.Q:
            c = np.maximum.accumulate(q)
            np.testing.assert_allclose(FC.with_tail(0.0)(q)[top], c[3], rtol=0, atol=1e-12)            # cut: flat at q0.99
            for k in (1.0, 3.0):                                                                          # linear from q0.99 to the knot
                kn = c[3] + k * (c[3] - c[2])
                want = c[3] + (kn - c[3]) * (self.lv[top] - 0.99) / (0.999 - 0.99)
                np.testing.assert_allclose(FC.with_tail(k)(q)[top], want, rtol=1e-12, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
