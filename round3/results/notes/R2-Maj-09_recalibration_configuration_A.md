# R2-Maj-09 — recalibration on and off, each tuned, under Configuration A (C2A, R3-T18A)

Written by 06_working/gen_texts_R3-T18A.py from the verified tables (every number computed, none typed), cycle 3. **Development evidence:** five
development traces (101-105), four scenarios, 14.5 s; estimates with 95% t intervals over traces; **no decisions**.

## Run, rules and checks
- Plan `dev_A_recalibration` (committed at 460e662; SHA-256 a9d5b8a9f80c, as in the rules file): PRISM and PRISM without recalibration (use_conformal
  False), each tuned by the same rule, test frontiers over budgets 0.001-0.08. Plan checks C2A: against sweeps/dev_A (frontier, references and deadlines
  declared) and against dev_B_recalibration (it differs only in the configuration and the deadline): 0 problems. Run 10:59-11:29Z, 20/20 test weeks,
  0 failures, no memory-guard event; raw outputs hashed (61 files).
- Rules committed before the run (a2f1816): C2 rules (1)-(3) at 14.5 s; (4) the texts follow both configurations; (5) the closed-loop check of the
  submitted claim, (5a) at PRISM's selected budget and (5b) on the tuned selections. Reading code: recalibration_reading.py (92ee11d) and
  recalibration_operating_points.py (f8bcc96), committed before the tables existed.
- Tables R3-T18A_a-d (recalibration_study.py, recalibration_operating_points.py) verified by verify_recalibration.py: 187 numbers and settings, 0
  differences. Its first self-test planted only three of five errors (the planting script found no value in [0.1, 1) points in table d and stopped); the
  second planted six, at least one per table, the small value in the frontier table: 6 found.

## Results by the rules (R3-T18A_reading.log)
- Rule (1), matched rates (recalibrated minus not): 1%: −1.44% [-6.06, 3.18]; 1.5%: −4.66% [-6.18, -3.14]; 2%: −5.47% [-7.17, -3.76]; 3%: −1.38% [-4.65, 1.89]
  (0.25, 0.5% outside the common region): **recalibration improves the attainable trade-off** (Configuration B at 14.5 s: worsens).
- Rule (3), tuned selections: cost +13.42% [5.88, 20.95], violating windows −2.28
  [-3.48, -1.09] points: a trade-off (PRISM 2.06%, without recalibration 4.35%; weeks
  meeting the target 9 and 2 of 20). Configuration B: costlier at comparable compliance.
- Rule (5a), at PRISM's selected budget (5 traces, none left out): cost +36.33% [28.03, 44.64],
  violating windows −7.75 [-8.96, -6.55], every trace below zero: **confirmed in closed loop**.
- Rule (5b), tuned selections: **confirmed in closed loop** (costlier, more than 0.5 points fewer violating windows).
- Compared with the fast simulator (Table VI, read from the submitted source only for this check), both closed-loop differences are larger.

## Use
- ER-507c (Section VI-G), ER-601b (Table IX, RQ2 scope) and ER-934 (Section S17, a second table) state both configurations; tracker R2-Maj-09 back to
  Partially fixed until the audit of cycle 3.
