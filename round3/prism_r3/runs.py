"""Traces, policies and single closed-loop runs for Round 3.

TraceData holds what no execution configuration changes: arrivals, the forecasts of every epoch and the mean-to-peak
ratio. It is built by prism_repro.experiment.TraceBundle (same training code) and stored as one .npz per trace, so the
simulation stage can be repeated anywhere from the same forecasts."""
from __future__ import annotations

import hashlib
import json
import os

import numpy as np

from . import REPO
from . import billing, engine
from .policies import CONCURRENCY, LATENCY, OverflowCache, PrismR3
from prism_repro.config import PipelineConfig, PrismConfig
from prism_repro.experiment import WEEK_INDEX, WEEK_START, KDraws, TraceBundle, make_policy
from prism_repro.latency import miss_table
from prism_repro.workload import MAIN_SCENARIOS, WorkloadParams

WEEK = 7 * 1440
FACTOR_FILE = "prism-repro/docs/revision/calibration_20261124/exec_factor_measured.json"
with open(os.path.join(REPO, FACTOR_FILE), encoding="utf-8") as _f:
    FACTORS = tuple((int(m), tuple(f)) for m, f in json.load(_f)["exec_factor_measured"])
# The two execution configurations, named by their ingredients (PROTOCOL_v3, section 2).
CONFIG_A = {}                                             # assumed constants, independent stage times
CONFIG_B = dict(exec_scaling="measured", exec_factor_measured=FACTORS,          # measured memory-scaling factors
                exec_common_frac=0.998,                                         # correlated stage times (the workload)
                init_scaling="constant", init_max_s=10.0)                       # declared 6 s start-up, at most 10 s
WARM_SPLIT = PrismConfig(forecast_train_days=11, conformal_warmup_days=3)       # fit days 0-10, offset warmed on 11-13
COLD_SPLIT = PrismConfig()                                                      # published: fit days 0-13, offset from 0


def make_cfg(over: dict | None = None) -> PipelineConfig:
    return PipelineConfig().with_(**over) if over else PipelineConfig()


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def cfg_sha(cfg) -> str:
    return sha(cfg.to_dict())[:16]


