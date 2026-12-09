"""The native engine equals the Python event-level simulator exactly: costs, outcomes, telemetry, decisions, latencies.

Every comparison is == on floats, not a tolerance. Short horizons run here; full trace-weeks with the gradient-boosted
forecaster are compared by round3/tests/full_week_equivalence.py (its report is kept with the run records)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from prism_r3 import engine as R  # noqa: E402
from prism_repro.closed_loop import PolicyController, ScheduleController  # noqa: E402
from prism_repro.config import PipelineConfig, PrismConfig  # noqa: E402
from prism_repro.des import EventDraws, simulate_events  # noqa: E402
from prism_repro.experiment import WEEK_START, TraceBundle, make_policy  # noqa: E402

FAC = ((512, (2.026158, 2.013151, 2.012798, 2.033747)), (1024, (1.0, 1.0, 1.0, 1.0)),
       (2048, (0.57838, 0.574046, 0.57394, 0.571574)), (3008, (0.578199, 0.572444, 0.573641, 0.570857)))
CONFIGS = {
    "A": {},
    "A12": dict(deadline=12.0),
    "B": dict(exec_scaling="measured", exec_factor_measured=FAC, exec_common_frac=0.998, init_max_s=10.0,
              init_scaling="constant"),
    "B_eq3_start": dict(exec_scaling="measured", exec_factor_measured=FAC, exec_common_frac=0.998, init_max_s=10.0),
    "short_keepalive": dict(keepalive_min=1, init_mean_1024=9.0),
}
SPECS = {
    "PRISM": dict(family="PRISM", param=0.02, fc="seasonal_naive"),
    "PRISM_tight": dict(family="PRISM", param=0.002, fc="seasonal_naive"),
    "QuantProv": dict(family="QuantProv", tau_idx=2, param=0.8, fc="seasonal_naive"),
    "MemAdapt": dict(family="MemAdapt", tau_idx=2, param=0.5, fc="seasonal_naive"),
    "PredHead+S": dict(family="PredHead", hyst=True, param=1.1, fc="seasonal_naive"),
    "Reactive": dict(family="Reactive", param=0.6),
    "Static": dict(family="Static", param=80),
    "OnDemand": dict(family="OnDemand"),
}
H = 240


def context(b, cfg, sc, week, n_min, fc="seasonal_naive"):
    ws = WEEK_START[week]
    E = cfg.epoch_min
    return R.Context(cfg, ws, b.K_hist(sc)[:ws].copy(), {fc: b.forecasts[(sc, week, fc)]} if fc else {}, b.r_mean_peak,
                     -(-n_min // E))


class Fixed:
    """A schedule as a policy, for the engine; ScheduleController is its counterpart in the reference."""
    def __init__(self, P, mem):
        self.P, self.mem = P, mem

    def prepare(self, ctx):
        pass

    def decide(self, k, tel):
        return self.P[k], int(self.mem[k])


class TestPairwiseSum(unittest.TestCase):
    def test_equals_numpy_sum(self):
        rng = np.random.default_rng(5)
        L = R._lib()
        for n in [1, 2, 7, 8, 9, 15, 16, 127, 128, 129, 135, 136, 200, 255, 256, 257, 1000, 4097, 12345, 100_003]:
            for scale in (1.0, 1e-9):
                a = rng.lognormal(0, 3, n) * scale
                a[rng.uniform(size=n) < 0.3] = 0.0
                self.assertEqual(L.r3_pairwise_sum(R._ptr(a), n), float(a.sum()), n)


class TestAgainstReference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundles = {}

    def bundle(self, name):
        if name not in self.bundles:
            cfg = PipelineConfig().with_(**CONFIGS[name])
            self.bundles[name] = (cfg, TraceBundle(101, cfg, scenarios=("stationary", "new_spike"),
                                                   forecasters=("seasonal_naive",)))
        return self.bundles[name]

    def compare(self, case, ref, got, dr):
        for k, v in ref["summary"].items():
            g = got["summary"][k]
            self.assertTrue(v == g or (v != v and g != g), f"{case}: {k} {v!r} != {g!r}")
        np.testing.assert_array_equal(ref["raw"]["P_epoch"], got["P_epoch"], case)
        np.testing.assert_array_equal(ref["raw"]["mem_epoch"], got["mem_epoch"], case)
        np.testing.assert_array_equal(ref["raw"]["window_attainment"], got["window_attainment"].astype(np.float32), case)
        t = ref["raw"]["telemetry"]
        for f in ("arrivals", "n_od", "cold", "K"):
            hi = dr.n_min - 1 if f == "K" else dr.n_min     # the reference folds later events into its last K minute
            np.testing.assert_array_equal(getattr(t, f)[:hi], got["telemetry"][f][:hi], f"{case}: {f}")
        seen = ref["raw"]["observed"]
        for f in ("N", "K", "P", "n_od", "cold", "arrivals", "mem"):     # the policy saw the same thing, NaN included
            np.testing.assert_array_equal(getattr(seen, f), getattr(got["view"], f), f"{case}: view {f}")

    def test_policies_in_every_configuration(self):
        for cname in CONFIGS:
            cfg, b = self.bundle(cname)
            for week, sc in (("test", "new_spike"), ("val", "stationary")):
                ws = WEEK_START[week]
                counts = b.traces[sc]["counts"][ws:ws + H]
                dr = EventDraws(cfg, counts, 101, 3 if week == "test" else 2)
                world = R.World(cfg, counts, 101, 0, draws=dr)
                for pname, spec in SPECS.items():
                    with self.subTest(config=cname, week=week, policy=pname):
                        ref = simulate_events(cfg, dr, controller=PolicyController(make_policy(spec), b, sc, week=week),
                                              want_telemetry=True)
                        fc = None if pname in ("Reactive", "Static", "OnDemand") else "seasonal_naive"
                        got = R.simulate(world, make_policy(spec), context(b, cfg, sc, week, H, fc), want_records=True)
                        self.compare(f"{cname}/{week}/{pname}", ref, got, dr)
                        self.assertAlmostEqual(sum(got["components"][k] for k in (
                            "cost_capacity", "cost_requests", "cost_exec_pc", "cost_exec_od", "cost_init")),
                            got["summary"]["cost"], places=9)
                        self.assertEqual(int(got["ncold"].sum()), sum(got["components"]["n_cold"]))

    def test_schedules_with_memory_switches_and_idle_stages(self):
        for cname in ("A", "B", "B_eq3_start", "short_keepalive"):
            cfg, b = self.bundle(cname)
            for trial in range(4):
                rng = np.random.default_rng(trial)
                counts = b.traces["new_spike"]["counts"][WEEK_START["test"]:WEEK_START["test"] + H].copy()
                if trial == 1:
                    counts[100:130] = 0                      # an empty half hour
                if trial == 2:
                    counts = rng.poisson(3, H)               # low volume: pools drain, keep-alive expires
                dr = EventDraws(cfg, counts, 7, trial)
                K = H // cfg.epoch_min
                P = np.floor(counts.mean() / 60 * np.array([0.8, 4, 2.5, 1.2]) * rng.uniform(0, 1.6, (K, 4)))
                mem = np.full(K, 1024)
                for k in range(1, K):
                    mem[k] = rng.choice(cfg.mem_options) if rng.uniform() < 0.25 else mem[k - 1]
                ref = simulate_events(cfg, dr, controller=ScheduleController(P, mem), want_telemetry=True)
                got = R.simulate(R.World(cfg, counts, 7, 0, draws=dr), Fixed(P, mem), context(b, cfg, "stationary", "test",
                                                                                            H, None))
                self.compare(f"{cname}/schedule {trial}", ref, got, dr)

    def test_long_requests_span_epochs(self):
        cfg = PipelineConfig().with_(warm_mean_1024=(150.0, 420.0, 90.0, 260.0))
        counts = np.random.default_rng(3).poisson(5, H)
        dr = EventDraws(cfg, counts, 101, 3)
        K = H // cfg.epoch_min
        P, mem = np.tile([9.0, 30.0, 5.0, 20.0], (K, 1)), np.where(np.arange(K) % 9 < 5, 1024, 2048)
        ref = simulate_events(cfg, dr, controller=ScheduleController(P, mem), want_telemetry=True)
        _, b = self.bundle("A")
        got = R.simulate(R.World(cfg, counts, 101, 0, draws=dr), Fixed(P, mem), context(b, cfg, "stationary", "test", H, None))
        self.compare("long requests", ref, got, dr)

    def test_other_deadlines_are_scored_as_the_reference_scores_them(self):
        cfg, b = self.bundle("B")
        counts = b.traces["new_spike"]["counts"][WEEK_START["test"]:WEEK_START["test"] + H]
        dr = EventDraws(cfg, counts, 101, 3)
        spec = SPECS["QuantProv"]
        got = R.simulate(R.World(cfg, counts, 101, 0, draws=dr), make_policy(spec),
                         context(b, cfg, "new_spike", "test", H), deadlines=(14.5, 12.0, 10.0))
        for D in (14.5, 12.0, 10.0):
            ref = simulate_events(cfg.with_(deadline=D), dr, controller=PolicyController(make_policy(spec), b, "new_spike"))
            for k, v in got["by_deadline"][D].items():
                r = ref["summary"][k]
                self.assertTrue(v == r or (v != v and r != r), (D, k, v, r))


class TestMemoForecast(unittest.TestCase):
    def test_hides_the_future_and_matches_the_online_forecast(self):
        cfg = PipelineConfig()
        for pc in (PrismConfig(), PrismConfig(forecast_train_days=11, conformal_warmup_days=3)):
            b = TraceBundle(101, cfg, scenarios=("stationary",), forecasters=("seasonal_naive",), conformal=pc)
            from prism_repro.closed_loop import OnlineForecast
            for week in ("val", "test"):
                ws = WEEK_START[week]
                tel = type("T", (), {})()
                tel.N = b.traces["stationary"]["counts"][ws:ws + 10080].astype(float)
                on = OnlineForecast(b, "stationary", week, "seasonal_naive", cfg, 2016)
                me = R.MemoForecast(b.forecasts[("stationary", week, "seasonal_naive")], cfg)
                for k in range(400):
                    on.step(k, tel)
                    me.step(k)
                    if k % 50 == 0:
                        self.assertTrue(np.all(np.isnan(me.arrays["q_cal"][k + 1:])))
                        self.assertTrue(np.all(np.isnan(me.arrays["y"][max(k - 1, 0):])))
                for f in ("q_raw", "q_cal", "s"):
                    np.testing.assert_array_equal(on.arrays[f][:400], me.arrays[f][:400], f"{week} {f}")


if __name__ == "__main__":
    unittest.main()
