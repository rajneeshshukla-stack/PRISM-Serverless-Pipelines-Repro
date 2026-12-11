# Planting scripts of the verifiers' self-tests

Before each independent check of a table as written, its verifier was run on a copy of the table with errors planted in it, and had to find them; the
logs of both runs are in `round3/results/logs`. These scripts planted the errors for the development studies of cycle 3 (byte-identical copies of the
working folder's scripts). Each takes the folder of copied tables as an argument, prints where and what kind of change it makes, never the values, and
never touches `round3/results`.

| Script | Tables | Verifier | Log |
|---|---|---|---|
| plant_t16.py | R3-T16 | verify_sweep.py | R3-T16_verify_sweep.log |
| plant_t16a.py | R3-T16A | verify_sweep.py | R3-T16A_verify_sweep.log |
| plant_t21a.py | R3-T21A | verify_sweep.py | R3-T21A_verify_sweep.log |
| plant_t18a.py, plant_t18a_v2.py | R3-T18A a-d (first and second self-test) | verify_recalibration.py | R3-T18A_verify_recalibration.log |
| plant_t19a.py | R3-T19A a-b | verify_bursts.py | R3-T19A_verify_bursts.log |
| plant_t27b.py | R3-T27b | verify_regime_table.py | R3-T27b_verify_regime_table.log |
| plant_t03f.py | R3-T03f | verify_s31_smoothing_pairs.py | R3-T03f_verify_smoothing_pairs.log |

The verifier of the proposed graphical abstract (`round3/analysis/verify_graphical_abstract.py --selftest`) plants its sixteen errors itself; the
verifiers of cycles 1 and 2 record their planted errors in their logs.
