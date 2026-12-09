#!/usr/bin/env python3
"""Clock features that are the same on every platform (R2-Maj-22).    python -m unittest round3/tests/test_portable_features.py
The time of day has 1,440 values, so one check covers every trace. The hash below must hold on Windows and on Linux."""
import hashlib
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prism_r3  # noqa: E402,F401
from prism_repro.config import PrismConfig  # noqa: E402
from prism_repro.features import FeatureBuilder  # noqa: E402

EXPECTED = "11cc7fe46bf8876f248e4d4f1f75c046d7431555a829957957d08ccad045871f"


class TestPortableFeatures(unittest.TestCase):
    def setUp(self):
        self.N = np.random.default_rng(7).poisson(600, 5 * 1440)

    def test_rounded_clock_features_have_the_expected_bytes(self):
        fb = FeatureBuilder(self.N, [0, 1, 30], clock_decimals=12)
        day = np.stack([fb.sin_t[:1440], fb.cos_t[:1440]]).astype("<f8")
        self.assertEqual(hashlib.sha256(day.tobytes()).hexdigest(), EXPECTED)

    def test_only_the_clock_features_change_and_only_in_the_13th_decimal(self):
        a, b = FeatureBuilder(self.N, [0, 1, 30]), FeatureBuilder(self.N, [0, 1, 30], clock_decimals=12)
        ts = np.arange(a.min_t, 5 * 1440 - 7)
        (X, la), (Y, lb) = a.matrix(ts), b.matrix(ts)
        j = [a.names().index(n) for n in ("sin_tod", "cos_tod")]
        rest = [i for i in range(X.shape[1]) if i not in j]
        self.assertTrue(np.array_equal(X[:, rest], Y[:, rest]) and np.array_equal(la, lb))
        self.assertLessEqual(np.abs(X[:, j] - Y[:, j]).max(), 0.5e-12 + 1e-15)

    def test_the_published_setting_is_the_default(self):
        self.assertIsNone(PrismConfig().clock_decimals)


if __name__ == "__main__":
    unittest.main()
