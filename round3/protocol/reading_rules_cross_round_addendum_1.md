# Addendum 1 to the reading rules of the cross-round phase (2026-12-11, before any R3X-T01 or R3X-T02 table exists)

Committed on round3-cross-round-regression before any table of the lag or truncation sweep was computed: at this commit `analyses/SWEEP` does not
exist, no output of dev_B_lag_05, dev_B_lag_10 or dev_B_untruncated has been summarised, and no outcome value of them (cost, violating windows,
selections, forecasts, offsets) has been read; the run logs read so far report run counts and durations only. Reason: the independent audit of the
phase (pass 1, findings XA-04 and XA-08) found that rules L1-L8 leave out parts of two Round-1 requests that the phase says E1 answers, and that the
mechanical readings (0abdf20) evaluate rule L6 over both deadlines at once, whereas rule (3) of the R3-T16 reading, to which L6 refers, is evaluated
per deadline. The rules L1-L8 and T0-T4 stand; this addendum adds L9-L11 and states how L6 is evaluated.

## L6, evaluated per deadline

(L6') As rule (3) of the R3-T16 reading (startup_reading.py: "operating region at <D> s"): for each deadline separately, the value region is the set
of lags at which PRISM's cost interval lies below 0 against each tuned family (QuantProv-q90, MemAdapt-q90, Reactive) at comparable compliance (L1).
ER-608's conclusion changes if the region is not empty at either deadline. The region over both deadlines together is reported as well, as a
description only.

## New rules

(L9) Calibration offset by lag (Round-1 R1.3(b): [reviewer text removed]). For each lag, the mean
of the online conformal offset `s` over the 2016 epochs of each of the four test weeks of a trace (forecast files, arrays `fc|<scenario>|test|s`),
then over the five traces (95% t interval); one forecaster per plan, so the value does not depend on the deadline. Paired over traces: the
difference at 5 and at 10 min from 2 min. Reading: *more conservative at longer lags* if the paired interval at 10 min lies above 0; *less
conservative* if it lies below 0; *no change shown* otherwise. The Round-2 figures (factors 1.48, 1.56, 1.66 at 2, 5, 10 min; Table S30 note) came
from the fast simulator under Configuration A with the offset started cold; the Round-3 split warms the offset (days 11-13), so the levels are not
comparable across rounds, only the direction is. The texts that state the Round-2 figures (Section S26, Table S30 note) give the Configuration B
direction and values beside them. Table R3X-T01o, recomputed by separate code (verify_offset_by_lag.py) before it is read.

(L10) Memory by lag (Round-1 R5.M2, RQ4). For each lag and deadline, from the verified R3X-T01 means table: PRISM's share of epochs at 2048 MB or
more, and the memory sizes selected by MemAdapt-q90 and QuantProv-q90 on each trace. Reading: *RQ4 unchanged at a lag* if PRISM's share differs from
the 2-min share by at most 1 point and both quantile rules select the same sizes as at 2 min on every trace; *changed* otherwise, with the values.

(L11) Cost at matched compliance by lag (Round-1 R5.M2, RQ3). The development plans run no frontier (only the selected settings and two on-demand
references), so a matched-compliance cost cannot be computed from them. The texts say that the lag was not evaluated at matched compliance under
Configuration B; the selected-setting comparisons with their compliance classes (L1, L2, L6') are reported instead. Nothing is computed for L11.

## Records

PC-07 of the commitment audit is restated to name the offset claim. The readings script applies L6', L9 and L10 mechanically.
