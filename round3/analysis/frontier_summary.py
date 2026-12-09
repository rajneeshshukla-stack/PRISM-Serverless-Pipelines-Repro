"""Post hoc descriptive summary of PRISM's prespecified frontier and selected runs in a held-out run folder (not part of the PROTOCOL_v3 analyses;
written after the held-out results were known, it changes no decision). Per family, deadline and risk budget, over all test weeks: the share of epochs at
1024 MB, infeasible epochs by cause as logged by the controller (latency-limited: no size meets the budget when warm; concurrency-limited: no level of the
capacity grid suffices), epochs in which the risk budget did not bind (the chosen level is the unconstrained cost minimum at its size), epochs raised by
scale-in smoothing, record attainment and the violating-window rate.
  python frontier_summary.py <run dir> <tables dir> [--prefix=R3-D2]"""
import glob, json, os, sys

import pandas as pd

FIELDS = ("infeasible_share", "latency_limited_share", "concurrency_limited_share", "budget_not_binding_share", "smoothing_raised_share")


def rows(run):
    out = []
    for p in sorted(glob.glob(os.path.join(run, "*", "test_*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for r in d["runs"]:
            if r["family"] not in ("PRISM", "PRISM+screen") or "prism" not in r:
                continue
            D = r["run"].split("|")[-1][1:]
            o = r["outcome"][D]
            out.append(dict(seed=d["seed"], scenario=d["scenario"], family=r["family"], deadline_s=float(D), eps=r["param"], roles=" ".join(sorted(r.get("roles", []))),
                            mem_1024_share=r["mem_share"].get("1024", 0.0), record_attainment=o["record_attainment"], violating_window_rate=o["violating_window_rate"],
                            cost_central=r["cost_ext"]["central"], **{f: r["prism"][f] for f in FIELDS}))
    return pd.DataFrame(out)


def summary(df):
    g = df.groupby(["family", "deadline_s", "eps", "roles"])
    s = g.agg(weeks=("seed", "size"), traces=("seed", "nunique"), mem_1024_pct=("mem_1024_share", "mean"), mem_1024_min_week_pct=("mem_1024_share", "min"),
              infeasible_pct=("infeasible_share", "mean"), latency_limited_pct=("latency_limited_share", "mean"), concurrency_limited_pct=("concurrency_limited_share", "mean"),
              budget_binding_pct=("budget_not_binding_share", lambda x: 1 - x.mean()), smoothing_raised_pct=("smoothing_raised_share", "mean"),
              record_attainment_pct=("record_attainment", "mean"), violating_windows_pct=("violating_window_rate", "mean"), cost_central=("cost_central", "mean")).reset_index()
    for c in [c for c in s.columns if c.endswith("_pct")]:
        s[c] = 100 * s[c]
    return s


if __name__ == "__main__":
    run, out = sys.argv[1:3]
    prefix = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--")).get("prefix", "R3-D2")
    s = summary(rows(run))
    p = os.path.join(out, f"{prefix}_prism_frontier_summary.csv")
    s.to_csv(p, index=False, float_format="%.6g", lineterminator="\n")
    print(len(s), "rows ->", p)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(s.round(3).to_string(index=False))
