#!/usr/bin/env python3
"""Run a Round-3 plan: forecasts, validation tuning, test weeks. Resumable, one file per trace-week.

  python round3/prism_r3/driver.py run <plan.json> <out> [--seeds=101-105] [--workers=4] [--stages=forecast,val,test]
                                     [--forecasts=<forecast folder of another run with the same traces and split>]

A plan (JSON) fixes the execution configuration, split, deadlines, families, grids, ladders and the settings run on the
test weeks; its SHA-256 and the code identity are written into every output, and a stored world is reused only if both
match. Stages:
  forecast  train the forecasters of each trace and store arrivals and forecasts (forecasts/trace_<seed>.npz)
  val       every family's grid on the validation week, with expansion; writes <seed>/val.json and <seed>/selection.json
            (each run is saved as it completes, under <seed>/partial_*, and removed when the week is done)
  test      the selected settings, the plan's reference settings and its frontier grid on each test week
The test stage reads selection.json and nothing else from earlier stages; the val stage never reads a test week.
If the plan names reserved seeds, the driver refuses to touch them without --confirm=<plan sha256>."""
import hashlib
import json
import os
import pickle
import platform
import shutil
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("PYTHONHASHSEED", "0")

import numpy as np  # noqa: E402

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from prism_r3 import REPO, engine, runs, workloads  # noqa: E402
from prism_r3.tuning import tune  # noqa: E402

CODE_FILES = ["round3/prism_r3/" + f for f in ("engine.py", "policies.py", "billing.py", "runs.py", "tuning.py", "workloads.py", "driver.py")] \
    + ["round3/native/des_engine.c", runs.FACTOR_FILE] \
    + ["prism-repro/src/prism_repro/" + f for f in ("closed_loop.py", "config.py", "des.py", "experiment.py", "features.py",
                                                    "forecast.py", "latency.py", "metrics.py", "optimizer.py", "policies.py",
                                                    "risk.py", "simulator.py", "workload.py")]


def lf_sha(path):
    return hashlib.sha256(open(os.path.join(REPO, path), "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def code_identity():
    files = {f: lf_sha(f) for f in CODE_FILES}
    return dict(files=files, sha256=runs.sha(files), engine_binary=os.path.basename(engine.lib_path()),
                engine_binary_sha256=runs.file_sha(engine.lib_path()))


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True).stdout.strip()


def environment():
    import scipy
    import sklearn
    return dict(commit=git("rev-parse", "HEAD"), dirty=git("status", "--porcelain", "--", *CODE_FILES), code=code_identity(),
                platform=platform.platform(), machine=platform.machine(), python=sys.version.split()[0],
                numpy=np.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__,
                threads={v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                                                        "PYTHONHASHSEED")})


def load_plan(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return dict(json.loads(raw), sha256=hashlib.sha256(raw).hexdigest())


def plan_cfg(plan):
    over = dict({"A": runs.CONFIG_A, "B": runs.CONFIG_B}[plan["configuration"]], **plan.get("overrides", {}))
    if over.get("exec_scaling") == "measured":
        over.setdefault("exec_factor_measured", runs.FACTORS)
    return runs.make_cfg(over)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def write_npz(path, arrays):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}.npz"
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def trace_file(plan, out, seed):
    d = plan.get("forecast_dir")
    return os.path.join(d if d else os.path.join(out, "forecasts"), f"trace_{seed}.npz")


def stamp(plan, code):
    return dict(plan=plan["name"], plan_sha256=plan["sha256"], code_sha256=code, finished_utc=time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime()))


def valid(path, plan, code):
    if not os.path.exists(path):
        return False
    try:
        s = json.load(open(path, encoding="utf-8"))["stamp"]
    except Exception:
        return False
    return s["plan_sha256"] == plan["sha256"] and s["code_sha256"] == code


