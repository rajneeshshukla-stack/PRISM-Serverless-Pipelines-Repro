#!/usr/bin/env python3
"""Run several plans one after the other with the driver; a plan that is already complete costs a few seconds.
  python round3/plans/run_studies.py <runs root> --workers=4 [--forecasts=<dir>] <plan> [<plan> ...]
--forecasts is used only for plans on the published workload with the warmed split and lag, whose forecasts are the same."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from prism_r3 import driver  # noqa: E402

root, rest = sys.argv[1], sys.argv[2:]
opts = [a for a in rest if a.startswith("--")]
shared = next((a for a in opts if a.startswith("--forecasts=")), None)
common = [a for a in opts if a is not shared]
bad = []
for name in (a for a in rest if not a.startswith("--")):
    path = os.path.join(HERE, name + ".json")
    p = driver.load_plan(path)
    same = p["split"] == dict(forecast_train_days=11, conformal_warmup_days=3, clock_decimals=12) and not p.get("source") and not p.get("workload") and "lag_min" not in p.get("overrides", {}) \
        and p["scenarios"] == ["stationary", "growth", "bursty", "new_spike"] and set(p["seeds"]) <= set(range(101, 106))
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "prism_r3", "driver.py"), "run", path, os.path.join(root, name), *common, *([shared] if shared and same else [])],
                       stdout=subprocess.DEVNULL)
    print(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), name, "ok" if r.returncode == 0 else f"FAILED ({r.returncode})", f"{(time.time() - t) / 60:.1f} min", flush=True)
    bad += [name] * (r.returncode != 0)
print("done; failed:", bad or "none")
sys.exit(1 if bad else 0)
