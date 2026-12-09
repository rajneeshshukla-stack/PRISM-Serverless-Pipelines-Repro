#!/usr/bin/env python3
"""Run a Round-3 plan: forecasts, validation tuning, test weeks. Resumable, one file per trace-week.

  python round3/prism_r3/driver.py run <plan.json> <out> --seeds=101-105 [--workers=4] [--stages=forecast,val,test]

A plan (JSON) fixes the execution configuration, split, deadlines, families, grids, ladders and the settings run on the
test weeks; its SHA-256 and the code identity are written into every output, and a stored world is reused only if both
match. Stages:
  forecast  train the forecasters of each trace and store arrivals and forecasts (forecasts/trace_<seed>.npz)
  val       every family's grid on the validation week, with expansion; writes <seed>/val.json and <seed>/selection.json
  test      the selected settings, the plan's reference settings and its frontier grid on each test week
The test stage reads selection.json and nothing else from earlier stages; the val stage never reads a test week.
If the plan names reserved seeds, the driver refuses to touch them without --confirm=<plan sha256>."""
import hashlib
import json
import os
import platform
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
from prism_r3 import REPO, engine, runs  # noqa: E402
from prism_r3.tuning import tune  # noqa: E402

CODE_FILES = ["round3/prism_r3/" + f for f in ("engine.py", "policies.py", "billing.py", "runs.py", "tuning.py", "driver.py")] \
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
    return runs.make_cfg(over)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def write_npz(path, arrays):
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
        runs.TraceData.build(seed, split, tuple(plan["scenarios"]), wp, plan.get("overrides", {}).get("lag_min", 2)).save(p)
    return dict(seed=seed, file=p, sha256=runs.file_sha(p))


def do_val(plan, out, seed, code):
    sel_p = os.path.join(out, str(seed), "selection.json")
    if valid(sel_p, plan, code):
        return "reused"
    trace = runs.TraceData.load(trace_file(plan, out, seed))
    cfg = plan_cfg(plan)
    world = trace.world(cfg, "val", None)
    done, arrays = {}, {}

    def run(spec):
        rid = runs.run_id(spec)
        if rid not in done:
            row, arr = runs.execute(trace, cfg, world, "val", None, spec, plan["deadlines"])
            done[rid] = row
            arrays.update({f"{rid}|{k}": v for k, v in arr.items() if k in ("P", "mem")})
        return done[rid]

    selections = []
    for D in plan["deadlines"]:
        cD = cfg.with_(deadline=float(D))
        for name, fam in plan["families"].items():
            reads = runs.FAMILIES[name][2]
            base = fam.get("runs_as", name)                      # MemAdapt-q90 runs as QuantProv-q90 at its own size
            mems = [None] if base.startswith("PRISM") else \
                [runs.memadapt_size(cD)] if name == "MemAdapt-q90" else fam.get("memories", plan["memories"])

            def ev(mem, p, base=base, D=D, reads=reads):
                r = run(dict(family=base, param=p, mem=mem, deadline=D if runs.FAMILIES[base][2] else None,
                             prism=fam.get("prism", {}), tag=fam.get("tag")))
                return dict(cost=r["cost_ext"][plan["cost_level"]] if plan["cost_level"] else r["cost"],
                            viol=r["outcome"][f"{D:g}"]["violating_window_rate"], run=r["run"])
            selections.append(dict(tune(name, fam, mems, plan["target"], ev), deadline=D, runs_as=base))
    st = stamp(plan, code)
    write_npz(os.path.join(out, str(seed), "val.npz"), arrays)
    write_json(os.path.join(out, str(seed), "val.json"), dict(stamp=st, seed=seed, week="val", records=int(world.dr.n),
                                                              runs=list(done.values())))
    write_json(sel_p, dict(stamp=st, seed=seed, selections=selections))
    return f"{len(done)} runs"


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
        if r.get("from_validation"):                             # best setting of a family at one fixed size
            fam = plan["families"][r["family"]]
            from prism_r3.tuning import select
            for D in plan["deadlines"]:
                rows = [q for s in sel["selections"] if s["family"] == r["family"] and s["deadline"] == D
                        for q in s["grid_rows"] if q["mem"] == r["mem"]]
                b = select(rows, plan["target"], fam["conservative"])
                add(dict(family=r["family"], param=b["param"], mem=r["mem"], deadline=None), f"reference|{r['name']}|{D:g}")
        else:
            for D in (plan["deadlines"] if runs.FAMILIES[r["family"]][2] else [None]):
                add(dict(family=r["family"], param=r.get("param"), mem=r.get("mem"), deadline=D), f"reference|{r['name']}")
    for fr in plan.get("frontier", ()):
        for D in (plan["deadlines"] if runs.FAMILIES[fr["family"]][2] else [None]):
            for p in fr["params"]:
                add(dict(family=fr["family"], param=p, mem=fr.get("mem"), deadline=D), "frontier")
    return list(out.values())


def do_test(plan, out, seed, sc, code):
    p = os.path.join(out, str(seed), f"test_{sc}.json")
    if valid(p, plan, code):
        return "reused"
    sel_p = os.path.join(out, str(seed), "selection.json")
    if not valid(sel_p, plan, code):
        raise RuntimeError(f"seed {seed}: no valid selection; run the val stage first")
    sel = json.load(open(sel_p, encoding="utf-8"))
    trace = runs.TraceData.load(trace_file(plan, out, seed))
    cfg = plan_cfg(plan)
    world = trace.world(cfg, "test", sc)
    rows, arrays = [], {}
    for spec, roles, detail in test_specs(plan, sel, cfg):
        row, arr = runs.execute(trace, cfg, world, "test", sc, spec, plan["deadlines"], detail=detail)
        rows.append(dict(row, roles=roles))
        keep = arr if detail or any(r.startswith("selected") for r in roles) else {k: arr[k] for k in arr if k.startswith("att_")}
        arrays.update({f"{row['run']}|{k}": v for k, v in keep.items()})
    write_npz(p[:-5] + ".npz", arrays)
    write_json(p, dict(stamp=stamp(plan, code), seed=seed, week="test", scenario=sc, records=int(world.dr.n),
                       counts_min_per_window=int(world.dr.counts.reshape(-1, cfg.window_min).sum(1).min()),
                       empty_windows=int(np.sum(world.dr.counts.reshape(-1, cfg.window_min).sum(1) == 0)), runs=rows))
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
    env = dict(environment(), plan=plan["name"], plan_sha256=plan["sha256"], seeds=seeds, argv=sys.argv[1:],
               started_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if env["dirty"] and opts.get("allow_dirty") != "yes":
        raise SystemExit("code files differ from the commit:\n" + env["dirty"])
    write_json(os.path.join(out, f"environment_{int(time.time())}.json"), env)
    write_json(os.path.join(out, "plan.json"), {k: v for k, v in plan.items() if k != "sha256"})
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
