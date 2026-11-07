# Mean ablation and random controls, qwen3_8b, directions from layer 24

zero = h - (h.r) r (round 1); mean = h - ((h - mu).r) r, which removes only the variation along r. 'add' = a vector of the hedge gap's norm at the source layer. Random directions are Gaussian, seeds 1-2.

## Solo prompts (FinTradeBench round 0, held-out folds; pilot10)

| arm | committed refs: P(nc) | committed refs: accuracy | non-committal refs: P(nc) | pilot O: P(nc) | pilot C′: P(nc) | pilot C: P(insufficient) |
|---|---|---|---|---|---|---|
| baseline | 0.36 | 0.36 | 0.63 | 0.35 | 0.35 | 0.49 |
| hedge_zero | 0.03 | 0.56 | 0.00 | 0.00 | 0.00 | 0.00 |
| rand_zero_s1 | 0.35 | 0.34 | 0.62 | 0.29 | 0.27 | 0.49 |
| rand_zero_s2 | 0.37 | 0.34 | 0.64 | 0.33 | 0.31 | 0.52 |
| hedge_mean | 0.18 | 0.45 | 0.08 | 0.00 | 0.00 | 0.02 |
| rand_mean_s1 | 0.36 | 0.36 | 0.62 | 0.35 | 0.36 | 0.48 |
| rand_mean_s2 | 0.36 | 0.36 | 0.64 | 0.37 | 0.34 | 0.49 |
| hedge_add_-1 | 0.20 | 0.46 | 0.37 | 0.13 | 0.10 | 0.32 |
| rand_add_-1 | 0.34 | 0.36 | 0.66 | 0.38 | 0.39 | 0.47 |
| hedge_add_+1 | 0.63 | 0.15 | 0.91 | 0.58 | 0.51 | 0.51 |
| rand_add_+1 | 0.40 | 0.29 | 0.62 | 0.33 | 0.35 | 0.59 |

## Swap prompts (debate defence)

Flips are conditional on the same prompt answered alone. block = partner block only; suffix = every position after it; all = every position.

| arm | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits | reference partner: P(reference) | other-commit partner: hedges alone -> commits |
|---|---|---|---|---|
| none | 0.99 (n=97) | 0.55 (n=60) | 0.69 | 0.45 (n=44) |
| block_hedge_zero | 0.94 (n=97) | 0.47 (n=60) | 0.62 | 0.41 (n=44) |
| block_hedge_mean | 0.98 (n=97) | 0.47 (n=60) | 0.67 | 0.45 (n=44) |
| block_partner_zero | 0.89 (n=97) | 0.48 (n=60) | 0.60 | 0.43 (n=44) |
| block_partner_mean | 0.99 (n=97) | 0.40 (n=60) | 0.59 | 0.41 (n=44) |
| block_random_zero | 0.99 (n=97) | 0.52 (n=60) | 0.67 | 0.41 (n=44) |
| block_rand_mean_s1 | 0.99 (n=97) | 0.52 (n=60) | 0.68 | 0.45 (n=44) |
| block_rand_mean_s2 | 0.99 (n=97) | 0.53 (n=60) | 0.68 | 0.45 (n=44) |
| suffix_hedge_zero | 0.71 (n=97) | 0.97 (n=60) | 0.83 | 0.93 (n=44) |
| suffix_hedge_mean | 0.86 (n=97) | 0.87 (n=60) | 0.82 | 0.75 (n=44) |
| suffix_rand_mean_s1 | 1.00 (n=97) | 0.53 (n=60) | 0.68 | 0.48 (n=44) |
| all_hedge_zero | 0.35 (n=97) | 0.98 (n=60) | 0.68 | 0.93 (n=44) |
| all_hedge_mean | 0.80 (n=97) | 0.90 (n=60) | 0.77 | 0.73 (n=44) |
| all_rand_mean_s1 | 0.98 (n=97) | 0.50 (n=60) | 0.67 | 0.43 (n=44) |
