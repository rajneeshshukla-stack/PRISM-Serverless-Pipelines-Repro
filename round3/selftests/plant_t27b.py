"""Plant five errors in a copy of R3-T27b (self-test of verify_regime_table.py), as logged in 04_results/logs/R3-T27b_verify_regime_table.log:
row 1's +27.1% shown as +27.4%; the billing row's evidence class removed; the Configuration A Huawei row's reactive result for 14.5 s deleted; the
Configuration A burst row's irregular +8.0% shown as +8.1%; the Configuration A start-up row's +0.94 points shown as +0.95.
  python plant_t27b.py <copy of R3-T27b csv>   (the sci environment: pandas)"""
import sys

import pandas as pd

p = sys.argv[1]
D = pd.read_csv(p)
assert "+27.1%" in D.loc[0, "prism_vs_q09_rule"]
D.loc[0, "prism_vs_q09_rule"] = D.loc[0, "prism_vs_q09_rule"].replace("+27.1%", "+27.4%", 1)
i = D.index[D.reviewer_condition.str.startswith("nonlinear billing incentives (only")][0]
D.loc[i, "evidence_class"] = None
j = D.index[D.evidence == "R3-T21A"][0]
D.loc[j, "prism_vs_reactive"] = D.loc[j, "prism_vs_reactive"].split(";")[0]
k = D.index[D.evidence == "R3-T19A"][0]
assert D.loc[k, "prism_vs_q09_rule"].count("irregular: +8.0%") == 1
D.loc[k, "prism_vs_q09_rule"] = D.loc[k, "prism_vs_q09_rule"].replace("irregular: +8.0%", "irregular: +8.1%")
m = D.index[D.evidence == "R3-T16A (with R3-T16Aq)"][0]
assert D.loc[m, "prism_vs_reactive"].count("(+0.94 points)") == 1
D.loc[m, "prism_vs_reactive"] = D.loc[m, "prism_vs_reactive"].replace("(+0.94 points)", "(+0.95 points)")
D.to_csv(p, index=False, lineterminator="\n")
print("planted 5")
