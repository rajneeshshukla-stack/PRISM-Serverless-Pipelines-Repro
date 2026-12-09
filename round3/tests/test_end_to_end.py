"""The whole pipeline on a small workload: driver (forecast, validation, test), resumption, confirmatory statistics, diagnostics.

20 executions a minute instead of 600, four traces, two scenarios and short grids: the numbers mean nothing, the plumbing is
the real one. The reserved-seed guard and the separation of the test stage from everything but selection.json are checked."""
import glob
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "round3"))
sys.path.insert(0, os.path.join(ROOT, "round3", "analysis"))

EPS = dict(grid=[0.02, 0.05], down=[0.01], up=[0.08], conservative="low")
SC = dict(grid=[0.8, 1.2], down=[0.0, 0.4], up=[1.6, 2.0], conservative="high")
UT = dict(grid=[0.5, 0.8], down=[0.3], up=[1.1, 1.5], conservative="low")
PLAN = dict(name="smoke", status="test", configuration="B", split=dict(forecast_train_days=11, conformal_warmup_days=3, clock_decimals=12), deadlines=[14.5, 12.0],
            scenarios=["stationary", "new_spike"], memories=[1024, 2048, 3008], cost_level="central", target=0.02, seeds=[7, 8, 9, 10], reserved=[10],
            workload=dict(mean_rate=20.0),
            families={"PRISM": EPS, "PRISM+screen": EPS, "QuantProv-q90": SC, "MemAdapt-q90": dict(SC, runs_as="QuantProv-q90"), "Reactive": UT, "PredHead+S": SC},
            references=[dict(name="QuantProv-q90, 1024 MB", family="QuantProv-q90", mem=1024, param=1.0), dict(name="On demand, 2048 MB", family="OnDemand", mem=2048)],
            frontier=[dict(family="PRISM", params=[0.02, 0.05]), dict(family="QuantProv-q90", mem=2048, params=[0.0, 0.4, 0.8, 1.2]),
                      dict(family="Reactive", mem=2048, params=[0.5, 0.8]), dict(family="PredHead+S", mem=2048, params=[0.8, 1.2])], detail=["PRISM", "MemAdapt-q90"])


def drive(plan, out, *extra):
    env = dict(os.environ, PYTHONHASHSEED="0", OMP_NUM_THREADS="1")
    return subprocess.run([sys.executable, os.path.join(ROOT, "round3/prism_r3/driver.py"), "run", plan, out, "--workers=4", "--allow_dirty=yes", *extra],
                          capture_output=True, text=True, env=env)


class TestEndToEnd(unittest.TestCase):
    def test_everything(self):
        with tempfile.TemporaryDirectory() as d:
            p, out = os.path.join(d, "plan.json"), os.path.join(d, "run")
            json.dump(PLAN, open(p, "w"))
            r = drive(p, out)
            self.assertNotEqual(r.returncode, 0)                          # seed 10 is reserved
            self.assertIn("reserved", r.stderr)
            self.assertFalse(os.path.exists(out))
            from prism_r3 import driver
            h = driver.load_plan(p)["sha256"]
            r = drive(p, out, "--confirm=" + h, "--stages=forecast,val")
            self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
            self.assertEqual(glob.glob(os.path.join(out, "*", "test_*")), [])  # selections exist, no test week does
            sel = json.load(open(os.path.join(out, "7", "selection.json")))["selections"]
            self.assertEqual(len(sel), 12)
            q = next(s for s in sel if s["family"] == "QuantProv-q90" and s["deadline"] == 14.5)
            self.assertIn("1024", q["skipped_sizes"])
            r = drive(p, out, "--confirm=" + h, "--stages=test")
            self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
            self.assertEqual(len(glob.glob(os.path.join(out, "*", "test_*.json"))), 8)
            self.assertEqual(glob.glob(os.path.join(out, "*", "partial_*")), [])
            log = open(os.path.join(out, "run.log")).read()
            self.assertNotIn("cost", log)                                    # the log shows no outcome of a test week
            before = {f: os.path.getmtime(f) for f in glob.glob(os.path.join(out, "*", "*.json"))}
            self.assertEqual(drive(p, out, "--confirm=" + h).returncode, 0)    # everything is reused
            self.assertEqual(before, {f: os.path.getmtime(f) for f in before})
            import confirmatory
            import diagnostics
            comp, T = confirmatory.main(out, os.path.join(d, "tables"), "X")
            self.assertTrue(comp["one_plan_and_code"] and comp["missing_traces"] == [] and comp["test_weeks_found"] == 8)
            q = T["paired_primary"]
            self.assertEqual(len(q), 3 * 2 * 4)
            self.assertTrue((q.traces == 4).all())
            self.assertEqual(len(T["paired_holm"]), 6)
            for k in ("matched_fixed_targets", "matched_at_prism_rate", "paired_secondary", "validation_frontiers", "family_means"):
                self.assertGreater(len(T[k]), 0, k)
            G = diagnostics.main(out, os.path.join(d, "tables"), "Y", os.path.join(out, "forecasts"))
            e = G["erlang_b_by_phase"]
            self.assertEqual(int(e[e.phase == "all"].epochs.iloc[0]), 4 * 2 * 2016)
            self.assertEqual(int(e[(e.phase != "all") & (e.deadline_s == 12)].epochs.sum()), 4 * 2 * 2016)
            s = G["cold_start_strata"]
            a = s[(s.stratum == "all") & (s.deadline_s == 12)].set_index("cold_stages").records
            self.assertEqual(int(a["any"]), int(a.drop("any").sum()))
            self.assertEqual(G["fallback_causes"].groupby("deadline").epochs.sum().tolist(), [4 * 2 * 2016] * 2)


if __name__ == "__main__":
    unittest.main()
