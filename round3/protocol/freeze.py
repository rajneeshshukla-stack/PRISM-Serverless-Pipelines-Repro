#!/usr/bin/env python3
"""Freeze gates and manifest for PROTOCOL_v3.

  python round3/protocol/freeze.py check <runs dir> [...]     # before the commit that is tagged; every gate must pass
  python round3/protocol/freeze.py manifest <out.json>         # after tagging: commit, tag, hashes, UTC time
  python round3/protocol/freeze.py verify <manifest.json>      # later: are the frozen files still the frozen files?
Hashes are taken over LF-normalised bytes, so they do not depend on the checkout's line endings."""
import glob
import hashlib
import json
import os
import re
import sys
import time

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from prism_r3 import REPO, driver, engine, runs  # noqa: E402

TAG = "protocol-v3-frozen"
PLANS = ["round3/plans/confirmatory_B.json", "round3/plans/confirmatory_A.json"]
FROZEN = ["round3/protocol/PROTOCOL_v3.md", "round3/protocol/seeds_v3.json", "round3/protocol/environment_lock_windows.txt", "round3/plans/make_plans.py",
          "round3/analysis/confirmatory.py", "round3/analysis/diagnostics.py", "round3/analysis/platform_check.py", "round3/analysis/configuration_contrast.py",
          "round3/analysis/precision.py", "round3/protocol/precision_from_development_traces.csv", "round3/protocol/freeze.py", "round3/tests/test_tuning.py",
          "round3/native/build.py"] + PLANS
MASTER = 20261209
USED = {7} | set(range(101, 166)) | set(range(201, 206)) | set(range(301, 311))     # every seed used in Rounds 1 and 2


def seeds_for(n):
    return [int(x) for x in np.random.SeedSequence(MASTER).generate_state(n, np.uint32)]


def check(run_dirs):
    ok, txt = [], open(os.path.join(REPO, FROZEN[0]), encoding="utf-8").read()
    gate = lambda name, cond, note="": ok.append((bool(cond), name, note))  # noqa: E731
    S = json.load(open(os.path.join(REPO, "round3/protocol/seeds_v3.json")))
    seeds = S["seeds"]
    P = [driver.load_plan(os.path.join(REPO, p)) for p in PLANS]
    gate("protocol has no open placeholder", not re.search(r"\{[A-Z]+\}|TODO|TBD", txt))
    gate("seed list follows from the declared master seed", S["master_seed"] == MASTER and seeds == seeds_for(len(seeds)))
    gate("at least 25 distinct new seeds", len(set(seeds)) == len(seeds) >= 25 and not set(seeds) & USED, f"{len(seeds)} seeds")
    gate("protocol text names the number of traces", f"{len(seeds)} new synthetic traces" in txt)
    gate("the primary plan uses exactly these seeds, the contrast the first 25; both reserve all", P[0]["seeds"] == seeds and P[1]["seeds"] == seeds[:25] and all(p["reserved"] == seeds for p in P))
    gate("otherwise the two plans differ in configuration, frontier, references and detail only", {k for k in set(P[0]) | set(P[1]) if P[0].get(k) != P[1].get(k)}
         <= {"name", "configuration", "frontier", "references", "detail", "sha256", "role", "seeds"})
    used = [d for r in run_dirs for d in glob.glob(os.path.join(r, "**", "*"), recursive=True) if re.search(r"(?:trace_|[\\/])(%s)(?:\.npz|[\\/]|$)" % "|".join(map(str, seeds)), d)]
    gate("no output of any reserved seed exists", not used, f"searched {len(run_dirs)} run folders")
    cfg = driver.plan_cfg(P[0])
    gate("Configuration B constants are those of the text", (cfg.exec_common_frac, cfg.init_mean_1024, cfg.init_max_s, cfg.init_scaling, cfg.exec_scaling, cfg.exec_shape) ==
         (0.998, 6.0, 10.0, "constant", "measured", 0.30))
    gate("Configuration A is the published default", driver.plan_cfg(P[1]).to_dict() == runs.make_cfg().to_dict())
    gate("split: fit 11 days, warm the offset on 3; portable clock features", P[0]["split"] == dict(forecast_train_days=11, conformal_warmup_days=3, clock_decimals=12))
    gate("deadlines, target and cost level", (P[0]["deadlines"], P[0]["target"], P[0]["cost_level"]) == ([14.5, 12.0], 0.02, "central"))
    gate("every primary comparator is tuned", {"PRISM", "QuantProv-q90", "Reactive", "MemAdapt-q90"} <= set(P[0]["families"]))
    gate("code files are committed", not driver.git("status", "--porcelain", "--", *driver.CODE_FILES, *FROZEN), "git status of code, plans, protocol, analysis")
    gate("deviation log is empty", "No deviations." in open(os.path.join(REPO, "round3/protocol/DEVIATIONS_v3.md"), encoding="utf-8").read())
    for c, n, note in ok:
        print("PASS" if c else "FAIL", n, f"({note})" if note else "")
    return 0 if all(c for c, _, _ in ok) else 1


def manifest(out):
    tag_commit = driver.git("rev-list", "-n", "1", TAG)
    head = driver.git("rev-parse", "HEAD")
    if not tag_commit or tag_commit != head:
        raise SystemExit(f"tag {TAG} is missing or not at HEAD")
    if driver.git("status", "--porcelain"):
        raise SystemExit("the working tree is not clean")
    m = dict(protocol="PROTOCOL_v3", tag=TAG, commit=head, commit_time=driver.git("log", "-1", "--format=%cI"), tag_object=driver.git("rev-parse", TAG),
             recorded_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), hash_rule="SHA-256 of the file with CRLF normalised to LF",
             files={f: driver.lf_sha(f) for f in sorted(FROZEN)}, code=driver.code_identity())
    blob = json.dumps(m, indent=1, sort_keys=True)
    open(out, "w", newline="\n").write(blob + "\n")
    print(head, hashlib.sha256((blob + "\n").encode()).hexdigest())


def verify(path):
    m = json.load(open(path))
    bad = [f for f, h in {**m["files"], **m["code"]["files"]}.items() if driver.lf_sha(f) != h]
    t = driver.git("rev-list", "-n", "1", TAG)
    print("tag at frozen commit:", t == m["commit"], "| files changed since the freeze:", bad or "none", "| engine binary unchanged:",
          runs.file_sha(engine.lib_path()) == m["code"]["engine_binary_sha256"])
    return 0 if not bad and t == m["commit"] else 1


if __name__ == "__main__":
    sys.exit({"check": lambda: check(sys.argv[2:]), "manifest": lambda: manifest(sys.argv[2]), "verify": lambda: verify(sys.argv[2])}[sys.argv[1]]())