def file_sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class TraceData:
    FC = ("q_raw", "q_cal", "s", "y")

    def __init__(self, seed, counts, forecasts, r_mean_peak, scenarios, meta):
        self.seed, self.counts, self.forecasts, self.r_mean_peak = seed, counts, forecasts, float(r_mean_peak)
        self.scenarios, self.meta, self._kh = tuple(scenarios), meta, {}

    @classmethod
    def build(cls, seed, split=WARM_SPLIT, scenarios=MAIN_SCENARIOS, wparams: WorkloadParams | None = None, lag_min=2,
              bundle: TraceBundle | None = None):
        cfg = make_cfg(dict(lag_min=lag_min) if lag_min != 2 else None)
        b = bundle or TraceBundle(seed, cfg, wparams, scenarios=scenarios, conformal=split)
        counts = {sc: b.traces[sc]["counts"] for sc in b.scenarios}
        fc = {(sc, wk): {k: np.asarray(b.forecasts[(sc, wk, "gbm")][k]) for k in cls.FC}
              for sc in b.scenarios for wk in ("val", "test")}
        meta = dict(split=str(split), lag_min=lag_min, workload=b.wp.__dict__ if b.wp else None,
                    counts_sha256={sc: hashlib.sha256(np.ascontiguousarray(c, "<i8").tobytes()).hexdigest()
                                   for sc, c in counts.items()})
        return cls(seed, counts, fc, b.r_mean_peak, b.scenarios, json.loads(json.dumps(meta, default=str)))

    def save(self, path):
        arr = {f"counts|{sc}": c for sc, c in self.counts.items()}
        arr.update({f"fc|{sc}|{wk}|{k}": v for (sc, wk), d in self.forecasts.items() for k, v in d.items()})
        arr["r_mean_peak"] = np.array(self.r_mean_peak)
        arr["meta"] = np.array(json.dumps(dict(self.meta, seed=self.seed, scenarios=self.scenarios)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + f".tmp{os.getpid()}.npz"
        np.savez_compressed(tmp, **arr)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path):
        z = np.load(path)
        meta = json.loads(str(z["meta"]))
        sc = meta["scenarios"]
        return cls(meta["seed"], {s: z[f"counts|{s}"] for s in sc},
                   {(s, w): {k: z[f"fc|{s}|{w}|{k}"] for k in cls.FC} for s in sc for w in ("val", "test")},
                   float(z["r_mean_peak"]), sc, meta)

    def k_hist(self, cfg, sc, mem):
        """Concurrency history at memory `mem` before and during the trace (TraceBundle.K_hist, for any size)."""
        key = (sc, int(mem), cfg_sha(cfg))
        if key not in self._kh:
            c = self.counts[sc].astype(float)
            self._kh = {key: np.vstack([KDraws(cfg, self.seed, w).peak_concurrency(c[w * WEEK:(w + 1) * WEEK], mem)
                                        for w in range(4)])}
        return self._kh[key]

    def world(self, cfg, week, sc) -> engine.World:
        sc = self.scenarios[0] if week == "val" else sc
        ws = WEEK_START[week]
        w = engine.World(cfg, self.counts[sc][ws:ws + WEEK], self.seed, WEEK_INDEX[week])
        w.drop_init()
        return w

    def context(self, cfg, week, sc, mem=None, forecast=True, history=False) -> engine.Context:
        """What a policy may know: past concurrency (only when it uses it) and this week's forecasts, revealed in turn."""
        sc = self.scenarios[0] if week == "val" else sc
        ws = WEEK_START[week]
        c = cfg if mem is None or mem == cfg.default_mem else cfg.with_(default_mem=int(mem))
        kh = self.k_hist(cfg, sc, c.default_mem)[:ws] if history else None
        return engine.Context(c, ws, kh, {"gbm": self.forecasts[(sc, week)]} if forecast else {}, self.r_mean_peak,
                              WEEK // cfg.epoch_min)


# ---- policies -------------------------------------------------------------------------------------------------------
# family -> (reads forecasts, reads past concurrency, reads the deadline)
FAMILIES = {"PRISM": (True, False, True), "PRISM+screen": (True, False, True), "QuantProv-q90": (True, False, False),
            "QuantProv-q90, no smoothing": (True, False, False), "QuantProv-q99": (True, False, False), "MemAdapt-q90": (True, False, True), "PredHead+S": (True, False, False),
            "PredHead": (True, False, False), "Reactive": (False, True, False), "Static": (False, True, False),
            "Scheduled": (False, True, False), "OnDemand": (False, False, False)}


def build_policy(spec: dict):
    f, p = spec["family"], spec.get("param")
    if f.startswith("PRISM"):
        return PrismR3(PrismConfig().with_(eps=p, **spec.get("prism", {})), screen=f == "PRISM+screen",
                       record=spec.get("record", False))
    if f == "QuantProv-q90, no smoothing":
        q = make_policy(dict(family="QuantProv", tau_idx=2, param=p))
        q.hyst = None
        return q
    return make_policy({"QuantProv-q90": dict(family="QuantProv", tau_idx=2, param=p),
                        "QuantProv-q99": dict(family="QuantProv", tau_idx=3, param=p),
                        "MemAdapt-q90": dict(family="MemAdapt", tau_idx=2, param=p),
                        "PredHead+S": dict(family="PredHead", hyst=True, param=p),
                        "PredHead": dict(family="PredHead", param=p), "Reactive": dict(family="Reactive", param=p),
                        "Static": dict(family="Static", param=p), "Scheduled": dict(family="Scheduled", param=p),
                        "OnDemand": dict(family="OnDemand")}[f])


def memadapt_size(cfg, tau_w: float = 0.005) -> int:
    """The size MemAdapt-q90 holds under a fixed latency model (policies.MemAdapt.choose_memory)."""
    vw = {m: miss_table(cfg)[m][0] for m in cfg.mem_options}
    ok = [m for m in sorted(cfg.mem_options) if vw[m] <= tau_w]
    return ok[0] if ok else max(cfg.mem_options)


def run_id(spec: dict) -> str:
    d = f"D{spec['deadline']:g}" if FAMILIES[spec["family"]][2] else "Dany"
    extra = "" if not spec.get("tag") else f"|{spec['tag']}"
    p = "-" if spec.get("param") is None else f"{spec['param']:g}"
    return f"{spec['family']}|{spec.get('mem') or 'auto'}|{p}|{d}{extra}"


def risk_cells(res, world, deadlines):
    """Records by arrival minute and number of cold stages (0..4): how many, and how many late at each deadline."""
    dr = world.dr
    nc = np.minimum(res["ncold"], 4).astype(np.int64)
    idx = dr.minute * 5 + nc
    size = dr.n_min * 5
    out = dict(records=np.bincount(idx, minlength=size).reshape(-1, 5).astype(np.int32))
    for D in deadlines:
        out[f"late_{D:g}"] = np.bincount(idx[res["latency"] > D], minlength=size).reshape(-1, 5).astype(np.int32)
    return out


def execute(trace: TraceData, cfg, world, week, sc, spec, deadlines=(14.5, 12.0), detail=False, actuation=None):
    """One closed-loop run. Returns (row, arrays): row is JSON-ready, arrays go to the world's .npz."""
    fam = spec["family"]
    fc, hist, reads_deadline = FAMILIES[fam]
    c = cfg.with_(deadline=float(spec["deadline"])) if reads_deadline and spec["deadline"] != cfg.deadline else cfg
    w = world if c is cfg else _with_cfg(world, c)
    pol = build_policy(dict(spec, record=detail))
    if isinstance(pol, PrismR3):
        pol.cache = w.shared.setdefault("overflow", OverflowCache())
    ctx = trace.context(c, week, sc, None if fam.startswith(("PRISM", "MemAdapt")) else spec.get("mem"), fc, hist)
    ds = (float(spec["deadline"]),) if reads_deadline else tuple(float(d) for d in deadlines)
    res = engine.simulate(w, pol, ctx, deadlines=ds, actuation=actuation, want_records=detail, want_k=detail or fam == "Reactive")
    s, comp = res["summary"], res["components"]
    x = billing.extended_cost(c, s["cost"], res["P_epoch"], res["mem_epoch"], comp)
    row = dict(run=run_id(spec), **{k: spec.get(k) for k in ("family", "param", "mem", "deadline", "tag")},
               cost=s["cost"], cost_ext={lv: x[lv] for lv in billing.LEVELS}, ext_parts=x["parts"], components=comp,
               orchestration=billing.orchestration(comp), overflow_share=s["overflow_share"],
               cold_start_ratio=s["cold_start_ratio"], p99_latency=s["p99_latency"],
               mean_latency=comp["latency_sum_s"] / comp["n_records"], mean_provisioned=float(res["P_epoch"].sum(1).mean()),
               mem_share={str(m): float(np.mean(res["mem_epoch"] == m)) for m in np.unique(res["mem_epoch"])},
               outcome={f"{d:g}": _plain(res["by_deadline"][d]) for d in ds}, cfg_sha=cfg_sha(c),
               seconds=round(res["seconds"]["total"], 2))
    arrays = dict(P=res["P_epoch"].astype(np.int32), mem=res["mem_epoch"].astype(np.int32))
    for d in ds:
        arrays[f"att_{d:g}"] = res["window_attainment_by_deadline"][d].astype(np.float32)
    if isinstance(pol, PrismR3):
        K = len(res["P_epoch"])
        L, r = ({k: v[:K] for k, v in x.items()} for x in (pol.log, pol.rec))
        row["prism"] = dict(kappa_mean=float(r["kappa"].mean()), kappa_floor_share=float(np.mean(
            r["kappa"] <= pol.pcfg.kappa_clip[0] + 1e-12)), infeasible_share=float(1 - r["feasible"].mean()),
            latency_limited_share=float(np.mean(L["cause"] == LATENCY)),
            concurrency_limited_share=float(np.mean(L["cause"] == CONCURRENCY)),
            budget_not_binding_share=float(np.mean(L["free"])), smoothing_raised_share=float(np.mean(
                np.any(res["P_epoch"] > L["P_opt"], axis=1))), mean_excess=float(r["excess"].mean()))
        arrays.update(kappa=r["kappa"].astype(np.float32), cause=L["cause"], free=L["free"], P_opt=L["P_opt"])
        if detail:
            arrays.update({k: L[k].astype(np.float32) for k in ("v_q", "v_mean", "v_q_applied", "v_mean_applied", "cost_opt",
                                                                "cost_applied", "cost_free", "f_mean_applied")})
    if detail:
        t = res["telemetry"]
        arrays.update({k: t[k].astype(np.int32) for k in ("arrivals", "n_od", "cold", "K")})
        arrays.update(risk_cells(res, w, ds))
    return row, arrays


def _plain(d):
    return {k: (bool(v) if isinstance(v, (bool, np.bool_)) else int(v) if isinstance(v, (int, np.integer)) else float(v))
            for k, v in d.items()}


def _with_cfg(world, cfg):
    """The same draws and start-up times under a configuration that differs only in the deadline."""
    import copy
    w = copy.copy(world)
    w.cfg = cfg
    return w
