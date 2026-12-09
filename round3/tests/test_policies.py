"""Round-3 policies and billing: logging changes nothing, the screen does what it says, comparators share one code path."""
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from prism_r3 import billing, engine, runs  # noqa: E402
from prism_r3.policies import CONCURRENCY, FEASIBLE, LATENCY, PrismR3  # noqa: E402
from prism_repro.config import PrismConfig  # noqa: E402
from prism_repro.experiment import WEEK_START, TraceBundle, make_policy  # noqa: E402
from prism_repro.latency import init_mean, miss_table  # noqa: E402
from prism_repro.policies import PRISM  # noqa: E402

H = 600            # ten hours: ten hourly memory decisions


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A, cls.B = runs.make_cfg(runs.CONFIG_A), runs.make_cfg(runs.CONFIG_B)
        b = TraceBundle(101, cls.A, scenarios=("stationary", "new_spike"), forecasters=("seasonal_naive",),
                        conformal=runs.WARM_SPLIT)
        for k in list(b.forecasts):                       # the quick reference forecaster stands in for the GBM
            b.forecasts[(k[0], k[1], "gbm")] = b.forecasts[k]
        cls.t = runs.TraceData.build(101, scenarios=("stationary", "new_spike"), bundle=b)

    def world(self, cfg, sc="new_spike", H=H):
        ws = WEEK_START["test"]
        return engine.World(cfg, self.t.counts[sc][ws:ws + H], 101, 3)

    def run_prism(self, cfg, pol, sc="new_spike"):
        ctx = self.t.context(cfg, "test", sc)
        return engine.simulate(self.world(cfg, sc), pol, ctx)


class TestLoggedPrismIsPublishedPrism(Base):
    def test_same_run_with_and_without_records(self):
        for cfg in (self.A, self.B, self.B.with_(deadline=12.0), self.A.with_(deadline=12.0)):
            for eps in (0.001, 0.005, 0.02, 0.05, 0.08):
                for kw in ({}, dict(optimise_memory=False)):
                    pc = PrismConfig().with_(eps=eps, **kw)
                    p0, p1, p2 = PRISM(pc), PrismR3(pc), PrismR3(pc, record=False)
                    r0, r1, r2 = (self.run_prism(cfg, p) for p in (p0, p1, p2))
                    for r in (r1, r2):
                        self.assertEqual(r0["summary"], r["summary"])
                        np.testing.assert_array_equal(r0["P_epoch"], r["P_epoch"])
                        np.testing.assert_array_equal(r0["mem_epoch"], r["mem_epoch"])
                    for k in ("feasible", "excess", "kappa", "level"):
                        np.testing.assert_array_equal(p0.rec[k], p1.rec[k])

    def test_recorded_risk_and_cost_are_the_optimisers(self):
        pol = PrismR3(PrismConfig().with_(eps=0.02))
        self.run_prism(self.B, pol)
        scen = np.linspace(300, 2400, 100)
        ev = pol.opt.evaluate(scen, (2048,), pol.kappa)
        for j in (0, 5, 20):
            v, c, _ = pol._risk_and_cost(scen, 2048, ev["P"][0, j])
            self.assertAlmostEqual(c, float(ev["cost"][0, j]), places=12)
            self.assertAlmostEqual(v[89], float(ev["v_q"][0, j]), places=14)


class TestOverflowCache(Base):
    def test_shared_values_change_nothing(self):
        from prism_r3.policies import OverflowCache
        cache, n = OverflowCache(), []
        for cfg in (self.B, self.B.with_(deadline=12.0)):
            for eps in (0.005, 0.02, 0.05, 0.08):
                for kw in ({}, dict(use_conformal=False)):
                    pc = PrismConfig().with_(eps=eps, **kw)
                    p0, p1 = PRISM(pc), PrismR3(pc)
                    p1.cache = cache
                    r0, r1 = self.run_prism(cfg, p0), self.run_prism(cfg, p1)
                    self.assertEqual(r0["summary"], r1["summary"])
                    np.testing.assert_array_equal(r0["P_epoch"], r1["P_epoch"])
                    for k in ("feasible", "excess", "kappa", "level"):
                        np.testing.assert_array_equal(p0.rec[k], p1.rec[k])
                    n.append(len(cache.store))
        self.assertLess(n[-1], 4 * n[0])                  # later runs reuse what the first ones computed
        small = OverflowCache(limit=3)
        p1 = PrismR3(PrismConfig().with_(eps=0.02))
        p1.cache = small
        self.assertEqual(self.run_prism(self.B, p1)["summary"], self.run_prism(self.B, PRISM(PrismConfig().with_(eps=0.02)))["summary"])
        self.assertEqual(len(small.store), 3)