# ---- stages ---------------------------------------------------------------------------------------------------------
def do_forecast(plan, out, seed, code):
    p = trace_file(plan, out, seed)
    if not os.path.exists(p):
        split = runs.COLD_SPLIT.with_(**plan["split"])
        wp = runs.WorkloadParams(**{k: (tuple(map(tuple, v)) if isinstance(v, list) else v)
                                    for k, v in plan["workload"].items()}) if plan.get("workload") else None
        lag, scs = plan.get("overrides", {}).get("lag_min", 2), tuple(plan["scenarios"])
        b = workloads.bundle(plan["source"], seed, scs, split, runs.make_cfg(dict(lag_min=lag))) if plan.get("source") else None
        runs.TraceData.build(seed, split, scs, wp, lag, bundle=b).save(p)
    return dict(seed=seed, file=p, sha256=runs.file_sha(p))


class Runner:
    """Executes the runs of one trace-week, saving each as it completes, so an interrupted week resumes where it stopped.
    PRISM+screen is not simulated where it provably repeats PRISM: if no epoch of the published run used the fallback and
    every size it used passes the screen, the screened search picks the same candidate in every epoch."""

    def __init__(self, plan, out, seed, week, sc, code):
        self.plan, self.week, self.sc = plan, week, sc
        self.key = f"{plan['sha256'][:16]}_{code[:16]}"
        self.dir = os.path.join(out, str(seed), f"partial_{week}_{sc or 'validation'}")
        os.makedirs(self.dir, exist_ok=True)
        self.trace = runs.TraceData.load(trace_file(plan, out, seed))
        self.cfg = plan_cfg(plan)
        self._world, self.done = None, {}

    @property
    def world(self):
        if self._world is None:
            self._world = self.trace.world(self.cfg, self.week, self.sc)
        return self._world

    def _same_as_published(self, spec, detail):
        if spec["family"] != "PRISM+screen" or spec.get("prism") or detail:
            return None
        twin = runs.run_id(dict(spec, family="PRISM"))
        if twin not in self.done:
            return None
        row, arr = self.done[twin]
        c = self.cfg.with_(deadline=float(spec["deadline"]))
        lim = min(c.sla_eps, spec["param"])
        ok = row["prism"]["infeasible_share"] == 0.0 and all(runs.miss_table(c)[int(m)][0] < lim for m in row["mem_share"])
        return (dict(row, run=runs.run_id(spec), family="PRISM+screen", identical_to=twin), arr) if ok else None

    def run(self, spec, detail=False):
        rid = runs.run_id(spec)
        if rid in self.done:
            return self.done[rid]
        p = os.path.join(self.dir, hashlib.sha256(f"{rid}|{detail}|{self.key}".encode()).hexdigest()[:24] + ".pkl")
        r = None
        if os.path.exists(p):
            with open(p, "rb") as f:
                r = pickle.load(f)
        if r is None:
            r = self._same_as_published(spec, detail) or runs.execute(self.trace, self.cfg, self.world, self.week, self.sc, spec,
                                                                       self.plan["deadlines"], detail=detail)
            with open(p + f".tmp{os.getpid()}", "wb") as f:
                pickle.dump(r, f, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(p + f".tmp{os.getpid()}", p)
        self.done[rid] = r
        return r

    def finish(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def do_val(plan, out, seed, code):
    sel_p = os.path.join(out, str(seed), "selection.json")
    if valid(sel_p, plan, code):
        return "reused"
    R = Runner(plan, out, seed, "val", None, code)
    bound, selections = {}, []

    def bounds(mem, D):
        if mem not in bound:
            bound[mem] = R.world.bounds(mem, plan["deadlines"])
        return dict(cost=bound[mem]["cost"], viol=bound[mem]["viol"][float(D)])

    for D in plan["deadlines"]:
        cD = R.cfg.with_(deadline=float(D))
        for name, fam in plan["families"].items():
            base = fam.get("runs_as", name)                      # MemAdapt-q90 runs as QuantProv-q90 at its own size
            prism = base.startswith("PRISM")
            mems = [None] if prism else [runs.memadapt_size(cD)] if name == "MemAdapt-q90" else fam.get("memories", plan["memories"])

            def ev(mem, p, base=base, D=D, fam=fam):
                r, _ = R.run(dict(family=base, param=p, mem=mem, deadline=D if runs.FAMILIES[base][2] else None,
                                  prism=fam.get("prism", {}), tag=fam.get("tag")))
                return dict(cost=r["cost_ext"][plan["cost_level"]] if plan["cost_level"] else r["cost"],
                            viol=r["outcome"][f"{D:g}"]["violating_window_rate"], run=r["run"])
            b = None if prism or name == "MemAdapt-q90" else (lambda mem, D=D: bounds(mem, D))
            selections.append(dict(tune(name, fam, mems, plan["target"], ev, b), deadline=D, runs_as=base))
    st = stamp(plan, code)
    write_npz(os.path.join(out, str(seed), "val.npz"), {f"{rid}|{k}": v for rid, (_, arr) in R.done.items() for k, v in arr.items() if k in ("P", "mem")})
    write_json(os.path.join(out, str(seed), "val.json"), dict(stamp=st, seed=seed, week="val", records=int(R.world.dr.n),
                                                              runs=[r for r, _ in R.done.values()]))
    write_json(sel_p, dict(stamp=st, seed=seed, selections=selections))
    R.finish()
    return f"{len(R.done)} runs"


def test_specs(plan, sel, cfg):
    """(spec, roles, detail) for one test week: selected settings, references, frontier grid. Duplicates are merged."""
    out = {}

    def add(spec, role, detail=False):
        rid = runs.run_id(spec)
        s, roles, d = out.get(rid, (spec, [], False))
        out[rid] = (s, roles + [role], d or detail)

    for s in sel["selections"]:
        fam = plan["families"][s["family"]]
        base = s["runs_as"]
        add(dict(family=base, param=s["param"], mem=s["mem"], deadline=s["deadline"] if runs.FAMILIES[base][2] else None,
                 prism=fam.get("prism", {}), tag=fam.get("tag")),
            f"selected|{s['family']}|{s['deadline']:g}", s["family"] in plan.get("detail", ()))
    for r in plan.get("references", ()):
        for D in (plan["deadlines"] if runs.FAMILIES[r["family"]][2] else [None]):
            add(dict(family=r["family"], param=r.get("param"), mem=r.get("mem"), deadline=D, prism=r.get("prism", {}), tag=r.get("tag")),
                f"reference|{r['name']}")
    for fr in plan.get("frontier", ()):
        for D in (plan["deadlines"] if runs.FAMILIES[fr["family"]][2] else [None]):
            for p in fr["params"]:
                add(dict(family=fr["family"], param=p, mem=fr.get("mem"), deadline=D, prism=fr.get("prism", {}), tag=fr.get("tag")), "frontier")
    return list(out.values())


def do_test(plan, out, seed, sc, code):
    p = os.path.join(out, str(seed), f"test_{sc}.json")
    if valid(p, plan, code):
        return "reused"
    sel_p = os.path.join(out, str(seed), "selection.json")
    if not valid(sel_p, plan, code):
        raise RuntimeError(f"seed {seed}: no valid selection; run the val stage first")
    sel = json.load(open(sel_p, encoding="utf-8"))
    R = Runner(plan, out, seed, "test", sc, code)
    specs = sorted(test_specs(plan, sel, R.cfg), key=lambda x: x[0]["family"] == "PRISM+screen")   # published PRISM first
    rows, arrays = [], {}
    for spec, roles, detail in specs:
        row, arr = R.run(spec, detail)
        rows.append(dict(row, roles=roles))
        keep = arr if detail or any(r.startswith("selected") for r in roles) else {k: arr[k] for k in arr if k.startswith("att_")}
        arrays.update({f"{row['run']}|{k}": v for k, v in keep.items()})
    w, win = R.world, R.cfg.window_min
    vol = w.dr.counts.reshape(-1, win).sum(1)
    bounds = {str(m): w.bounds(m, plan["deadlines"]) for m in R.cfg.mem_options}
    write_npz(p[:-5] + ".npz", arrays)
    write_json(p, dict(stamp=stamp(plan, code), seed=seed, week="test", scenario=sc, records=int(w.dr.n), smallest_window=int(vol.min()),
                       empty_windows=int(np.sum(vol == 0)), windows_below_100_records=int(np.sum(vol < 100)),
                       size_bounds={m: dict(cost=b["cost"], viol={f"{d:g}": v for d, v in b["viol"].items()}) for m, b in bounds.items()}, runs=rows))
    R.finish()
    return f"{len(rows)} runs"


def _job(kind, plan, out, seed, sc, code):
    t = time.time()
    r = {"forecast": lambda: do_forecast(plan, out, seed, code), "val": lambda: do_val(plan, out, seed, code),
         "test": lambda: do_test(plan, out, seed, sc, code)}[kind]()
    return kind, seed, sc, r, round(time.time() - t, 1)


def keep_awake(on):
    if os.name == "nt":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))


