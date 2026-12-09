#!/usr/bin/env python3
"""Cross-stage dependence, part 1: what correlation alone does to warm latency (R2-Maj-02, R3-Maj-02, R4-Maj-01).

Each stage's log execution time is sqrt(rho) z_record + sqrt(1 - rho) z_stage, times 0.30: the marginal distribution of every
stage is the same for every rho; only the share of variance common to the stages of a record changes (one-factor Gaussian
copula; the correlation between any two stages' log times is rho).
(a) Warm miss probability per memory size, 4 million records per point, common random numbers across rho, with Monte Carlo
    standard errors; the rho at which 1024 MB crosses 0.5% and 1%, refined by bisection on the same draws.
(b) The violating-window rate of the development traces if every record were warm: a bound no capacity can beat.
Both execution scalings are shown at 1024 MB, where they agree because the measured factor is 1 by definition.
Development evidence; no controller is run.   python dependence_warm_miss.py <out dir> [--workers=2]"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prism_r3 import engine, runs  # noqa: E402
from prism_repro.experiment import WEEK_START  # noqa: E402
from prism_repro.latency import lognormal_mult, stage_means  # noqa: E402
from prism_repro.workload import generate_trace  # noqa: E402

N, SEED = 4_000_000, 20261211
RHO = [round(x, 3) for x in np.arange(0, 1.0, 0.05)] + [0.998, 1.0]
DS = (14.5, 13.0, 12.0)


def warm_miss():
    B, A = runs.make_cfg(runs.CONFIG_B), runs.make_cfg()
    rng = np.random.default_rng(SEED)
    zc, z = rng.standard_normal((N, 1)), rng.standard_normal((N, 4))
    ov = (0.1 * lognormal_mult(rng.standard_normal((N, 4)), 0.30)).sum(1)

    def total(rho, cfg, m):
        return lognormal_mult(np.sqrt(rho) * zc + np.sqrt(1 - rho) * z, 0.30) @ stage_means(cfg, m) + ov
    rows = []
    for rho in RHO:
        for name, cfg, sizes in (("B (measured)", B, (512, 1024, 2048, 3008)), ("A (Eq. 2)", A, (1024, 2048))):
            for m in sizes:
                t = total(rho, cfg, m)
                for D in DS:
                    p = float(np.mean(t > D))
                    rows.append(dict(rho=rho, scaling=name, memory_mb=m, deadline_s=D, warm_miss_pct=100 * p, mc_se_pct=100 * np.sqrt(p * (1 - p) / N)))
    cross = []
    for D in (14.5, 13.0):
        for lim in (0.005, 0.01):
            f = lambda r: float(np.mean(total(r, B, 1024) > D)) - lim  # noqa: E731
            if f(0.0) >= 0:
                cross.append(dict(deadline_s=D, level_pct=100 * lim, rho="already above at rho = 0"))
                continue
            lo, hi = 0.0, 1.0
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
            g = [float(np.mean(total(r, B, 1024) > D)) for r in (max(lo - 0.02, 0), min(hi + 0.02, 1))]
            se = np.sqrt(lim * (1 - lim) / N) / ((g[1] - g[0]) / 0.04)
            cross.append(dict(deadline_s=D, level_pct=100 * lim, rho=round((lo + hi) / 2, 3), mc_se_of_rho=round(float(se), 4)))
    return pd.DataFrame(rows), pd.DataFrame(cross)


def bound(seed):
    out = []
    tr = generate_trace(seed, "stationary")["counts"][WEEK_START["test"]:WEEK_START["test"] + 10080]
    for rho in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.998):
        w = engine.World(runs.make_cfg(dict(runs.CONFIG_B, exec_common_frac=rho)), tr, seed, 3)
        for m in (1024, 2048):
            b = w.bounds(m, DS)
            out += [dict(trace=seed, rho=rho, memory_mb=m, deadline_s=D, all_warm_violating_pct=100 * b["viol"][D]) for D in DS]
    return out


if __name__ == "__main__":
    out = sys.argv[1]
    workers = int(dict(a[2:].split("=") for a in sys.argv[2:]).get("workers", 2))
    W, C = warm_miss()
    W.to_csv(os.path.join(out, "R3-T08a_warm_miss_by_correlation.csv"), index=False, lineterminator="\n", float_format="%.6g")
    C.to_csv(os.path.join(out, "R3-T08b_correlation_crossings_1024MB.csv"), index=False, lineterminator="\n")
    print(W[(W.scaling == "B (measured)") & W.rho.isin([0, 0.3, 0.6, 0.9, 0.998])].pivot_table(index=["deadline_s", "rho"], columns="memory_mb", values="warm_miss_pct").round(3))
    print(C.to_string(index=False), flush=True)
    with ProcessPoolExecutor(workers) as ex:
        R = pd.DataFrame([r for x in ex.map(bound, range(101, 106)) for r in x])
    R.to_csv(os.path.join(out, "R3-T08c_all_warm_bound_by_trace.csv"), index=False, lineterminator="\n", float_format="%.6g")
    print(R.groupby(["deadline_s", "memory_mb", "rho"]).all_warm_violating_pct.agg(["mean", "min", "max"]).unstack("rho")["mean"].round(2).to_string())
