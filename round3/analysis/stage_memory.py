#!/usr/bin/env python3
"""A limited look at stage-specific memory (R2-Maj-11). Development evidence; PRISM is not redesigned.

The question is what sharing one size costs, so both arms use the same simple rule (the offset-scaled quantile rule with PRISM's
smoothing) and differ only in memory, fixed for the whole run:
  shared     the smallest size whose warm miss probability is at most 0.5% (MemAdapt-q90's rule)
  per stage  among all assignments of 1024, 2048 and 3008 MB to the four stages with a warm miss probability of at most 0.5%, the one with
             the lowest execution cost per record
Both tune their scale on the validation week with the common rule and are tested on the four test weeks, Configuration B.
  python stage_memory.py <forecast dir of a run with traces 101-105> <out dir> [--workers=4]"""
import itertools
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "plans"))
sys.path.insert(0, HERE)
import confirmatory as C  # noqa: E402
import make_plans  # noqa: E402
from prism_r3 import billing, engine, runs  # noqa: E402
from prism_r3.tuning import tune  # noqa: E402
from prism_repro.latency import exec_mult, init_mean, init_seconds, lognormal_mult, stage_means  # noqa: E402
from prism_repro.policies import QuantProv  # noqa: E402

SIZES, SC, N = (1024, 2048, 3008), ("stationary", "growth", "bursty", "new_spike"), 2_000_000


def assignments(cfg):
    rng = np.random.default_rng(20261213)
    X = exec_mult(rng.standard_normal((N, 4)), cfg, np.random.default_rng(20261214))
    ov = (cfg.overhead_mean * lognormal_mult(rng.standard_normal((N, 4)), cfg.overhead_shape)).sum(1)
    T = {m: X * stage_means(cfg, m) for m in SIZES}
    rows = []
    for a in itertools.product(SIZES, repeat=4):
        t = sum(T[m][:, s] for s, m in enumerate(a)) + ov
        rows.append(dict(assignment=a, warm_miss_14_5=float(np.mean(t > 14.5)), warm_miss_12=float(np.mean(t > 12.0)), gbs_per_record=float(sum(stage_means(cfg, m)[s] * m / 1024 for s, m in enumerate(a)))))
    return pd.DataFrame(rows)


class StageWorld(engine.World):
    """A trace-week in which a "memory size" is an assignment of sizes to stages (label = index)."""

    def __init__(self, cfg, counts, seed, key, combos):
        super().__init__(cfg, counts, seed, key)
        self.combos, self.mems = combos, list(range(len(combos)))
        self.d = np.ascontiguousarray([[stage_means(cfg, a[s])[s] for a in combos] for s in range(4)], np.float64)
        self.g = np.ascontiguousarray([[a[s] / 1024.0 for a in combos] for s in range(4)], np.float64)
        self.ini = np.array([init_mean(cfg, 1024)] * len(combos))             # Configuration B: the start-up does not depend on memory

    def z(self, mi):
        if not self._z:
            self._z[0] = np.ascontiguousarray(np.stack([init_seconds(self.cfg, self.dr.init[s], 1024) for s in range(4)]), np.float64)
        return self._z[0]


class StageQuant(QuantProv):
    def __init__(self, a, d, label):
        super().__init__(2, a)
        self._d, self.label_ = d, label

    def prepare(self, ctx):
        super().prepare(ctx)
        self.d = self._d

    def decide(self, k, tel):
        return super().decide(k, tel)[0], self.label_


def cost_ext(cfg, world, r, i):
    pr, g, P, ini = cfg.prices, world.g[:, i], r["P_epoch"], world.ini[i]
    inc, c = np.maximum(np.diff(P, axis=0), 0.0).sum(0), r["components"]
    return float(r["summary"]["cost"] + (inc * g).sum() * billing.ACTIVATION_S["central"] * pr.pc + (inc * g).sum() * ini * pr.od
                 + (P.sum(0) * g).sum() * cfg.epoch_min / 60 * ini / billing.RECYCLE_H["central"] * pr.od
                 + 5e-4 * float(np.sum(g * (np.array(c["n_pc"]) * pr.pcd + np.array(c["n_od"]) * pr.od))))


