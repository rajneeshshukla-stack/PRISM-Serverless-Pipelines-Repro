"""The exact per-stage search: brute force on small instances, and agreement with PRISM's own optimiser on its family."""
import itertools
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "analysis"))

import concurrency_search as X  # noqa: E402
from prism_r3 import runs  # noqa: E402
from prism_repro.config import PrismConfig  # noqa: E402
from prism_repro.optimizer import ChanceConstrainedOptimizer  # noqa: E402


class TestExact(unittest.TestCase):
    def test_brute_force(self):
        for k in range(60):
            rng = np.random.default_rng(k)
            cost = [rng.uniform(0, 5, 9) + np.arange(9) * rng.uniform(-0.3, 1) for _ in range(4)]
            risk = [np.sort(rng.exponential(1, 9))[::-1] for _ in range(4)]
            cap = float(rng.uniform(0.2, 4))
            best = min((sum(c[p] for c, p in zip(cost, P)) for P in itertools.product(range(9), repeat=4) if sum(r[p] for r, p in zip(risk, P)) <= cap), default=None)
            got = X.best_vector(cost, risk, cap)
            if best is None:
                self.assertIsNone(got)
            else:
                self.assertAlmostEqual(got[0], best, places=12)
                self.assertAlmostEqual(sum(c[p] for c, p in zip(cost, got[1])), best, places=12)
                self.assertLessEqual(sum(r[p] for r, p in zip(risk, got[1])), cap + 1e-12)

    def test_published_family_matches_the_optimiser(self):
        n_grid = 0
        for over, m in ((runs.CONFIG_A, 1024), (runs.CONFIG_B, 2048)):
            for eps in (0.01, 0.03):
                opt = ChanceConstrainedOptimizer(runs.make_cfg(over), PrismConfig().with_(eps=eps), 0.79)
                for lam in (200, 900, 2500):
                    scen = np.sort(np.random.default_rng(lam).lognormal(np.log(lam), 0.2, 100))
                    d, s = opt.decide(scen, (m,), 0.3), X.solve(opt, scen, m, 0.3, eps)
                    if not d.feasible:                          # the 21 levels end too low; the integer search does not
                        self.assertIsNone(s["published"])
                        self.assertIsNotNone(s["exact"])
                        n_grid += 1
                        continue
                    np.testing.assert_array_equal(d.P, s["published"][1])
                    self.assertAlmostEqual(d.exp_cost, s["published"][0] + s["requests"], places=10)
                    self.assertLessEqual(s["exact"][0], s["all_levels"][0] + 1e-12)
                    self.assertLessEqual(s["all_levels"][0], s["published"][0] + 1e-12)
        self.assertLess(n_grid, 6)


if __name__ == "__main__":
    unittest.main()
