"""The tuning rule: expansion, exact pruning of memory sizes, and the shortcut for PRISM+screen."""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from prism_r3 import driver, engine, runs  # noqa: E402
from prism_r3.tuning import select, tune  # noqa: E402
from prism_repro.experiment import WEEK_START, TraceBundle  # noqa: E402

FAM = dict(grid=[0.6, 0.7, 0.8], down=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5], up=[0.9, 1.0, 1.1], conservative="high")


class TestRule(unittest.TestCase):
    def test_expands_until_interior(self):
        r = tune("f", FAM, [2048], 0.02, lambda m, p: dict(cost=100 + 50 * p, viol=0.0 if p >= 0.2 - 1e-9 else 0.5))
        self.assertEqual((r["param"], r["at_hard_limit"], [e["param"] for e in r["expansions"]]), (0.2, False, [0.5, 0.4, 0.3, 0.2, 0.1]))

    def test_stops_at_a_hard_limit_and_says_so(self):
        r = tune("f", FAM, [2048], 0.02, lambda m, p: dict(cost=100 + 50 * p, viol=0.0))
        self.assertEqual((r["param"], r["at_hard_limit"]), (0.0, True))

    def test_takes_the_least_violating_when_nothing_complies(self):
        r = tune("f", FAM, [2048], 0.02, lambda m, p: dict(cost=100 + 50 * p, viol=0.9 - p / 10))
        self.assertEqual((r["param"], r["compliant"], r["at_hard_limit"]), (1.1, False, True))

    def test_ties_go_to_the_more_conservative_setting(self):
        rows = [dict(mem=None, param=e, cost=10.0, viol=0.01) for e in (0.08, 0.02, 0.05)]
        self.assertEqual(select(rows, 0.02, "low")["param"], 0.02)
        self.assertEqual(select(rows, 0.02, "high")["param"], 0.08)

    def test_pruning_changes_no_selection(self):
        sizes, n_skipped = [1024, 2048, 3008], 0
        for k in range(400):
            rng = np.random.default_rng(k)
            floor = {m: float(rng.choice([0.0, 0.005, 0.03, 0.4]) * rng.uniform(0.5, 1.5)) for m in sizes}   # all-warm rate
            base = {m: float(rng.uniform(80, 140)) * (1 + i / 3) for i, m in enumerate(sizes)}                 # execution cost
            noise = {(m, i): rng.uniform(0, 0.01) for m in sizes for i in range(40)}

            def ev(m, p):
                i = round(10 * p)
                return dict(cost=base[m] + 30 * p + 8 * (1 - p) ** 2, viol=min(floor[m] + 0.06 * max(0, 1.2 - p) ** 2 + noise[(m, i)], 1.0))
            full = tune("f", FAM, sizes, 0.02, ev)
            cut = tune("f", FAM, sizes, 0.02, ev, lambda m: dict(cost=base[m], viol=floor[m]))
            self.assertEqual((full["compliant"], full["mem"], full["param"]), (cut["compliant"], cut["mem"], cut["param"]), k)
            n_skipped += len(cut["skipped_sizes"])
        self.assertGreater(n_skipped, 300)                     # the case is exercised


