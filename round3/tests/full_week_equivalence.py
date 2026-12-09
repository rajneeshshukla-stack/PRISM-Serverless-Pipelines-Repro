#!/usr/bin/env python3
"""Full trace-weeks with the gradient-boosted forecaster: Python reference against the native engine, exact equality.

The reference recomputes the forecast online each epoch; the engine uses the memoised batch arrays, so equality also
shows that the two forecasts agree over a whole week. Where Round 2 stored the same week, its value is compared too
(historical trace 106, Configuration A; Windows results). Development trace 101 and historical trace 106 only.
  python round3/tests/full_week_equivalence.py <report.json>
"""
import json
import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import REPO, engine as R  # noqa: E402
from prism_repro.closed_loop import PolicyController  # noqa: E402
from prism_repro.config import PipelineConfig, PrismConfig  # noqa: E402
from prism_repro.des import EventDraws, simulate_events  # noqa: E402
from prism_repro.experiment import WEEK_START, TraceBundle, make_policy  # noqa: E402

FAC = tuple((int(m), tuple(f)) for m, f in json.load(open(os.path.join(
    REPO, "prism-repro/docs/revision/calibration_20261124/exec_factor_measured.json")))["exec_factor_measured"])
B = dict(exec_scaling="measured", exec_factor_measured=FAC, exec_common_frac=0.998, init_max_s=10.0, init_scaling="constant")
WARM = PrismConfig(forecast_train_days=11, conformal_warmup_days=3)
CASES = [
    ("A", {}, PrismConfig(), 106, "val", "stationary", dict(family="PRISM", param=0.01), "C1C2/106/PRISM/val_validation_0.01"),
    ("A", {}, PrismConfig(), 106, "test", "new_spike", dict(family="QuantProv", tau_idx=2, param=None), "C1C2/106/QuantProv_q90/test_new_spike_"),
    ("B", B, PrismConfig(), 101, "test", "stationary", dict(family="PRISM", param=0.02), None),
    ("B warm offset", B, WARM, 101, "test", "growth", dict(family="MemAdapt", tau_idx=2, param=0.4), None),
    ("B warm offset, 12 s", dict(B, deadline=12.0), WARM, 101, "val", "stationary", dict(family="PRISM", param=0.03), None),
]
STORED = os.path.join(REPO, "prism-repro/docs/revision/confirmatory_20261122/run/weeks")


def main(path):
    rows, bundles = [], {}
    for name, over, pc, seed, week, sc, spec, stored in CASES:
        cfg = PipelineConfig().with_(**over)
        key = (name, seed)
        if key not in bundles:
            bundles.clear()
            bundles[key] = TraceBundle(seed, cfg, scenarios=("stationary", "growth", "bursty", "new_spike"), conformal=pc)
        b = bundles[key]
        old = None
        if stored:
            d = os.path.join(STORED, os.path.dirname(stored))
            f = [x for x in sorted(os.listdir(d)) if x.startswith(os.path.basename(stored))][0]
            old = json.load(open(os.path.join(d, f)))
            spec = dict(spec, param=old["param"])
        ws = WEEK_START[week]
        counts = b.traces[sc]["counts"][ws:ws + 10080]
        dr = EventDraws(cfg, counts, seed, 2 if week == "val" else 3)
        t = time.time()
        ref = simulate_events(cfg, dr, controller=PolicyController(make_policy(spec), b, sc, week=week), want_telemetry=True)
        t_ref = time.time() - t
        world = R.World(cfg, counts, seed, 0, draws=dr)
        ctx = R.Context(cfg, ws, b.K_hist(sc)[:ws].copy(), {"gbm": b.forecasts[(sc, week, "gbm")]}, b.r_mean_peak, 2016)
        t = time.time()
        got = R.simulate(world, make_policy(spec), ctx)
        t_new = time.time() - t
        bad = [k for k, v in ref["summary"].items() if not (v == got["summary"][k] or (v != v and got["summary"][k] != got["summary"][k]))]
        same = dict(summary=not bad, P=bool(np.array_equal(ref["raw"]["P_epoch"], got["P_epoch"])),
                    memory=bool(np.array_equal(ref["raw"]["mem_epoch"], got["mem_epoch"])),
                    windows=bool(np.array_equal(ref["raw"]["window_attainment"], got["window_attainment"].astype(np.float32))),
                    **{f: bool(np.array_equal(getattr(ref["raw"]["telemetry"], f)[:-1], got["telemetry"][f][:-1]))
                       for f in ("arrivals", "n_od", "cold", "K")})
        row = dict(case=name, seed=seed, week=week, scenario=sc, policy=spec, records=int(dr.n), identical=same,
                   cost=got["summary"]["cost"], violating=got["summary"]["violating_window_rate"],
                   seconds_reference=round(t_ref, 1), seconds_engine=round(t_new, 1),
                   seconds_engine_decisions=round(got["seconds"]["decide"], 1))
        if old:
            row["stored_round2"] = {k: dict(stored=old[k], now=got["summary"][k], equal=old[k] == got["summary"][k])
                                    for k in ("cost", "violating_window_rate", "record_attainment", "cold_start_ratio",
                                              "overflow_share", "p99_latency")}
        rows.append(row)
        print(json.dumps(row), flush=True)
    ok = all(all(r["identical"].values()) for r in rows)
    json.dump(dict(platform=platform.platform(), python=sys.version.split()[0], numpy=np.__version__, all_identical=ok,
                   cases=rows), open(path, "w", newline="\n"), indent=1)
    print("ALL IDENTICAL" if ok else "DIFFERENCES FOUND")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