class TestSwitching(Base):
    def test_zero_overhead_is_the_published_actuation(self):
        from prism_r3.switching import Switching
        rng = np.random.default_rng(1)
        for mode in ("overlap", "gap"):
            s, d = Switching(0, mode, [0.5, 1, 2, 2.9]), engine.Direct()
            s.start(None), d.start(None)
            for k in range(60):
                P, mi = rng.integers(0, 50, 4).astype(float), int(rng.integers(0, 4))
                for a, b in zip(s.minutes(k, P, mi, 5), d.minutes(k, P, mi, 5)):
                    np.testing.assert_array_equal(a, b)
            self.assertEqual(s.extra_gbs, 0.0)

    def test_hand_case(self):
        from prism_r3.switching import Switching
        A, B = np.array([10.0, 0, 0, 0]), np.array([4.0, 0, 0, 0])
        for mode, serving, mem in (("overlap", [10, 10, 4, 4, 4], [1, 1, 2, 2, 2]), ("gap", [0, 0, 4, 4, 4], [2, 2, 2, 2, 2])):
            s = Switching(2, mode, [0.5, 1, 2, 2.9])
            s.start(None)
            s.minutes(0, A, 1, 5)
            P, m, g = s.minutes(1, B, 2, 5)
            self.assertEqual((P[:, 0].tolist(), m.tolist()), (serving, mem), mode)
            self.assertEqual(s.extra_gbs, 2 * 60 * 4 * 2.0)           # the new pool, billed for two minutes before it serves
        s = Switching(7, "overlap", [0.5, 1, 2, 2.9])               # longer than an epoch
        s.start(None)
        s.minutes(0, A, 1, 5), s.minutes(1, B, 2, 5)
        P, m, _ = s.minutes(2, B, 2, 5)
        self.assertEqual((P[:, 0].tolist(), m.tolist()), ([10, 10, 4, 4, 4], [1, 1, 2, 2, 2]))


