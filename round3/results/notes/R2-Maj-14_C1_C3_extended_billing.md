# C1-C3 under the extended billing model (R2-Maj-14, R2-Maj-15, R2-Maj-24, R2-Min-17, R2-Min-18)

**Evidence class:** historical prespecified comparisons (Round 2, Configuration A), reanalysed; not fresh confirmation.
**Tables:** `R3-T10a_C1_C3_extended_billing.csv`, `R3-T10b_C1_C3_holm.csv`, `R3-T10c_C1_C3_billing_components.csv`. **Code:** `round3/analysis/historical_recost.py`.

- The 350 test weeks (25 traces; C1 and C2 four scenarios, C3 stationary) were regenerated with the stored settings and seeds: **350 of 350 identical** to the
  stored values in cost, violating windows, attainment, cold-start ratio, overflow share and p99 latency.
- Extended billing adds 1.0-1.8% (lower), 2.0-3.6% (central) and 4.7-8.1% (upper) to weekly costs; the paired differences move by at most 2.2 points.

| Comparison | Published model | Lower | Central | Upper |
|---|---|---|---|---|
| C1, PRISM vs QuantProv-q90 | +0.30% [−1.42, +2.01]: no difference, **not** equivalent | +0.22% [−1.51, +1.96] | +0.16% [−1.59, +1.90] | +0.00% [−1.78, +1.79] |
| C2, PRISM vs reactive | −26.49% [−28.76, −24.23] | −25.97% | −25.49% [−27.85, −23.13] | −24.29% |
| C3, PRISM vs MemAdapt-q90 | +13.06% [+8.50, +17.63] | +13.18% | +13.28% [+8.57, +17.99] | +13.56% |

- **C1 is billing-sensitive.** Under every extended level its interval lies inside ±2%, so equivalence is shown at the prespecified margin; under the published model
  it was not (upper end +2.01%). With Holm's adjustment over the three comparisons, equivalence is not shown at any level (central: adjusted p = 0.059).
- C2 and C3 keep their calls at every level. Compliance differences are unchanged (billing does not affect them).
- Mean of per-trace percentages against percentage of mean costs (R2-Min-18), published model: C1 +0.30 / +0.13; C2 −26.49 / −26.55; C3 +13.06 / +12.45.
- Orchestration (R2-Min-17): the same number of workflow requests for every policy; the duration charge is 2.9-4.9% of weekly cost and differs between the
  policies of one comparison by at most USD 0.73 per week (0.05% of cost).
