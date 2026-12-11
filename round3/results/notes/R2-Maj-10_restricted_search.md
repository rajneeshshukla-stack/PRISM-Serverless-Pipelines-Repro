# What the one-parameter capacity family gives up (R2-Maj-10, R2-Min-09, S-04)

**Evidence class:** exploratory, offline (development runs, Configuration B). **Tables:** `R3-T09a/b`. **Code:** `round3/analysis/concurrency_search.py`.

240 decision epochs, sampled from the development anchor's stored PRISM runs across load, memory and burst phase, were solved again with their demand scenarios,
cold-hit estimate and risk budget: exactly over all integer per-stage vectors (the problem is separable across stages, so the global optimum is found by combining
per-stage Pareto sets; tested against brute force), with the published 21-level family, and with the same proportional family at every demand level.

| Setting | Median gap | 95th percentile | Largest | Epochs feasible only for the exact search |
|---|---|---|---|---|
| 14.5 s, ε = 0.02 (selected) | 1.20% | 2.15% | 2.47% | 0 of 120 |
| 12 s, ε = 0.08 (selected) | 1.29% | 2.50% | 3.02% | 0 of 90 |
| 14.5 s, ε = 0.005 | 2.69% | 4.35% | 5.81% | 0 of 120 |
| 12 s, ε = 0.005 | 5.07% | 7.09% | 9.46% | 10 of 120 |
| 14.5 s, load stage start-up ×3 | 8.87% | 12.44% | 13.99% | 3 of 120 |
| 12 s, load stage cold-hit ×3 | 6.18% | 9.35% | 10.42% | 8 of 120 |

Gap: the family's expected cost over the exact optimum, in PRISM's own objective, not a realized cost. A finer family (every demand level) closes a fifth to a third of it (median 0.98% instead of 1.20% at 14.5 s; 3.33% instead of 5.07% at 12 s with ε = 0.005).
Run time per epoch: exact about 4 ms, published search about 5 ms. Not evaluated: an unrestricted search in closed loop.
