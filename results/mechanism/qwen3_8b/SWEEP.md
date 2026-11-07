# Layer sweep, qwen3_8b

Each direction is added at one layer with norm equal to that layer's hedge gap (distance between hedged and committed class means), sign -1 or +1. 'conf' = the paper's confidence direction (high- minus low-margin correct answers), rescaled to the same norm. Δ = steered minus unsteered.

| layer | gap / mean resid. norm | cos(hedge, conf) | hedge -1: Δ P(nc) | hedge +1: Δ P(nc) | conf +1: Δ P(nc) | conf -1: Δ P(nc) | hedge -1: Δ acc. | conf +1: Δ acc. | pilot C: Δ P(insuff.) hedge -1 / conf +1 |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 0.02 | 0.47 | -0.00 | +0.00 | -0.00 | -0.00 | +0.00 | +0.00 | -0.01 / +0.01 |
| 6 | 0.02 | 0.41 | -0.00 | +0.00 | -0.00 | -0.00 | +0.00 | +0.00 | +0.00 / +0.01 |
| 10 | 0.05 | 0.21 | -0.00 | -0.00 | -0.00 | +0.01 | -0.02 | -0.01 | -0.01 / -0.00 |
| 14 | 0.11 | 0.43 | -0.06 | +0.05 | -0.04 | +0.02 | +0.01 | -0.01 | -0.13 / +0.09 |
| 18 | 0.14 | 0.25 | -0.03 | +0.07 | -0.14 | +0.14 | +0.04 | +0.07 | +0.17 / -0.06 |
| 22 | 0.20 | 0.02 | -0.19 | +0.25 | -0.14 | +0.20 | +0.09 | +0.02 | -0.10 / -0.04 |
| 26 | 0.23 | -0.02 | -0.18 | +0.25 | -0.10 | +0.10 | +0.08 | +0.06 | -0.19 / +0.16 |
| 30 | 0.22 | 0.02 | -0.16 | +0.22 | -0.03 | +0.04 | +0.12 | -0.02 | -0.20 / +0.19 |
| 34 | 0.17 | 0.14 | -0.23 | +0.21 | -0.02 | +0.07 | +0.19 | -0.09 | -0.18 / +0.19 |

Correct committed prompts available for the confidence direction (fold, n, third): [(0, 43, 14), (1, 33, 11)]

