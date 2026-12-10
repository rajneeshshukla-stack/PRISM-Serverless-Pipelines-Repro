#!/usr/bin/env python3
"""Consolidated table of experiments (R2-Min-21, R2-Min-22, R4-Q3, R2-Maj-20): one row per experiment of the submitted paper and supplement,
then the Round-3 experiments, all with one label vocabulary.
  evaluator      event level, closed loop | event level, open loop (stored schedules) | fast simulator | AWS | none (offline)
  configuration  A: assumed constants, independent stage times | B: correlated stage times, measured memory scaling, declared start-up of 6 s
                 truncated at 10 s | A*: the first submission's code
  status         prespecified | development | exploratory | post hoc | platform measurement
Development: traces 101-105, used while the method or a design was chosen. Exploratory: not part of a plan fixed in advance. Post hoc: added after the
results it extends were known.    python evidence_map.py <out dir>"""
import os
import sys

import pandas as pd

ELC, ELO, FAST, AWS, OFF = "event level, closed loop", "event level, open loop (stored schedules)", "fast simulator", "AWS", "none (offline)"
SYN, DEV5 = "synthetic", "5 development traces"
R = []


def add(loc, what, ev, wl, cfg, tun, n, status, use):
    R.append(dict(location=loc, experiment=what, evaluator=ev, workload=wl, configuration=cfg, tuning=tun, sample=n, evidence_status=status, what_rests_on_it=use))


VAL, VALX = "validation week, common rule", "validation week, common rule with grid expansion"
add("VI-A; Table III; Fig. S6; S13; S30", "C1, C2, C3: PRISM against QuantProv-q90, Reactive, MemAdapt-q90", ELC, SYN + ", 4 scenarios (C3: stationary)", "A", VALX + "; offset cold-started",
    "25 held-out traces (106-130)", "prespecified", "Configuration A comparisons; historical once Configuration B is the primary evaluation")
add("VI-B; Table S23; Fig. S2", "Forecast accuracy and coverage", "none (forecasts only)", SYN + ", 4 scenarios", "independent of it", "none", DEV5, "development", "recalibrated q0.99 covers 98.6-98.9%")
add("VI-C; Table S2; Fig. S3", "Tuning and validation frontiers", FAST, SYN, "A", VAL, DEV5, "development", "selected settings of Table IV")
add("VI-D; Tables IV, S3, S4, S13(a), S24; Fig. S4", "Test weeks of nine families", FAST, SYN + ", 4 scenarios", "A", VAL + "; offset cold-started", DEV5 + ", 20 weeks", "exploratory",
    "robustness comes from calibration and smoothing; absolute rates are optimistic")
add("VI-E; S3; Table S6", "Settings fixed or retuned with test-week knowledge", FAST, SYN + ", 4 scenarios", "A", "test-week knowledge (diagnostic)", DEV5, "post hoc", "no reliability ranking of families")
add("VI-F; Table S25; Fig. S8", "Cost at matched compliance", FAST, SYN + ", 4 scenarios", "A", "frontier of the grids", DEV5, "post hoc", "no cost advantage over QuantProv-q90 or smoothed headroom")
add("VI-G; Table VI", "No recalibration; oracle peak", FAST, SYN + ", 4 scenarios", "A", "ε kept, not retuned", DEV5, "exploratory", "recalibration lowers violations at higher cost (different operating points)")
add("VI-H; Tables S5, S14, S26, S13(b); S11, S22", "Memory regimes, caps, fixed larger sizes", FAST, SYN + ", stationary", "A, other deadlines and α", "fixed ε; best case on the test week", "2 traces (caps: 5)", "exploratory; fixed sizes post hoc",
    "a larger size chosen once is as good and cheaper")
