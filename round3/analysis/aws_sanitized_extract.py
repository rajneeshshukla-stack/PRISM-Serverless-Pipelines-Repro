#!/usr/bin/env python3
"""Invocation-level AWS measurements without account data (R2-Maj-26, R2-Maj-04, R2-Min-02).

Reads the private raw folders of the live replay (25 Nov 2026) and the calibration campaign (22 Nov 2026) and writes CSV
files that contain only the whitelisted columns below: measurements, the experimental design, and ordinal labels. No ARN,
account ID, request or execution ID, function name, log group, nonce, host or absolute time is read into a row. Labels
(record, environment, visit, batch) are counters in order of appearance, so they cannot be mapped back.
Nothing here calls AWS. Verify the result with aws_sanitized_verify.py, which uses the CSV files only.
  python aws_sanitized_extract.py <replay run dir> <calibration run dir> <out dir>"""
import csv
import json
import os
import re
import sys


def jl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


class Label(dict):
    def __call__(self, *key):
        return self.setdefault(key, len(self) + 1)


def write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows(rows)
    text = open(path, encoding="utf-8").read()
    bad = [n for n, p in (("ARN", r"arn:"), ("12-digit number", r"(?<![\d.])\d{12}(?![\d.])"), ("UUID", r"[0-9a-f]{8}-[0-9a-f]{4}"),
                          ("access key", r"A[KS]IA[0-9A-Z]{8}"), ("email", r"@"), ("path", r"/aws/|https?:"),
                          ("long hex", r"[0-9a-f]{24}")) if re.search(p, text)]
    if bad:
        os.remove(path)
        raise SystemExit(f"{os.path.basename(path)}: refused, looks like {bad}")
    print(f"{os.path.basename(path)}: {len(rows)} rows")


def r(x, n):
    return "" if x is None else round(float(x), n)


def replay(run, out):
    rep = {x["request_id"]: x for x in jl(os.path.join(run, "cloudwatch_reports.jsonl"))}
    recs, stages = [], []
    plan = sorted((x["offset_s"], x["record_id"]) for x in jl(os.path.join(run, "records_plan.jsonl")))
    number = {rid: i + 1 for i, (_, rid) in enumerate(plan)}
    for arm, name in (("baseline_ondemand", "on-demand"), ("adapter_prism", "PRISM")):
        rows = sorted((x for x in jl(os.path.join(run, arm, "records.jsonl")) if x.get("type") == "record"),
                      key=lambda x: number[x["record_id"]])
        env, t0 = Label(), min(x["submit_wall_ns"] for x in rows)
        for x in rows:
            n = number[x["record_id"]]
            recs.append([name, n, r(x["offset_s"], 3), x["n_words"], r(x["late_dispatch_s"], 4), r(x["e2e_s"], 4), int(bool(x["met"])),
                         x["status"], (x.get("billing") or {}).get("billedDurationInMilliseconds", ""),
                         (x.get("billing") or {}).get("billedMemoryUsedInMB", ""), sum(bool(s["cold"]) for s in x["stages"])])
            for s in x["stages"]:
                q = rep.get(s["aws_request_id"], {})
                stages.append([name, n, s["stage"], s["memory_mb"], int(bool(s["cold"])), s["init_type"] or "",
                               env(s["stage"], s["env_id"]), r((s["start_wall_ns"] - t0) / 1e9, 4), r(s["handler_s"], 6),
                               q.get("duration_ms", ""), q.get("billed_duration_ms", ""), q.get("init_duration_ms") or "",
                               q.get("max_memory_used_mb", "")])
    write(os.path.join(out, "replay_records.csv"), ["arm", "record", "offset_s", "document_words", "dispatch_delay_s", "end_to_end_s",
          "met_14_5_s", "status", "workflow_billed_ms", "workflow_billed_mb", "cold_stages"], recs)
    write(os.path.join(out, "replay_stages.csv"), ["arm", "record", "stage", "memory_mb", "first_call_in_environment", "init_type",
          "environment", "start_s", "handler_s", "duration_ms", "billed_duration_ms", "init_duration_ms", "max_memory_mb"], stages)
    dec = []
    for x in jl(os.path.join(run, "adapter_prism", "decisions.jsonl")):
        if "epoch" in x or "k" in x:
            dec.append(x)
    return len(recs), len(stages), len(dec)


def memcal(run, out):
    split = json.load(open(os.path.join(run, "design.json"), encoding="utf-8"))["split"]
    inv = [x for x in jl(os.path.join(run, "records.jsonl")) if x.get("type") == "invocation"]
    inv.sort(key=lambda x: (x["block"], x["wall_start_ns"], x["slot"]))
    t0 = {b: min(x["wall_start_ns"] for x in inv if x["block"] == b) for b in {x["block"] for x in inv}}
    visit, batch, rows = Label(), Label(), []
    rep = {x["request_id"]: x for x in jl(os.path.join(run, "cloudwatch_reports.jsonl"))}
    for x in inv:
        q, p = rep.get(x["request_id"]) or x["report"] or {}, x["payload"] or {}
        rows.append([x["block"], visit(x["visit_id"]), split[x["visit_id"]], p.get("stage", ""), x["memory_mb"], x["batch_kind"],
                     batch(x["visit_id"], x["batch_id"]), x["slot"], int(bool(p.get("first_call"))), r((x["wall_start_ns"] - t0[x["block"]]) / 1e9, 3),
                     r(x["e2e_s"], 5), r(p.get("handler_s"), 6), q.get("duration_ms", ""), q.get("billed_duration_ms", ""),
                     q.get("init_duration_ms") or "", q.get("max_memory_used_mb", "")])
    write(os.path.join(out, "calibration_invocations.csv"), ["block", "visit", "split", "stage", "memory_mb", "batch_kind", "batch", "slot",
          "first_call_in_environment", "start_s", "client_s", "handler_s", "duration_ms", "billed_duration_ms", "init_duration_ms",
          "max_memory_mb"], rows)
    return len(rows)


if __name__ == "__main__":
    os.makedirs(sys.argv[3], exist_ok=True)
    print(replay(sys.argv[1], sys.argv[3]), memcal(sys.argv[2], sys.argv[3]))