def one(job):
    fdir, seed, combos = job                                                    # combos: {(deadline, arm): assignment}
    t, cfg = runs.TraceData.load(os.path.join(fdir, f"trace_{seed}.npz")), runs.make_cfg(runs.CONFIG_B)
    uniq = list(dict.fromkeys(combos.values()))
    out, fam = [], make_plans.SCALE

    def worlds(week, sc):
        ws = runs.WEEK_START[week]
        return StageWorld(cfg, t.counts[sc][ws:ws + runs.WEEK], seed, runs.WEEK_INDEX[week], uniq)

    def run(w, week, sc, i, a):
        r = engine.simulate(w, StageQuant(a, w.d[:, i].copy(), i), t.context(cfg, week, sc), deadlines=(14.5, 12.0), want_k=False)
        return cost_ext(cfg, w, r, i), r["by_deadline"]
    v, memo = worlds("val", "stationary"), {}
    sel = {}
    for (D, arm), a in combos.items():
        i = uniq.index(a)

        def ev(_, p):
            if (i, p) not in memo:
                memo[(i, p)] = run(v, "val", "stationary", i, p)
            c, o = memo[(i, p)]
            return dict(cost=c, viol=o[D]["violating_window_rate"])
        sel[(D, arm)] = tune(arm, fam, [None], 0.02, ev)["param"]
    del v
    for sc in SC:
        w, memo = worlds("test", sc), {}
        for (D, arm), a in combos.items():
            i, p = uniq.index(a), sel[(D, arm)]
            if (i, p) not in memo:
                memo[(i, p)] = run(w, "test", sc, i, p)
            c, o = memo[(i, p)]
            out.append(dict(seed=seed, scenario=sc, deadline_s=D, arm=arm, assignment=" / ".join(map(str, a)), scale=p, cost=c, violating_pct=100 * o[D]["violating_window_rate"]))
    return out


if __name__ == "__main__":
    fdir, out = sys.argv[1:3]
    A = assignments(runs.make_cfg(runs.CONFIG_B))
    A.assign(assignment=A.assignment.map(lambda a: " / ".join(map(str, a)))).sort_values("gbs_per_record").to_csv(
        os.path.join(out, "R3-T13a_stage_memory_assignments.csv"), index=False, lineterminator="\n", float_format="%.6g")
    combos = {}
    for D, col in ((14.5, "warm_miss_14_5"), (12.0, "warm_miss_12")):
        ok = A[A[col] <= 0.005]
        combos[(D, "shared size")] = next(a for a in ((m,) * 4 for m in SIZES) if float(A[A.assignment == a][col].iloc[0]) <= 0.005)
        combos[(D, "size per stage")] = ok.sort_values(["gbs_per_record", col]).assignment.iloc[0]
        print(D, combos[(D, "shared size")], combos[(D, "size per stage")], len(ok), "assignments qualify")
    with ProcessPoolExecutor(int(dict(a[2:].split("=") for a in sys.argv[3:]).get("workers", 4))) as ex:
        R = pd.DataFrame([r for x in ex.map(one, [(fdir, s, combos) for s in range(101, 106)]) for r in x])
    R.to_csv(os.path.join(out, "R3-T13b_stage_memory_runs.csv"), index=False, lineterminator="\n", float_format="%.6g")
    P, rows = R.groupby(["deadline_s", "arm", "assignment", "seed"])[["cost", "violating_pct"]].mean().reset_index(), []
    for D, g in P.groupby("deadline_s"):
        a, b = (g[g.arm == n].set_index("seed").sort_index() for n in ("size per stage", "shared size"))
        (c, cl, ch), (v, vl, vh) = C.t_ci(100 * (a.cost / b.cost - 1)), C.t_ci(a.violating_pct - b.violating_pct)
        rows.append(dict(deadline_s=D, per_stage=a.assignment.iloc[0], shared=b.assignment.iloc[0], cost_per_stage=a.cost.mean(), cost_shared=b.cost.mean(), cost_pct=c, cost_lo=cl, cost_hi=ch,
                         violating_per_stage=a.violating_pct.mean(), violating_shared=b.violating_pct.mean(), points=v, points_lo=vl, points_hi=vh))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out, "R3-T13c_stage_memory_summary.csv"), index=False, lineterminator="\n", float_format="%.6g")
    print(S.T.to_string())
