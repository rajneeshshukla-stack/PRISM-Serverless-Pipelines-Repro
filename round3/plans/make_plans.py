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
# clock_decimals: sin/cos of the time of day rounded to 12 decimals, so that Windows and Linux train identical forecasters (R2-Maj-22)
WARM = dict(forecast_train_days=11, conformal_warmup_days=3, clock_decimals=12)

FAMILIES = {"PRISM": EPS, "PRISM+screen": EPS, "QuantProv-q90": SCALE, "MemAdapt-q90": dict(SCALE, runs_as="QuantProv-q90"),
            "Reactive": UTIL, "PredHead+S": HEAD}
BASE = dict(configuration="B", split=WARM, deadlines=[14.5, 12.0], scenarios=MAIN, memories=[1024, 2048, 3008],
            cost_level="central", target=0.02, families=FAMILIES)

# settings run on every test week besides the selected ones
REFS = [dict(name="QuantProv-q90, 1024 MB, a = 1", family="QuantProv-q90", mem=1024, param=1.0),
        dict(name="Reactive, 1024 MB, u = 0.6", family="Reactive", mem=1024, param=0.6),
        dict(name="On demand, 1024 MB", family="OnDemand", mem=1024), dict(name="On demand, 2048 MB", family="OnDemand", mem=2048)]
FRONT_PILOT = [dict(family="PRISM", params=EPS["grid"]), dict(family="QuantProv-q90", mem=2048, params=steps(0.0, 1.5, 0.1, 1)),
               dict(family="Reactive", mem=2048, params=steps(0.5, 1.5, 0.1, 1)), dict(family="PredHead+S", mem=2048, params=steps(0.2, 2.0, 0.2, 1))]
# held-out frontier: the pilot's grids reached neither the lowest rates (PRISM, PredHead+S at 12 s) nor the cheap end of Reactive, so each now runs out
# towards the ends of its tuning ladder
FRONT = [dict(family="PRISM", params=[0.001, 0.002, 0.003] + EPS["grid"]), dict(family="QuantProv-q90", mem=2048, params=steps(0.0, 1.5, 0.1, 1) + [1.75, 2.0]),
         dict(family="Reactive", mem=2048, params=steps(0.5, 1.5, 0.1, 1) + [1.75, 2.0]), dict(family="PredHead+S", mem=2048, params=steps(0.2, 2.0, 0.2, 1) + [2.5, 3.0, 4.0])]

PLANS = {
    # development pilot of the whole pipeline: run time, logging, grid coverage (development traces only; run before clock_decimals existed)
    "dev_B_pilot": dict(BASE, split=dict(forecast_train_days=11, conformal_warmup_days=3), status="development", seeds=[101, 102, 103, 104, 105],
                        references=REFS, frontier=FRONT_PILOT, detail=["PRISM", "MemAdapt-q90"]),
}

# ---- development sweeps (exploratory; traces 101-105 unless stated). Each study changes what its name says and nothing else. ----
DEV = [101, 102, 103, 104, 105]
UTIL10 = dict(grid=steps(0.4, 0.9, 0.1, 1), down=[0.1, 0.2, 0.3], up=steps(1.0, 4.0, 0.1, 1), conservative="low")   # sweeps: steps of 0.1
CORE = {**{k: FAMILIES[k] for k in ("PRISM", "QuantProv-q90", "MemAdapt-q90")}, "Reactive": UTIL10}
ONDEMAND = [dict(name="On demand, 1024 MB", family="OnDemand", mem=1024), dict(name="On demand, 2048 MB", family="OnDemand", mem=2048)]


def dev(configuration="B", families=CORE, **kw):
    return dict(BASE, status="development", seeds=DEV, configuration=configuration, families=families, **dict(dict(references=ONDEMAND), **kw))


def variant(name, tag, **prism):
    """PRISM with one controller setting changed, tuned by the same rule as PRISM."""
    return {name: dict(EPS, runs_as="PRISM", prism=prism, tag=tag)}


# the point every Configuration B sweep starts from
PLANS["dev_B"] = dev("B", {**FAMILIES, "Reactive": UTIL10}, detail=["PRISM"])
# Configuration A under the Round-3 protocol, and one ingredient of Configuration B at a time (attribution of A against B)
PLANS["dev_A"] = dev("A", {**FAMILIES, "Reactive": UTIL10}, detail=["PRISM"])
PLANS["dev_A_plus_correlation"] = dev("A", overrides=dict(exec_common_frac=0.998))
PLANS["dev_A_plus_scaling"] = dev("A", overrides=dict(exec_scaling="measured"))
PLANS["dev_A_plus_startup"] = dev("A", overrides=dict(init_scaling="constant", init_max_s=10.0))
# R2-Maj-02: stage correlation (0.998 is dev_B). Between 0.2 and 0.3, 1024 MB stops meeting the target even when every record is warm (R3-T08c)
for r in (0.0, 0.2, 0.3, 0.6, 0.9):
    PLANS[f"dev_B_rho_{round(100 * r):03d}"] = dev(overrides=dict(exec_common_frac=r))
# R2-Maj-05: mean start-up in seconds, platform initialisation included (6 s is dev_B or dev_A)
for t in (0.5, 1.0, 2.0, 3.0, 4.5, 8.0):
    PLANS[f"dev_B_startup_{round(10 * t):02d}"] = dev(overrides=dict(init_mean_1024=t))
    PLANS[f"dev_A_startup_{round(10 * t):02d}"] = dev("A", overrides=dict(init_mean_1024=t), deadlines=[14.5])