def seeds_of(s):
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def run(plan_path, out, opts):
    plan = load_plan(plan_path)
    seeds = seeds_of(opts["seeds"]) if "seeds" in opts else plan["seeds"]
    if plan.get("reserved") and set(seeds) & set(plan["reserved"]) and opts.get("confirm") != plan["sha256"]:
        raise SystemExit("these seeds are reserved for the frozen protocol; pass --confirm=<plan sha256>")
    os.makedirs(out, exist_ok=True)
    if "forecasts" in opts:                                       # where, not what: the plan's hash does not change
        plan["forecast_dir"] = opts["forecasts"]
    env = dict(environment(), plan=plan["name"], plan_sha256=plan["sha256"], seeds=seeds, argv=sys.argv[1:],
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if env["dirty"] and opts.get("allow_dirty") != "yes":
        raise SystemExit("code files differ from the commit:\n" + env["dirty"])
    write_json(os.path.join(out, f"environment_{int(time.time())}.json"), env)
    write_json(os.path.join(out, "plan.json"), {k: v for k, v in plan.items() if k not in ("sha256", "forecast_dir")})
    code = env["code"]["sha256"]
    workers = int(opts.get("workers", 4))
    stages = opts.get("stages", "forecast,val,test").split(",")
    logf = open(os.path.join(out, "run.log"), "a", encoding="utf-8", newline="\n")

    def log(m):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {m}"
        logf.write(line + "\n")
        logf.flush()
        print(line, flush=True)

    log(f"start {plan['name']} plan {plan['sha256'][:12]} code {code[:12]} commit {env['commit'][:10]} seeds {len(seeds)} "
        f"stages {stages} workers {workers}")
    keep_awake(True)
    failed, man = [], {}
    for stage in stages:
        jobs = [(stage, s, None) for s in seeds] if stage != "test" else [(stage, s, sc) for s in seeds for sc in plan["scenarios"]]
        with ProcessPoolExecutor(max_workers=workers, max_tasks_per_child=4) as ex:
            futs = {ex.submit(_job, k, plan, out, s, sc, code): (k, s, sc) for k, s, sc in jobs}
            for f in as_completed(futs):
                k, s, sc = futs[f]
                try:
                    _, _, _, r, sec = f.result()
                    if stage == "forecast":
                        man[str(s)] = r["sha256"]
                        r = r["sha256"][:12]
                    log(f"{k} {s} {sc or ''} {r} {sec} s")
                except Exception:
                    failed.append(dict(stage=k, seed=s, scenario=sc, error=traceback.format_exc()))
                    log(f"FAILED {k} {s} {sc or ''}: {traceback.format_exc().splitlines()[-1]}")
        if stage == "forecast":
            p = os.path.join(out, "forecast_manifest.json")
            old = json.load(open(p)) if os.path.exists(p) else {}
            bad = [s for s in man if s in old and old[s] != man[s]]
            if bad:
                raise SystemExit(f"stored forecasts changed for seeds {bad}")
            write_json(p, dict(old, **man))
        if failed:
            break
    keep_awake(False)
    write_json(os.path.join(out, "failures.json"), failed)
    log(f"end: {len(failed)} failures")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "run":
        raise SystemExit(__doc__)
    sys.exit(run(sys.argv[2], sys.argv[3], dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--"))))
