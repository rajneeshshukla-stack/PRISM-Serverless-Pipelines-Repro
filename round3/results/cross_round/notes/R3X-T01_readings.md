# Readings of the lag sweep (rules L1-L8 of reading_rules_cross_round.md, d907af0, and addendum 1, 3bd2d0c), applied by cross_round_readings.py at 50452c4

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
