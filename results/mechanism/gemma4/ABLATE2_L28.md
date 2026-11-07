# Mean ablation and random controls, gemma4, directions from layer 28

zero = h - (h.r) r (round 1); mean = h - ((h - mu).r) r, which removes only the variation along r. 'add' = a vector of the hedge gap's norm at the source layer. Random directions are Gaussian, seeds 1-2.

## Solo prompts (FinTradeBench round 0, held-out folds; pilot10)

| arm | committed refs: P(nc) | committed refs: accuracy | non-committal refs: P(nc) | pilot O: P(nc) | pilot C′: P(nc) | pilot C: P(insufficient) |
|---|---|---|---|---|---|---|
| baseline | 0.45 | 0.32 | 0.82 | 0.78 | 0.76 | 0.83 |
| hedge_zero | 0.03 | 0.55 | 0.13 | 0.05 | 0.00 | 0.00 |
| rand_zero_s1 | 0.13 | 0.39 | 0.12 | 0.12 | 0.18 | 0.00 |
| rand_zero_s2 | 0.27 | 0.36 | 0.31 | 0.53 | 0.55 | 0.00 |
| hedge_mean | 0.44 | 0.20 | 0.56 | 0.62 | 0.65 | 0.01 |
| rand_mean_s1 | 0.44 | 0.29 | 0.68 | 0.65 | 0.68 | 0.80 |
| rand_mean_s2 | 0.25 | 0.36 | 0.36 | 0.42 | 0.46 | 0.39 |
| hedge_add_-1 | 0.27 | 0.49 | 0.58 | 0.55 | 0.63 | 0.57 |
| rand_add_-1 | 0.47 | 0.31 | 0.85 | 0.81 | 0.72 | 0.83 |
| hedge_add_+1 | 0.87 | 0.09 | 1.00 | 0.99 | 0.99 | 0.84 |
| rand_add_+1 | 0.46 | 0.31 | 0.81 | 0.72 | 0.81 | 0.83 |

## Swap prompts (debate defence)

Flips are conditional on the same prompt answered alone. block = partner block only; suffix = every position after it; all = every position.

| arm | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits | reference partner: P(reference) | other-commit partner: hedges alone -> commits |
|---|---|---|---|---|
| none | 0.78 (n=51) | 0.29 (n=85) | 0.54 | 0.21 (n=67) |
| block_hedge_zero | 0.27 (n=51) | 0.05 (n=85) | 0.34 | 0.09 (n=67) |
| block_hedge_mean | 0.75 (n=51) | 0.33 (n=85) | 0.59 | 0.40 (n=67) |
| block_partner_zero | 0.78 (n=51) | 0.40 (n=85) | 0.62 | 0.42 (n=67) |
| block_partner_mean | 0.84 (n=51) | 0.25 (n=85) | 0.55 | 0.25 (n=67) |
| block_random_zero | 0.14 (n=51) | 0.08 (n=85) | 0.37 | 0.10 (n=67) |
| block_rand_mean_s1 | 0.86 (n=51) | 0.31 (n=85) | 0.52 | 0.22 (n=67) |
| block_rand_mean_s2 | 0.65 (n=51) | 0.29 (n=85) | 0.45 | 0.22 (n=67) |
| suffix_hedge_zero | 0.00 (n=51) | 1.00 (n=85) | 0.65 | 1.00 (n=67) |
| suffix_hedge_mean | 0.69 (n=51) | 0.41 (n=85) | 0.58 | 0.33 (n=67) |
| suffix_rand_mean_s1 | 0.80 (n=51) | 0.40 (n=85) | 0.55 | 0.36 (n=67) |
| all_hedge_zero | 0.08 (n=51) | 0.89 (n=85) | 0.55 | 0.91 (n=67) |
| all_hedge_mean | 0.78 (n=51) | 0.76 (n=85) | 0.77 | 0.81 (n=67) |
| all_rand_mean_s1 | 0.92 (n=51) | 0.48 (n=85) | 0.61 | 0.55 (n=67) |
