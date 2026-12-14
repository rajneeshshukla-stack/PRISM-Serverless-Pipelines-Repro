# Readings of the cross-round sweeps (rules of reading_rules_cross_round.md, d907af0; applied by cross_round_readings.py)

## R3X-T01: activation lag (development traces 101-105, Configuration B, closed loop)

(L2) PRISM against Reactive at 5 and 10 min: reproduced at comparable compliance
   5 min, 14.5 s: -21.6% [-33.1, -10.1], -1.90 points [-2.77, -1.03] -> PRISM cheaper, and PRISM violates 1.90 points fewer windows
   5 min, 12 s: -33.2% [-39.2, -27.1], +0.13 points [-0.11, +0.37] -> PRISM cheaper, comparable compliance (within 0.5 points: +0.13)
   10 min, 14.5 s: -17.5% [-25.2, -9.9], -1.75 points [-2.51, -0.99] -> PRISM cheaper, and PRISM violates 1.75 points fewer windows
   10 min, 12 s: -28.7% [-36.7, -20.7], +0.06 points [-0.56, +0.68] -> PRISM cheaper, comparable compliance (within 0.5 points: +0.06)
(L3) Reactive's weeks meeting the target (of 20) at 2 / 5 / 10 min:
   14.5 s: 9 / 6 / 8 -> it differs from Table S30 (9, 13, 16 of 20)
   12 s: 18 / 15 / 18 -> the same direction as Table S30 (9, 13, 16 of 20)