add("VI-I; Tables V, S7; Fig. S5; S4", "The same schedules in both simulators; overflow models", ELO + " and " + FAST, SYN + ", 4 scenarios", "A", "as Table IV", "3 traces, 12 weeks per policy", "post hoc", "2.0-7.0 times as many violating windows at event level")
add("VI-J; Table S27; S23", "Retuning under the event-level simulator", ELO, SYN + ", 4 scenarios", "A", "event-level validation, reduced grids", DEV5 + ", 20 weeks", "post hoc", "cost orderings survive; the compliance ordering does not")
add("VI-K; Table S28; S24, S30", "Huawei Private 2023 arrivals", FAST, "real arrivals (5 functions), simulated execution", "A", VAL + "; widened grids post hoc", "5 traces", "post hoc", "no cost advantage over forecast-driven rules on real arrivals")
add("S24", "Huawei Public Cloud 2025 arrivals, less structured", FAST, "real arrivals (10 series), simulated execution", "A", VAL, "10 traces", "post hoc", "no predictive cost advantage on irregular traffic")
add("VI-L; Table VII; S14; Table S16", "Execution and initialisation by memory size", AWS, "one 3,000-word document", "measurement", "none", "20,992 invocations, one day", "platform measurement", "memory-scaling factors of Configuration B; platform initialisation of 114-116 ms")
add("VI-L; Table VII; Tables S17, S18; [R3-T01, R3-T02]", "Live replay: implementation and model check", AWS, "40 minutes of trace 101, thinned 60 times", "deployed pipeline", "ε = 0.02 fixed by the run plan", "323 records per arm, arms in sequence", "platform measurement", "the control path works; warm misses match the correlated-stage model")
add("VI-M; Tables VIII, S19; Fig. S7; S15, S29; [R3-T05, R3-T24, R3-T28]", "PRISM and MemAdapt-q90 in the second configuration", ELC, SYN + ", stationary", "B", VALX + "; offset cold-started", DEV5, "development", "1024 MB infeasible at 14.5 s; PRISM 18.6-19.2% costlier than MemAdapt-q90")
add("S5; Table S8", "Keep-alive and initialisation time", FAST, SYN + ", 2 scenarios", "A, varied", VAL + ", reduced grids", "2 traces", "exploratory", "with 3 s initialisation, on-demand execution meets the target")
add("S6", "Occupancy statistic instead of Erlang-B", FAST, SYN + ", 4 scenarios", "A", VAL, DEV5, "exploratory", "choice of the overflow model")
add("S7; Table S9", "Reference forecasters", FAST, SYN + ", 4 scenarios", "A", VAL, DEV5, "post hoc", "value of the learned forecaster")
add("S8; Table S10", "Feature-group ablations, shifted triggers", FAST, SYN + ", 5 scenarios", "A", "ε of the full model", DEV5, "exploratory", "trigger features hurt when spikes move")
add("S9; Tables S11, S12; [R3-T07]", "Fallback, smoothing, overhead, severity, κ", FAST + "; κ also " + ELC, SYN, "A", "as Table IV", DEV5, "exploratory", "operational diagnostics")
add("S12; Table S15", "Outcomes of the development protocol's hypotheses", FAST, SYN, "A", "as Table IV", DEV5, "development", "completeness")
add("S16; Table S20", "Windows against Linux", FAST, SYN, "A and A*", VAL, DEV5, "exploratory", "forecast-driven values depend on the platform")
add("S17; Table S21", "Warm-started offset; retuned ablation", FAST, SYN + ", 4 scenarios", "A", VAL + ", both starts", DEV5 + ", 20 weeks", "exploratory", "the cold start favours calibrated methods; ablation retuned")
add("S18; Table S22", "Execution time changes during a run", FAST, SYN + ", stationary", "A", "fixed", DEV5, "exploratory; 25% step post hoc", "dynamic memory failed at the planned shift")
add("S26; Tables S30, S31", "Activation lag; initialisation against memory", FAST, SYN, "A, varied", "lags: validation; initialisation: none", DEV5 + " (initialisation: 2)", "exploratory", "longer lags do not change the orderings")
add("S27; Table S32", "Activation lead bound", OFF, "stored schedules", "A", "as Table IV", DEV5, "exploratory", "billing uncertainty of 3.2-7.8%")
add("VIII", "Operator margin", ELO, SYN + ", 4 scenarios", "A*", "rule fixed before the test", "5 fresh traces (30 more for the second branch)", "exploratory", "not recommended for production")
S34 = [("All families retuned in closed loop", ELC, "A", "gets its own section: R3-T03a-e; violating windows under the unseen spike: R3-T04a; smoothed against unsmoothed headroom: R3-T03f (post hoc, cycle 3)"), ("Risk-budget mapping", FAST, "A", "row kept"), ("Shifted triggers, all families", FAST, "A", "row completed: R3-T04b"),
       ("Broader integer search", FAST, "A", "replaced by the exact search: R3-T09"), ("Published baselines (OptScaler, hybrid policy)", FAST, "A", "row kept"), ("Regime tests", FAST, "A", "feeds the regime table"),
       ("Calibration update rule", FAST, "A", "row kept"), ("Cold-hit floor", ELC, "A", "row kept; Configuration B added"), ("Library versions", FAST, "A", "row completed: R3-T04c"), ("Grid refinement", FAST, "A", "row kept"),
       ("Operator margin, leave one trace out", ELO, "A*", "row kept"), ("Initialisation trend on AWS", AWS, "measurement", "row kept"), ("Instantaneous initialisation", ELO, "A*", "row kept"), ("Billing rounding", OFF, "A", "superseded by the extended billing model")]