class TestOnRuns(unittest.TestCase):
    H = 900

    @classmethod
    def setUpClass(cls):
        A = runs.make_cfg()
        b = TraceBundle(101, A, scenarios=("stationary", "new_spike"), forecasters=("seasonal_naive",), conformal=runs.WARM_SPLIT)
        for k in list(b.forecasts):
            b.forecasts[(k[0], k[1], "gbm")] = b.forecasts[k]
        cls.t = runs.TraceData.build(101, scenarios=("stationary", "new_spike"), bundle=b)
        cls.B = runs.make_cfg(runs.CONFIG_B)
        ws = WEEK_START["test"]
        cls.w = engine.World(cls.B, cls.t.counts["new_spike"][ws:ws + cls.H], 101, 3)

    def ex(self, spec, **kw):
        return runs.execute(self.t, self.B, self.w, "test", "new_spike", spec, **kw)

    def test_no_run_beats_the_bounds(self):
        for m in (1024, 2048, 3008):
            b = self.w.bounds(m, (14.5, 12.0))
            for spec in [dict(family="QuantProv-q90", param=a, mem=m) for a in (0.0, 0.4, 1.0, 4.0)] + [dict(family="Reactive", param=0.5, mem=m)]:
                r, _ = self.ex(spec)
                self.assertGreater(r["cost"], b["cost"])
                for D in ("14.5", "12"):
                    self.assertGreaterEqual(r["outcome"][D]["violating_window_rate"], b["viol"][float(D)])
            r, _ = self.ex(dict(family="QuantProv-q90", param=40.0, mem=m))          # far too much capacity: no cold start, the bound is met
            self.assertEqual(sum(r["components"]["n_cold"]), 0)
            self.assertEqual(r["outcome"]["12"]["violating_window_rate"], b["viol"][12.0])

    def test_skipping_the_concurrency_sweep_changes_nothing(self):
        for spec in (dict(family="QuantProv-q90", param=0.5, mem=2048), dict(family="PRISM", param=0.02, deadline=12.0)):
            a, x = self.ex(spec)
            b, y = self.ex(spec, detail=True)
            for k in ("cost", "cost_ext", "outcome", "components", "p99_latency", "mem_share"):
                self.assertEqual(a[k], b[k], k)
            for k in x:
                np.testing.assert_array_equal(x[k], y[k], k)

    def test_dropping_the_raw_startup_draws_changes_nothing(self):
        ws = WEEK_START["test"]
        w = engine.World(self.B, self.t.counts["new_spike"][ws:ws + self.H], 101, 3)
        w.drop_init()
        self.assertEqual(w.dr.init.size, 1)
        for spec in (dict(family="QuantProv-q90", param=0.2, mem=1024), dict(family="OnDemand", mem=2048), dict(family="PRISM", param=0.05, deadline=14.5)):
            a, b = self.ex(spec)[0], runs.execute(self.t, self.B, w, "test", "new_spike", spec)[0]
            self.assertEqual({k: a[k] for k in ("cost", "outcome", "components")}, {k: b[k] for k in ("cost", "outcome", "components")})

    def test_unsmoothed_quantile_rule(self):
        a, x = self.ex(dict(family="QuantProv-q90, no smoothing", param=0.6, mem=2048))
        b, y = self.ex(dict(family="QuantProv-q90", param=0.6, mem=2048))
        self.assertTrue(np.all(x["P"] <= y["P"]) and np.any(x["P"] < y["P"]))

    def test_screen_shortcut_equals_the_simulated_variant(self):
        with tempfile.TemporaryDirectory() as d:
            self.t.save(os.path.join(d, "forecasts", "trace_101.npz"))
            plan = dict(name="t", sha256="0" * 64, configuration="B", deadlines=[14.5, 12.0])
            R = driver.Runner(plan, d, 101, "test", "new_spike", "c" * 64)
            R._world = self.w
            used = 0
            for D in (14.5, 12.0):
                for eps in (0.005, 0.02, 0.05, 0.08):
                    spec = dict(family="PRISM", param=eps, deadline=D)
                    R.run(spec)
                    got, arr = R.run(dict(spec, family="PRISM+screen"))
                    real, x = self.ex(dict(spec, family="PRISM+screen"))
                    used += "identical_to" in got
                    for k in ("cost", "outcome", "components", "mem_share"):
                        self.assertEqual(got[k], real[k], (D, eps, k))
                    np.testing.assert_array_equal(arr["P"], x["P"])
            self.assertGreaterEqual(used, 4)
            again = driver.Runner(plan, d, 101, "test", "new_spike", "c" * 64)       # a restart reads the saved runs
            again._world = "not needed"
            self.assertEqual(again.run(dict(family="PRISM", param=0.02, deadline=12.0))[0]["cost"],
                             R.done["PRISM|auto|0.02|D12"][0]["cost"])
            R.finish()


if __name__ == "__main__":
    unittest.main()
