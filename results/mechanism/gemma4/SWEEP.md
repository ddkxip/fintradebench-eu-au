# Layer sweep, gemma4

Each direction is added at one layer with norm equal to that layer's hedge gap (distance between hedged and committed class means), sign -1 or +1. 'conf' = the paper's confidence direction (high- minus low-margin correct answers), rescaled to the same norm. Δ = steered minus unsteered.

| layer | gap / mean resid. norm | cos(hedge, conf) | hedge -1: Δ P(nc) | hedge +1: Δ P(nc) | conf +1: Δ P(nc) | conf -1: Δ P(nc) | hedge -1: Δ acc. | conf +1: Δ acc. | pilot C: Δ P(insuff.) hedge -1 / conf +1 |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0.01 | -0.20 | +0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.01 | +0.00 / +0.00 |
| 6 | 0.02 | -0.12 | -0.00 | +0.00 | +0.00 | +0.00 | +0.01 | +0.01 | -0.00 / -0.00 |
| 10 | 0.03 | -0.35 | -0.01 | +0.00 | -0.00 | +0.01 | -0.01 | +0.00 | -0.00 / +0.00 |
| 14 | 0.10 | -0.58 | +0.01 | +0.00 | +0.02 | +0.03 | +0.00 | +0.01 | -0.00 / -0.01 |
| 18 | 0.26 | -0.63 | -0.07 | +0.14 | +0.00 | +0.05 | +0.05 | +0.02 | -0.05 / -0.00 |
| 22 | 0.24 | -0.54 | -0.04 | +0.21 | +0.02 | +0.08 | +0.01 | -0.02 | -0.08 / -0.03 |
| 26 | 0.28 | -0.43 | -0.13 | +0.36 | -0.06 | +0.15 | +0.12 | +0.07 | -0.08 / -0.01 |
| 30 | 0.33 | -0.49 | -0.13 | +0.42 | -0.08 | +0.25 | +0.16 | +0.18 | -0.08 / -0.02 |
| 34 | 0.21 | -0.49 | -0.12 | +0.46 | -0.08 | +0.28 | +0.16 | +0.18 | -0.04 / -0.00 |
| 38 | 0.24 | -0.40 | -0.07 | +0.36 | -0.06 | +0.20 | +0.06 | +0.09 | -0.01 / -0.01 |

Correct committed prompts available for the confidence direction (fold, n, third): [(0, 35, 11), (1, 33, 11)]