for n, ev, c, d in S34:
    add("Table S34", n, ev, "measurements" if ev == AWS else SYN, c, "see the row", "see the row", "platform measurement" if ev == AWS else "exploratory", d)
add("new VI-A; [R3-A, R3-A1]", "C1′, C2′, C3′ at 14.5 s and 12 s; PRISM+screen; frontiers; diagnostics", ELC, SYN + ", 4 scenarios", "B", VALX + "; memory tuned; offset warmed before validation", "40 new held-out traces (PROTOCOL_v3)", "prespecified", "primary evidence")
add("new VI-A; [R3-A0]", "The same traces and protocol under Configuration A", ELC, SYN + ", 4 scenarios", "A", "as above", "first 25 of the 40 held-out traces (PROTOCOL_v3)", "prespecified (secondary)", "what depends on the configuration")
add("new VI-B; [R3-D]", "Risk model against observed risk; fallback; Erlang-B by demand phase; violating windows; smoothing", ELC, SYN + ", 4 scenarios", "B", "PRISM's selected runs",
    "40 new held-out traces (PROTOCOL_v3)", "prespecified (secondary)", "accuracy of the chance constraint and of Erlang-B")
add("new VI-B; [R3-D2]", "PRISM's frontier runs: 1024 MB share and infeasible epochs by cause at every risk budget", ELC, SYN + ", 4 scenarios", "B", "fixed grid",
    "40 new held-out traces (PROTOCOL_v3)", "post hoc (prespecified runs)", "what the risk budget does outside the selected range")
add("S16; [R3-T26]", "Linux check of the held-out evaluation", ELC, SYN + ", 4 scenarios", "B", VALX + "; memory tuned; offset warmed before validation",
    "first 3 of the 40 held-out traces, from the seed", "prespecified", "platform independence of the held-out results")
add("new [R3-T17b]", "Tight deadlines; PRISM+screen where it differs from PRISM", ELC, SYN + ", 4 scenarios", "B", VALX, DEV5, "development", "what the feasibility screen changes")
add("new [R3-T17c]", "Cold-started offset as a separate scenario", ELC, SYN + ", 4 scenarios", "B", VALX + "; offset cold-started", DEV5, "development", "the effect of the cold start under Configuration B")
add("new [R3-T08, R3-T15]", "Stage correlation from 0 to 0.998", ELC + "; bounds offline", SYN + ", 4 scenarios", "B, correlation varied", "as above", DEV5, "development", "whether 1024 MB stays feasible as the correlation rises")
add("new [R3-T16, R3-T16A, R3-T06]", "Start-up time from 0.5 to 8 s", ELC, SYN + ", 4 scenarios", "B and A, start-up varied (A at 14.5 s)", "as above", DEV5, "development",
    "operating region of provisioned capacity under both configurations")