class TestScreen(Base):
    def test_never_selects_a_size_that_fails_when_warm(self):
        vw = {m: miss_table(self.B)[m][0] for m in self.B.mem_options}
        self.assertGreater(vw[1024], 0.01)                # Configuration B, 14.5 s: 1024 MB fails the 1% allowance
        loose = PrismConfig().with_(eps=0.08)
        published, screened = PrismR3(loose), PrismR3(loose, screen=True)
        r0, r1 = self.run_prism(self.B, published), self.run_prism(self.B, screened)
        self.assertTrue(np.any(r0["mem_epoch"] == 1024))  # the published rule accepts it at eps = 0.08
        self.assertTrue(np.all([vw[int(m)] < 0.01 for m in r1["mem_epoch"]]))

    def test_identical_to_prism_where_every_size_it_would_use_passes(self):
        pc = PrismConfig().with_(eps=0.02)
        r0, r1 = self.run_prism(self.B, PrismR3(pc)), self.run_prism(self.B, PrismR3(pc, screen=True))
        np.testing.assert_array_equal(r0["P_epoch"], r1["P_epoch"])
        np.testing.assert_array_equal(r0["mem_epoch"], r1["mem_epoch"])

    def test_latency_limited_epochs_do_not_raise_capacity(self):
        cfg = self.B.with_(deadline=8.0)                  # no size meets 1% when warm
        self.assertGreater(min(v[0] for v in miss_table(cfg).values()), 0.01)
        pc = PrismConfig().with_(eps=0.02)
        p0, p1 = PrismR3(pc), PrismR3(pc, screen=True)
        r0, r1 = self.run_prism(cfg, p0), self.run_prism(cfg, p1)
        K = H // 5
        self.assertTrue(np.all(p0.log["cause"][:K] == LATENCY) and np.all(p1.log["cause"][:K] == LATENCY))
        self.assertLess(r1["P_epoch"].sum(), 0.75 * r0["P_epoch"].sum())       # the published fallback takes the top level
        self.assertTrue(np.all(p1.log["free"][:K]))       # cost minimum at the chosen size

    def test_concurrency_limited_branch_is_the_published_fallback(self):
        pc = PrismConfig().with_(eps=0.0006)              # above v_w(2048), too tight for the capacity grid
        p0, p1 = PrismR3(pc), PrismR3(pc, screen=True)
        self.run_prism(self.B, p0), self.run_prism(self.B, p1)
        self.assertIn(CONCURRENCY, set(p0.log["cause"][:H // 5].tolist()))
        np.testing.assert_array_equal(p0.log["cause"], p1.log["cause"])
        np.testing.assert_array_equal(p0.log["P_opt"], p1.log["P_opt"])

    def test_cause_codes(self):
        pol = PrismR3(PrismConfig().with_(eps=0.02))
        self.run_prism(self.B, pol)
        self.assertTrue(np.all(pol.log["cause"][:H // 5] == FEASIBLE))


class TestComparatorsAtAConfiguredSize(Base):
    def test_memadapt_is_quantprov_at_the_size_it_selects(self):
        for D in (14.5, 12.0):
            cfg = self.B.with_(deadline=D)
            m = runs.memadapt_size(cfg)
            self.assertEqual(m, 2048)
            for a in (0.0, 0.4, 1.1):
                r0 = engine.simulate(self.world(cfg), make_policy(dict(family="MemAdapt", tau_idx=2, param=a)),
                                     self.t.context(cfg, "test", "new_spike"))
                r1 = engine.simulate(self.world(cfg), runs.build_policy(dict(family="QuantProv-q90", param=a)),
                                     self.t.context(cfg, "test", "new_spike", mem=m))
                self.assertEqual(r0["summary"], r1["summary"])
                np.testing.assert_array_equal(r0["P_epoch"], r1["P_epoch"])

    def test_scale_zero_is_on_demand_execution(self):
        r0 = engine.simulate(self.world(self.B), runs.build_policy(dict(family="QuantProv-q90", param=0.0)),
                             self.t.context(self.B, "test", "new_spike", mem=2048))
        r1 = engine.simulate(self.world(self.B), runs.build_policy(dict(family="OnDemand")),
                             self.t.context(self.B, "test", "new_spike", mem=2048, forecast=False))
        self.assertEqual(r0["summary"], r1["summary"])

    def test_reactive_reads_the_history_of_its_own_size(self):
        for m in (1024, 2048):
            ctx = self.t.context(self.B, "test", "new_spike", mem=m, forecast=False, history=True)
            self.assertEqual(ctx.cfg.default_mem, m)
            np.testing.assert_array_equal(ctx.K_hist_default, self.t.k_hist(self.B, "new_spike", m)[:WEEK_START["test"]])
        b = TraceBundle(101, self.A, scenarios=("stationary",), forecasters=("seasonal_naive",))
        np.testing.assert_array_equal(b.K_hist("stationary"), self.t.k_hist(self.A, "stationary", 1024))


class TestTraceFile(Base):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.npz")
            self.t.save(p)
            u = runs.TraceData.load(p)
        self.assertEqual((u.seed, u.r_mean_peak, u.scenarios), (self.t.seed, self.t.r_mean_peak, self.t.scenarios))
        for k, d0 in self.t.forecasts.items():
            for f, a in d0.items():
                np.testing.assert_array_equal(a, u.forecasts[k][f])


class TestBilling(Base):
    def test_hand_case(self):
        cfg = self.B
        pr = cfg.prices
        P = np.array([[10, 0, 0, 0], [12, 0, 0, 0], [9, 0, 0, 0], [9, 0, 0, 0], [4, 1, 0, 0]], float)
        mem = np.array([2048, 2048, 2048, 2048, 3008])
        inc = billing.added_environments(P, mem)
        np.testing.assert_array_equal(inc.sum(1), [2, 0, 0, 5])      # +2; a decrease; nothing; a new version adds 4 + 1
        comp = dict(n_pc=[100, 0, 0, 0], n_od=[50, 0, 0, 0])
        x = billing.extensions(cfg, P, mem, comp)
        g2, g3, i2, i3 = 2.0, 3008 / 1024, init_mean(cfg, 2048), init_mean(cfg, 3008)
        self.assertEqual(i2, i3)                                       # the start-up does not depend on memory
        self.assertAlmostEqual(x["lower"]["activation"], (2 * g2 + 5 * g3) * 60 * pr.pc, places=15)
        self.assertAlmostEqual(x["upper"]["activation"], (2 * g2 + 5 * g3) * 300 * pr.pc, places=15)
        self.assertAlmostEqual(x["lower"]["init"], (2 * g2 + 5 * g3) * i2 * pr.pcd, places=15)
        self.assertAlmostEqual(x["central"]["init"], (2 * g2 + 5 * g3) * i2 * pr.od, places=15)
        env_gbh = ((10 + 12 + 9 + 9) * g2 + 5 * g3) * 5 / 60
        self.assertEqual(x["lower"]["recycling"], 0.0)
        self.assertAlmostEqual(x["upper"]["recycling"], env_gbh / 2 * i2 * pr.od, places=15)
        self.assertEqual(x["memory_switches"], 1)

    def test_bounds_are_ordered_and_constant_schedules_pay_no_activation(self):
        row, _ = runs.execute(self.t, self.B, self.world(self.B), "test", "new_spike",
                              dict(family="QuantProv-q90", param=0.8, mem=2048))
        c = row["cost_ext"]
        self.assertTrue(row["cost"] < c["lower"] < c["central"] < c["upper"])
        flat = billing.extensions(self.B, np.full((2016, 4), 7.0), np.full(2016, 2048), dict(n_pc=[0] * 4, n_od=[0] * 4))
        self.assertEqual(flat["upper"]["activation"] + flat["upper"]["init"], 0.0)


class TestRiskCells(Base):
    def test_cells_add_up(self):
        w = self.world(self.B)
        row, arr = runs.execute(self.t, self.B, w, "test", "new_spike", dict(family="QuantProv-q90", param=0.3, mem=2048),
                                detail=True)
        self.assertEqual(int(arr["records"].sum()), w.dr.n)
        for D in ("14.5", "12"):
            self.assertEqual(int(arr[f"late_{D}"].sum()), round(row["outcome"][D]["late_records"]))
        self.assertEqual(int((arr["records"] * np.arange(5)).sum()), sum(row["components"]["n_cold"]))


if __name__ == "__main__":
    unittest.main()
