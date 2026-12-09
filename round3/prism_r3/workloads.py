"""Workloads beyond the published scenarios, for development studies only.

burst studies (R2-Maj-18). In the paper's new-spike scenario the unseen spike comes 15 minutes after a known one, so capacity kept by
scale-in smoothing is still there. Here the known spikes are sparse, so the distance can vary:
  six_hourly      known spikes +200% for two minutes at 00:00, 06:00, 12:00 and 18:00 every day; the hourly ones are removed
  early_week      the same spikes, but only on Monday, Tuesday and Wednesday
Days 1-21 hold the known pattern; the test week adds one of
  none            nothing new
  after_<m>       +150% for two minutes, m minutes after every known spike, every day of the test week (recurring)
  other_day       early_week only: the same four spikes of +150% on Friday, Saturday and Sunday, 48 hours or more after the last known one
  irregular       bursts that never recur: 8 a day at random times, +150% to +450%, 2 to 10 minutes
Everything else (daily and weekly profile, noise, random bursts, gamma-mixed Poisson counts, mean rate) is the published
generator's, with the same random streams; there is no level shift, so only the bursts differ.

huawei2023 (R2-Maj-19). The five production arrival series of the paper (Huawei Private 2023, CC BY 4.0), as in
experiments/run_real_traces.py: no trigger minute is assumed known."""
from __future__ import annotations

import os

import numpy as np

from . import REPO
from prism_repro.experiment import TraceBundle
from prism_repro.trace_io import load_minute_csv
from prism_repro.workload import MIN_PER_DAY, WorkloadParams, _bursts

HUAWEI = {201: "150", 202: "72", 203: "60", 204: "183", 205: "42"}
TEST0 = 21 * MIN_PER_DAY


def known_spikes(base: str, n: int) -> np.ndarray:
    t = np.arange(n)
    on = ((t // 60) % 6 == 0) & (t % 60 < 2)
    if base == "early_week":
        on &= (t // MIN_PER_DAY) % 7 < 3
    elif base != "six_hourly":
        raise ValueError(base)
    return on


def new_bursts(base: str, variant: str, seed: int, n: int) -> np.ndarray:
    """Additional load of the test week, in multiples of the baseline."""
    out = np.zeros(n)
    if variant == "none":
        return out
    if variant == "irregular":
        rng = np.random.default_rng([seed, 31])
        k = rng.poisson(8 * 7)
        for s, a, d in zip(rng.integers(TEST0, n, k), rng.uniform(1.5, 4.5, k), rng.integers(2, 11, k)):
            out[s:s + d] += a
        return out
    t = np.arange(n)
    if variant == "other_day":
        if base != "early_week":
            raise ValueError("other_day needs the early_week base")
        out[((t // 60) % 6 == 0) & (t % 60 < 2) & ((t // MIN_PER_DAY) % 7 >= 4) & (t >= TEST0)] = 1.5
        return out
    m = int(variant.split("_")[1])
    start = np.flatnonzero(known_spikes(base, n) & (t % 60 == 0) & (t >= TEST0)) + m
    for s in start[start < n]:
        out[s:s + 2] = 1.5
    return out


def burst_trace(seed: int, base: str, variant: str) -> dict:
    p = WorkloadParams()
    n = p.days * MIN_PER_DAY
    t = np.arange(n)
    rng = np.random.default_rng([seed, 1])                        # the published generator's streams, in its order
    hour, dow = (t % MIN_PER_DAY) / 60.0, (t // MIN_PER_DAY) % 7
    diurnal = (1 + p.h1_amp * np.cos(2 * np.pi * (hour - p.h1_peak_hour) / 24) + p.h2_amp * np.cos(4 * np.pi * (hour - p.h2_peak_hour) / 24))
    weekly = np.where(dow == 5, p.sat_factor, np.where(dow == 6, p.sun_factor, 1.0))
    eps = rng.standard_normal(n) * p.ar_sd * np.sqrt(1 - p.ar_phi ** 2)
    x = np.empty(n)
    x[0] = rng.standard_normal() * p.ar_sd
    for i in range(1, n):
        x[i] = p.ar_phi * x[i - 1] + eps[i]
    bursts = _bursts(rng, n, p.bursts_per_day, p)
    gam = rng.gamma(p.gamma_shape, 1.0 / p.gamma_shape, size=n)
    known, new = 2.0 * known_spikes(base, n), new_bursts(base, variant, seed, n)
    burst_mean = p.bursts_per_day * 0.5 * (p.burst_amp_lo + p.burst_amp_hi) * 0.5 * (p.burst_dur_lo + p.burst_dur_hi) / MIN_PER_DAY
    scale = p.mean_rate / ((5 + p.sat_factor + p.sun_factor) / 7 * (1 + known.mean() + burst_mean))
    rate = scale * diurnal * weekly * np.exp(x - 0.5 * p.ar_sd ** 2) * (1 + known + bursts + new)
    counts = np.random.default_rng([seed, 2]).poisson(rate * gam).astype(np.int64)
    return dict(counts=counts, new=new, trigger_minutes_known=np.array([0, 1]))


class Bundle(TraceBundle):
    """TraceBundle for given counts (as run_real_traces.RealTraceBundle): training and forecasting code unchanged."""

    def __init__(self, seed, cfg, traces: dict, trigger_minutes, split):
        self.seed, self.cfg, self.wp, self.scenarios, self.traces = seed, cfg, None, tuple(traces), traces
        first = traces[self.scenarios[0]]["counts"][:TEST0]
        assert all(np.array_equal(v["counts"][:TEST0], first) for v in traces.values())
        self.trigger_minutes = np.asarray(trigger_minutes, dtype=int)
        self.pc, self.fc_names = split, ("gbm",)
        self._draws, self._khist, self.forecasts, self.forecast_quality, self.models = {}, {}, {}, {}, {}
        self._train_forecasters()


def bundle(source: dict, seed: int, scenarios, split, cfg) -> Bundle:
    if source["kind"] == "bursts":
        tr = {v: burst_trace(seed, source["base"], v) for v in scenarios}
        return Bundle(seed, cfg, tr, [0, 1], split)
    if source["kind"] == "huawei2023":
        c = load_minute_csv(os.path.join(REPO, "prism-repro", "data", "real", f"huawei_fn{HUAWEI[seed]}.csv"))[:28 * MIN_PER_DAY]
        return Bundle(seed, cfg, {"real": dict(counts=c)}, [], split)
    raise ValueError(source)