add("new [R3-T17]", "One ingredient of B at a time", ELC, SYN + ", 4 scenarios", "between A and B", "as above", DEV5, "development", "attribution of the differences between A and B")
add("new [R3-T18, R3-T18A]", "Recalibration on and off: frontiers; under A also at PRISM's selected budget", ELC, SYN + ", 4 scenarios", "B and A (A at 14.5 s)", "each variant tuned",
    DEV5, "development", "what recalibration contributes; the submitted ablation in closed loop")
add("new [R3-T19, R3-T19A]", "Unseen bursts by distance; other days; irregular bursts", ELC, SYN + ", burst workloads", "B and A (A at 14.5 s)", "as above", DEV5, "development",
    "adaptation against retained capacity; smoothing in closed loop")
add("new [R3-T21, R3-T21A]", "Huawei Private 2023 arrivals in closed loop", ELC, "real arrivals (5 functions), simulated execution", "B and A", "as above", "5 traces", "post hoc",
    "arrival-pattern handling")
add("new [R3-T09]", "One-parameter capacity family against the exact per-stage optimum", OFF, "sampled decision epochs", "B", "none", "about 240 epochs", "exploratory", "cost of the restricted search")
add("new [R3-T13]", "Static memory per stage against one shared size (the q0.9 rule with PRISM's smoothing; both deadlines; 81 assignments screened offline)", ELC,
    SYN + ", 4 scenarios", "B", VALX + ", each arm's multiplier", DEV5, "development", "scope of RQ4: sharing one size did not raise cost")
add("new [R3-T14]", "PRISM choosing memory hourly against holding one size, with modelled switching overheads of 0 to 10 minutes (14.5 s)", ELC, SYN + ", 4 scenarios",
    "A", "ε as selected on validation, and 0.005, 0.01, 0.02", DEV5, "development", "third conclusion: adaptation within a run did not pay; modelled switching cost (S14)")
add("new [R3-T11]", "Crossing of the four quantile forecasts", OFF, "forecasts of the development traces", "-", "none", DEV5, "development",
    "how often the separately fitted quantiles cross and what the cumulative maximum changes")
add("new [R3-T12]", "Tail above q0.99: stored decisions solved again, then the weeks rerun", OFF + "; " + ELC, SYN + ", 2 scenarios", "B", "PRISM's selected budgets", DEV5,
    "development", "whether the extrapolated tail changes decisions or results")
add("new VI-B; [R3-Ddev, R3-DdevA]", "Risk-model diagnostics on the development runs", ELC, SYN + ", 4 scenarios", "B and A", "PRISM's selected runs", DEV5, "development",
    "whether the held-out diagnostics repeat on the development traces and under Configuration A")
add("new [R3-T29]", "Floor of PRISM's cold-hit estimate at 0.001 instead of 0.1", ELC, SYN + ", 4 scenarios", "B", VALX, DEV5, "development",
    "where PRISM's premium over the quantile rule comes from")
add("S16; [R3-T25]", "Source of the Windows-Linux difference: two forecaster features and the trees they train", OFF, "forecaster inputs of the development traces", "-",
    "none", DEV5, "development", "platform independence of the new evaluation")
add("new [R3-T10]", "C1-C3 under the extended billing model", "post-processing of regenerated schedules", SYN, "A", "as Table III", "25 held-out traces (106-130)", "prespecified comparisons, historical reanalysis", "one cost model for A and B")

if __name__ == "__main__":
    D = pd.DataFrame(R)
    D.insert(0, "row", range(1, len(D) + 1))
    D.to_csv(os.path.join(sys.argv[1], "R3-T20_evidence_map.csv"), index=False, lineterminator="\n", encoding="utf-8")
    print(len(D), D.evidence_status.value_counts().to_dict())
    f = D[D.evaluator.str.startswith("fast")]
    f[["location", "experiment", "evidence_status", "what_rests_on_it"]].to_csv(os.path.join(sys.argv[1], "R3-T20b_fast_simulator_only.csv"), index=False, lineterminator="\n", encoding="utf-8")
    print(len(f), "experiments rest on the fast simulator only")