(L4) PRISM against PredHead+S: reproduced (PRISM's violating-window interval against PredHead+S below 0 at every lag and deadline)
   2 min, 14.5 s: +28.5% [+21.8, +35.3], -0.94 points [-1.18, -0.69]
   2 min, 12 s: +25.2% [+18.4, +32.0], -3.11 points [-3.74, -2.48]
   5 min, 14.5 s: +33.1% [+20.7, +45.4], -1.00 points [-1.28, -0.71]
   5 min, 12 s: +31.4% [+18.8, +44.0], -3.60 points [-4.38, -2.83]
   10 min, 14.5 s: +38.3% [+24.8, +51.8], -1.01 points [-1.30, -0.72]
   10 min, 12 s: +35.2% [+23.2, +47.3], -3.63 points [-4.40, -2.86]
(L5) PRISM's own cost at 5 and 10 min against 2 min: larger change than Table S30's 2.8%
   5 min, 12 s: +3.4% [-0.8, +7.7], -0.34 points [-0.58, -0.11]; weeks meeting the target 16 (2 min: 12) of 20
   5 min, 14.5 s: +3.4% [-0.8, +7.6], -0.10 points [-0.14, -0.07]; weeks meeting the target 20 (2 min: 20) of 20
   10 min, 12 s: +7.5% [+1.0, +13.9], -0.51 points [-0.91, -0.10]; weeks meeting the target 16 (2 min: 12) of 20
   10 min, 14.5 s: +7.5% [+1.0, +13.9], -0.13 points [-0.25, -0.02]; weeks meeting the target 20 (2 min: 20) of 20
(L6') value region at 14.5 s (cheaper than each tuned family at comparable compliance): none
(L6') value region at 12 s (cheaper than each tuned family at comparable compliance): none
(L6') at both deadlines together (description only): none; ER-608's conclusion does not change
   2 min, 14.5 s: QuantProv-q90: trade-off: the family is cheaper and violates 0.98 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 0.98 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, and PRISM violates 1.50 points fewer windows
   2 min, 12 s: QuantProv-q90: trade-off: the family is cheaper and violates 2.39 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 2.39 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, PRISM violates 0.51 points more windows: not comparable compliance
   5 min, 14.5 s: QuantProv-q90: trade-off: the family is cheaper and violates 1.03 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 1.03 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, and PRISM violates 1.90 points fewer windows
   5 min, 12 s: QuantProv-q90: trade-off: the family is cheaper and violates 2.65 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 2.65 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, comparable compliance (within 0.5 points: +0.13)
   10 min, 14.5 s: QuantProv-q90: trade-off: the family is cheaper and violates 1.01 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 1.01 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, and PRISM violates 1.75 points fewer windows
   10 min, 12 s: QuantProv-q90: trade-off: the family is cheaper and violates 2.49 points more windows (not a cost benefit of either); MemAdapt-q90: trade-off: the family is cheaper and violates 2.49 points more windows (not a cost benefit of either); Reactive: PRISM cheaper, comparable compliance (within 0.5 points: +0.06)
(L9) conformal offset of the test weeks by lag: more conservative at longer lags
   2 min: 0.465 [0.372, 0.558]
   5 min: 0.501 [0.372, 0.630]; difference from 2 min +0.036 [-0.008, +0.081]
   10 min: 0.549 [0.427, 0.670]; difference from 2 min +0.084 [+0.048, +0.121]
(L10) 14.5 s, 2 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.3@2048 0.2@2048 0.3@2048 0.2@2048 0.3@2048; QuantProv-q90 selected 0.3@2048 0.2@2048 0.3@2048 0.2@2048 0.3@2048
(L10) 14.5 s, 5 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.3@2048 0.3@2048 0.3@2048 0.2@2048 0.3@2048; QuantProv-q90 selected 0.3@2048 0.3@2048 0.3@2048 0.2@2048 0.3@2048  -> RQ4 unchanged
(L10) 14.5 s, 10 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.3@2048 0.2@2048 0.3@2048 0.2@2048 0.2@2048; QuantProv-q90 selected 0.3@2048 0.2@2048 0.3@2048 0.2@2048 0.2@2048  -> RQ4 unchanged
(L10) 12 s, 2 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.5@2048 0.5@2048 0.6@2048 0.4@2048 0.4@2048; QuantProv-q90 selected 0.5@2048 0.5@2048 0.6@2048 0.4@2048 0.4@2048
(L10) 12 s, 5 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.5@2048 0.5@2048 0.5@2048 0.4@2048 0.4@2048; QuantProv-q90 selected 0.5@2048 0.5@2048 0.5@2048 0.4@2048 0.4@2048  -> RQ4 unchanged
(L10) 12 s, 10 min: PRISM at 2048 MB or more in 100.00% of epochs; MemAdapt-q90 selected 0.4@2048 0.7@2048 0.5@2048 0.4@2048 0.4@2048; QuantProv-q90 selected 0.4@2048 0.7@2048 0.5@2048 0.4@2048 0.4@2048  -> RQ4 unchanged
(L11) cost at matched compliance by lag: not computable (the development plans run no frontier); the selected-setting comparisons above stand in
(L8) 3 regime rows written to R3X-T01r_regime_rows.csv

## R3X-T02: declared start-up truncated at 10 s or not (development traces 101-105, Configuration B, closed loop)

(T0) prespecified: P(start-up > 10 s) about 3.2% untruncated; mean 6.0 s against about 5.8 s truncated
(T1) each family, untruncated minus truncated:
   MemAdapt-q90, 12 s: +0.3% [-5.2, +5.7], +0.43 points [-0.60, +1.46]; weeks meeting the target 1 (truncated 2) of 20
   MemAdapt-q90, 14.5 s: +0.0% [+0.0, +0.0], +0.17 points [+0.03, +0.32]; weeks meeting the target 14 (truncated 17) of 20
   PRISM, 12 s: +0.9% [+0.5, +1.3], +0.11 points [-0.02, +0.25]; weeks meeting the target 12 (truncated 12) of 20
   PRISM, 14.5 s: +0.9% [+0.6, +1.3], +0.09 points [+0.01, +0.17]; weeks meeting the target 20 (truncated 20) of 20
   PredHead+S, 12 s: +1.7% [+0.3, +3.0], +0.04 points [-0.32, +0.41]; weeks meeting the target 2 (truncated 1) of 20
   PredHead+S, 14.5 s: +0.0% [+0.0, +0.0], +0.18 points [+0.10, +0.26]; weeks meeting the target 16 (truncated 16) of 20
   QuantProv-q90, 12 s: +0.3% [-5.2, +5.7], +0.43 points [-0.60, +1.46]; weeks meeting the target 1 (truncated 2) of 20
   QuantProv-q90, 14.5 s: +0.0% [+0.0, +0.0], +0.17 points [+0.03, +0.32]; weeks meeting the target 14 (truncated 17) of 20
   Reactive, 12 s: +1.0% [-2.2, +4.2], +0.08 points [-0.30, +0.46]; weeks meeting the target 15 (truncated 18) of 20
   Reactive, 14.5 s: +3.0% [+0.5, +5.5], -0.01 points [-0.71, +0.68]; weeks meeting the target 12 (truncated 9) of 20
(T2) PRISM against each family, classes under the truncated and the untruncated form:
   14.5 s vs QuantProv-q90: truncated +28.0% [+21.1, +35.0], -0.98 points [-1.19, -0.77] [above 0, PRISM fewer]; untruncated +29.2% [+21.7, +36.7], -1.06 points [-1.37, -0.75] [above 0, PRISM fewer]
   14.5 s vs MemAdapt-q90: truncated +28.0% [+21.1, +35.0], -0.98 points [-1.19, -0.77] [above 0, PRISM fewer]; untruncated +29.2% [+21.7, +36.7], -1.06 points [-1.37, -0.75] [above 0, PRISM fewer]
   14.5 s vs Reactive: truncated -25.7% [-31.9, -19.6], -1.50 points [-2.12, -0.89] [below 0, PRISM fewer]; untruncated -27.1% [-34.7, -19.5], -1.40 points [-2.11, -0.69] [below 0, PRISM fewer]
   14.5 s vs PredHead+S: truncated +28.5% [+21.8, +35.3], -0.94 points [-1.18, -0.69] [above 0, PRISM fewer]; untruncated +29.7% [+22.4, +37.0], -1.03 points [-1.30, -0.75] [above 0, PRISM fewer]
   12 s vs QuantProv-q90: truncated +18.2% [+9.1, +27.3], -2.39 points [-3.52, -1.26] [above 0, PRISM fewer]; untruncated +19.1% [+9.0, +29.2], -2.71 points [-3.87, -1.54] [above 0, PRISM fewer]
   12 s vs MemAdapt-q90: truncated +18.2% [+9.1, +27.3], -2.39 points [-3.52, -1.26] [above 0, PRISM fewer]; untruncated +19.1% [+9.0, +29.2], -2.71 points [-3.87, -1.54] [above 0, PRISM fewer]
   12 s vs Reactive: truncated -35.1% [-38.4, -31.8], +0.51 points [+0.25, +0.76] [below 0, PRISM more]; untruncated -35.2% [-38.7, -31.6], +0.54 points [+0.03, +1.04] [below 0, PRISM more]
   12 s vs PredHead+S: truncated +25.2% [+18.4, +32.0], -3.11 points [-3.74, -2.48] [above 0, PRISM fewer]; untruncated +24.3% [+15.4, +33.1], -3.04 points [-3.96, -2.13] [above 0, PRISM fewer]
(T2) the truncation does not change the comparison
(T3) on-demand violating windows (target 2%):
   1024 MB at 14.5 s: truncated 100.00% (not feasible), untruncated 100.00% (not feasible)
   2048 MB at 14.5 s: truncated 3.65% (not feasible), untruncated 4.34% (not feasible)
   1024 MB at 12 s: truncated 100.00% (not feasible), untruncated 100.00% (not feasible)
   2048 MB at 12 s: truncated 15.28% (not feasible), untruncated 16.28% (not feasible)