# R2-Maj-09: recalibration on and off, each tuned by the same rule, and both frontiers on the test weeks
RECAL = {"PRISM": EPS, **variant("PRISM, no recalibration", "norecal", use_conformal=False)}
EPS_WIDE = [0.001, 0.002, 0.003, 0.005, 0.01, 0.02, 0.03, 0.05, 0.08]
for c, ds in (("A", [14.5]), ("B", [14.5, 12.0])):
    PLANS[f"dev_{c}_recalibration"] = dev(c, RECAL, deadlines=ds, references=[], frontier=[
        dict(family="PRISM", params=EPS_WIDE), dict(family="PRISM", params=EPS_WIDE, prism=dict(use_conformal=False), tag="norecal")])
# R2-Maj-08 (S-07): the published cold-started offset as a separate operational scenario
PLANS["dev_B_cold_offset"] = dev(split=dict(forecast_train_days=14, conformal_warmup_days=0, clock_decimals=12))
# R2-Maj-07, R2-Maj-12: deadlines at which no memory size meets the 1% allowance when warm
PLANS["dev_B_tight_deadlines"] = dev(families={k: FAMILIES[k] for k in ("PRISM", "PRISM+screen", "MemAdapt-q90")}, deadlines=[10.0, 9.0, 8.0])
# R2-Maj-25: does the floor of the cold-hit estimate explain PRISM's premium?
PLANS["dev_B_cold_hit_floor"] = dev(families={"PRISM": EPS, **variant("PRISM, cold-hit floor 0.001", "kfloor0001", kappa_clip=[0.001, 1.0]), "MemAdapt-q90": FAMILIES["MemAdapt-q90"]})
# R2-Maj-18: unseen bursts at set distances from known ones; every rule with and without the same smoothing
UNSMOOTHED = {**variant("PRISM, no smoothing", "nosmooth", use_hysteresis=False), "QuantProv-q90, no smoothing": dict(SCALE), "PredHead": HEAD}
BURST = {**{k: FAMILIES[k] for k in ("PRISM", "QuantProv-q90", "PredHead+S")}, "Reactive": UTIL10, **UNSMOOTHED}
for c, ds in (("A", [14.5]), ("B", [14.5, 12.0])):
    PLANS[f"dev_{c}_bursts_six_hourly"] = dev(c, BURST, deadlines=ds, source=dict(kind="bursts", base="six_hourly"),
                                              scenarios=["none", "after_15", "after_30", "after_60", "after_120", "after_240", "irregular"])
    PLANS[f"dev_{c}_bursts_early_week"] = dev(c, BURST, deadlines=ds, source=dict(kind="bursts", base="early_week"), scenarios=["none", "other_day"])
# R2-Maj-19: the five Huawei arrival series under both configurations, all families
PCT = dict(grid=[50, 60, 70, 80, 90, 95, 97, 99, 99.5, 99.9], down=[0, 10, 20, 30, 40], up=[99.95, 99.99], conservative="high")
SCHED = dict(grid=[1.0, 1.2, 1.4, 1.6, 1.8, 2.0], down=[0.0, 0.2, 0.4, 0.6, 0.8], up=[2.2, 2.4, 2.6, 2.8, 3.0], conservative="high")
REAL = {**FAMILIES, "Reactive": UTIL10, "Static": PCT, "Scheduled": SCHED}
for c in "AB":
    PLANS[f"huawei_{c}"] = dict(dev(c, REAL), seeds=[201, 202, 203, 204, 205], scenarios=["real"], source=dict(kind="huawei2023"), detail=["PRISM"])

# ---- cross-round regression phase (after cycle 4; development traces 101-105, exploratory). Reading rules:
# round3/protocol/reading_rules_cross_round.md, committed before any of these plans ran. Each plan changes one ingredient of dev_B. ----
# Activation lag (Round-1 review R1.3, R3.1, R4.3, R5.M2, R7.5; Round-2 R3-Min-02, R2-Min-14): the Round-2 lag sweep (Supplementary
# Table S30) ran only in the fast simulator under Configuration A; 2 min is dev_B. PredHead+S is kept because Table S30 compares with it.
LAGFAM = {**CORE, "PredHead+S": HEAD}
for _lag in (5, 10):
    PLANS[f"dev_B_lag_{_lag:02d}"] = dev(families=LAGFAM, overrides=dict(lag_min=_lag))
# Start-up truncation (Round-1 review R4.8; deferred in the Round-2 response "to the held-out evaluation", not run since): the declared
# 6 s start-up without the 10 s truncation of Configuration B (dev_B truncates).
PLANS["dev_B_untruncated"] = dev(families=LAGFAM, overrides=dict(init_max_s=None))


# ---- confirmatory evaluation (round3/protocol/PROTOCOL_v3.md): seeds from the declared master seed, reserved for it ----
SEEDS = os.path.join(HERE, "..", "protocol", "seeds_v3.json")
if os.path.exists(SEEDS):
    with open(SEEDS, encoding="utf-8") as _f:
        NEW = json.load(_f)["seeds"]
    PLANS["confirmatory_B"] = dict(BASE, status="prespecified", role="primary evaluation", seeds=NEW, reserved=NEW, references=REFS, frontier=FRONT,
                                   detail=["PRISM", "MemAdapt-q90"])
    PLANS["confirmatory_A"] = dict(BASE, status="prespecified", role="configuration contrast (secondary)", configuration="A", seeds=NEW[:25], reserved=NEW,
                                   references=ONDEMAND, frontier=[], detail=["PRISM"])


def main(names):
    for n in names or PLANS:
        p = os.path.join(HERE, n + ".json")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(name=n, **PLANS[n]), f, indent=1)
            f.write("\n")
        print(p)


if __name__ == "__main__":
    main(sys.argv[1:])
