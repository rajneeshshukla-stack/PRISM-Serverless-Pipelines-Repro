#!/usr/bin/env python3
"""Write the Round-3 plan files (round3/plans/*.json). A plan is the whole design of one study; the driver records its hash.
  python round3/plans/make_plans.py [name ...]      # default: every plan
Grids and ladders are explicit lists, so the expansion rule of tuning.py can be read off the file."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def steps(a, b, s, nd=2):
    n = round((b - a) / s)
    return [round(a + i * s, nd) for i in range(n + 1)]


EPS = dict(grid=[0.005, 0.01, 0.02, 0.03, 0.05, 0.08], down=[0.003, 0.002, 0.001], up=[0.1, 0.15, 0.2, 0.3, 0.5],
           conservative="low")
SCALE = dict(grid=steps(0.6, 1.5, 0.1, 1), down=steps(0.0, 0.5, 0.1, 1), up=steps(1.6, 3.0, 0.1, 1), conservative="high")
HEAD = dict(grid=steps(1.0, 2.0, 0.1, 1), down=steps(0.0, 0.9, 0.1, 1), up=steps(2.1, 4.0, 0.1, 1), conservative="high")
UTIL = dict(grid=steps(0.40, 0.90, 0.05), down=steps(0.10, 0.35, 0.05), up=steps(0.95, 4.0, 0.05), conservative="low")
MAIN = ["stationary", "growth", "bursty", "new_spike"]
WARM = dict(forecast_train_days=11, conformal_warmup_days=3)

FAMILIES = {"PRISM": EPS, "PRISM+screen": EPS, "QuantProv-q90": SCALE, "MemAdapt-q90": dict(SCALE, runs_as="QuantProv-q90"),
            "Reactive": UTIL, "PredHead+S": HEAD}
BASE = dict(configuration="B", split=WARM, deadlines=[14.5, 12.0], scenarios=MAIN, memories=[1024, 2048, 3008],
            cost_level="central", target=0.02, families=FAMILIES)

PLANS = {
    # development pilot: run time, logging, grid coverage (traces 101-102)
    "dev_B_pilot": dict(BASE, status="development", seeds=[101, 102],
                        references=[dict(name="QuantProv-q90 at 1024 MB", family="QuantProv-q90", mem=1024, from_validation=True),
                                    dict(name="Reactive at 1024 MB", family="Reactive", mem=1024, from_validation=True),
                                    dict(name="On demand, 1024 MB", family="OnDemand", mem=1024),
                                    dict(name="On demand, 2048 MB", family="OnDemand", mem=2048)],
                        frontier=[dict(family="PRISM", params=EPS["grid"]),
                                  dict(family="QuantProv-q90", mem=2048, params=steps(0.0, 1.5, 0.1, 1)),
                                  dict(family="Reactive", mem=2048, params=steps(0.5, 1.5, 0.1, 1)),
                                  dict(family="PredHead+S", mem=2048, params=steps(0.2, 2.0, 0.2, 1))],
                        detail=["PRISM", "MemAdapt-q90"]),
}


def main(names):
    for n in names or PLANS:
        p = os.path.join(HERE, n + ".json")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(name=n, **PLANS[n]), f, indent=1)
            f.write("\n")
        print(p)


if __name__ == "__main__":
    main(sys.argv[1:])
