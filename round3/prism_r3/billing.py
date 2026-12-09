"""Extended billing model (R2-Maj-14), applied after a run to its schedule and usage, identically for every policy.

The published model (Eqs. (8)-(9)) bills capacity, executions at the provisioned or on-demand rate, on-demand
initialisation and requests. Added here, with lower / central / upper values where AWS does not state the rule:
  activation  capacity is billed "from the time you enable it": each environment added is billed before it is usable.
              Lower 60 s (the simulator's gap between a decision and activation), central 120 s (the activation lag L),
              upper 300 s (one more five-minute billing period).
  init        each environment added runs its initialisation, which AWS bills; the rate is not stated. Lower: the
              provisioned duration price; central and upper: the on-demand price.
  recycling   AWS recycles provisioned environments ("every few hours") and bills the new initialisation. Lower none;
              central every 8 h; upper every 2 h, at the same rate as init.
  rounding    durations are rounded up to 1 ms: lower 0, central 0.5 ms, upper 1 ms per invocation.
A memory change publishes a new version, so its whole pool counts as added. The pool present when the week starts does
not: the week is a slice of continuous operation, the same for every policy.
Orchestration (Step Functions Express) is kept separate, in `orchestration`: its request part is identical for every
policy, its duration part follows the record latency (R2-Min-17). All amounts are modelled, not invoices."""
from __future__ import annotations

import numpy as np

from prism_repro.latency import init_mean

LEVELS = ("lower", "central", "upper")
ACTIVATION_S = dict(lower=60.0, central=120.0, upper=300.0)
RECYCLE_H = dict(lower=None, central=8.0, upper=2.0)
ROUND_MS = dict(lower=0.0, central=0.5, upper=1.0)
SFN = dict(request=1.0e-6, gbs=1.667e-5, gb=64 / 1024.0, round_s=0.05)     # first tier; mean rounding to 100 ms is 50 ms


def added_environments(P_epoch, mem_epoch):
    """Environments added at each epoch boundary (K-1, S); a memory change adds the whole new pool."""
    P, m = np.asarray(P_epoch, float), np.asarray(mem_epoch)
    inc = np.maximum(np.diff(P, axis=0), 0.0)
    sw = m[1:] != m[:-1]
    inc[sw] = P[1:][sw]
    return inc


def extensions(cfg, P_epoch, mem_epoch, comp: dict) -> dict:
    """The added charges in USD per week, per component and level, from a schedule and a run's usage components."""
    pr = cfg.prices
    m = np.asarray(mem_epoch)
    g = m / 1024.0
    inc = added_environments(P_epoch, mem_epoch).sum(1)
    ini = np.array([init_mean(cfg, int(x)) for x in np.unique(m)])
    ini = ini[np.searchsorted(np.unique(m), m)]
    gb_added = float((inc * g[1:]).sum())
    gbs_init = float((inc * g[1:] * ini[1:]).sum())
    env_h_gbs = float((np.asarray(P_epoch, float).sum(1) * g * ini).sum() * cfg.epoch_min / 60.0)   # env-hours x GB x s
    n_pc, n_od = float(np.sum(comp["n_pc"])), float(np.sum(comp["n_od"]))
    n = n_pc + n_od
    # mean memory per invocation, from the GB-s: memory is constant in almost every run; weight by epoch otherwise
    gm = float(g.mean())
    out = {}
    for lv in LEVELS:
        rate = pr.pcd if lv == "lower" else pr.od
        rec = 0.0 if RECYCLE_H[lv] is None else env_h_gbs / RECYCLE_H[lv] * rate
        ms = ROUND_MS[lv] * 1e-3
        out[lv] = dict(activation=gb_added * ACTIVATION_S[lv] * pr.pc, init=gbs_init * rate, recycling=rec,
                       rounding=ms * gm * (n_pc * pr.pcd + n_od * pr.od))
        out[lv]["total"] = sum(out[lv].values())
    out["environments_added"], out["memory_switches"] = float(inc.sum()), int(np.sum(m[1:] != m[:-1]))
    out["executions"] = n
    return out


def extended_cost(cfg, base: float, P_epoch, mem_epoch, comp: dict) -> dict:
    x = extensions(cfg, P_epoch, mem_epoch, comp)
    return dict(base=float(base), **{lv: float(base + x[lv]["total"]) for lv in LEVELS}, parts=x)


def orchestration(comp: dict) -> dict:
    """Step Functions Express charge of the week at first-tier prices: request part and duration part (USD)."""
    n, lat = comp["n_records"], comp["latency_sum_s"]
    return dict(requests=n * SFN["request"], duration=(lat + n * SFN["round_s"]) * SFN["gb"] * SFN["gbs"])
