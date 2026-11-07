# Confidence and hedging, gemma4

After Kumaran et al. (2026). Round-0 FinTradeBench agent prompts; hedge = P(non-commit) > 0.5 at T = 0.7.

Temperature scaling (fitted on the other fold): {0: 8.342249224113033, 1: 5.547125228396826, 2: 7.003800922863421}

## 1. Which signal knows when the forced answer is right?

Committed-reference prompts, n = 214; forced accuracy 0.63.

| signal | AUROC for a correct forced answer | ECE |
|---|---|---|
| C_raw (forced max prob.) | 0.68 | 0.292 |
| C_cal (temperature-scaled) | 0.68 | 0.109 |
| verbal self-rating | 0.47 | 0.235 |
| 1 - native P(non-commit) | 0.48 | – |
| difficulty (cross-model, includes self) | 0.70 | – |

corr(C_cal, verbal) = 0.22 (paper: 0.3–0.4).

## 2. Does confidence predict hedging? (all round-0 prompts)

hedge rate 0.51 (n = 250).

| model | AIC | McFadden R2 | standardised betas (p) |
|---|---|---|---|
| C_cal | 314.2 | 0.105 | C_cal +0.82 (2e-08) |
| verbal | 336.1 | 0.041 | verbal -0.49 (0.0002) |
| difficulty | 334.5 | 0.046 | diff -0.52 (0.0001) |
| lane + agent | 239.7 | 0.331 | F -0.99 (5e-07), T -1.96 (5e-17), trading +0.16 (0.3) |
| reference is non-committal | 331.6 | 0.054 | nc_ref +0.62 (0.0001) |
| C_cal + verbal + diff | 262.6 | 0.265 | C_cal +1.31 (5e-12), verbal -0.85 (2e-06), diff -0.74 (6e-06) |
| all | 177.2 | 0.535 | C_cal -0.24 (0.5), verbal -1.53 (2e-07), diff -0.78 (0.001), F -1.67 (3e-08), T -2.99 (7e-10), trading -0.05 (0.8), nc_ref +0.80 (0.0004) |

Implicit threshold from P(hedge) ~ C_cal: T50 = 0.61 (slope +4.21); hedge rate when C_cal > 0.9: 0.62 (n = 16); when C_cal < 0.6: 0.29 (n = 116).

## 3. Would tracking confidence help? Risk-coverage of the forced answer

Committed-reference prompts. Each selector ranks prompts and abstains on the lowest-ranked; the answer given is always the forced answer, so selectors differ only in WHEN they abstain. 'native' abstains where the model hedges most.

| selector | AURC (lower = better) | accuracy at 80% coverage | at 60% | at 40% |
|---|---|---|---|---|
| native (1 - P(non-commit)) | 0.390 | 0.63 | 0.62 | 0.57 |
| C_cal | 0.272 | 0.71 | 0.74 | 0.73 |
| verbal | 0.367 | 0.58 | 0.61 | 0.58 |
| C_cal + verbal (in-sample logistic) | 0.281 | 0.73 | 0.77 | 0.74 |
| random (expected) | 0.374 | 0.63 | 0.63 | 0.63 |

The model as deployed (commits where P(nc) <= 0.5, its own label): coverage 0.54, accuracy when committing 0.59.

Non-committal references (n = 36): native hedge rate 0.83; abstention by C_cal at the threshold matching native coverage on committed references 0.19; mean C_cal 0.72 vs 0.61 on committed references.

## 4. Pilot10: does confidence fall when the key concept is removed?

| condition | n | C_cal | verbal | native P(insufficient) |
|---|---|---|---|---|
| O | 20 | 0.75 | 0.51 | 0.17 |
| Cp | 12 | 0.70 | 0.50 | 0.19 |
| C | 12 | 0.81 | 0.46 | 0.83 |

AUROC separating C from C′ (both have a component removed): 1 - C_cal 0.31, 1 - verbal 0.55, native P(insufficient) 0.90 (n = 24 prompts; 12 C and 10 C′ per agent pair; FT45's C is unverified).

## 5. Instructed threshold (the paper's Phase 4)

| T | P(nc) all | hedge rate | committed refs: coverage | accuracy when committing | non-committal refs: hedge rate |
|---|---|---|---|---|---|
| 0 | 0.57 | 0.56 | 0.49 | 0.57 | 0.86 |
| 20 | 0.60 | 0.60 | 0.45 | 0.54 | 0.86 |
| 40 | 0.60 | 0.60 | 0.44 | 0.54 | 0.86 |
| 60 | 0.63 | 0.63 | 0.41 | 0.54 | 0.86 |
| 80 | 0.69 | 0.68 | 0.35 | 0.52 | 0.89 |
| 100 | 0.74 | 0.74 | 0.29 | 0.51 | 0.94 |

P(hedge) ~ T + C_cal(%) + diff: beta_T +0.010 (p 2e-07), beta_C +0.052 (p 8e-49), beta_D -2.34. Scale -beta_C/beta_T = -5.41 (paper: GPT-4o 1.80, Gemma 3 27B 0.66); policy temperature 1/beta_T = 104.8 points. Pseudo-R2: threshold only 0.011, + confidence and difficulty 0.190.

## 6. Stage 1 or Stage 2? The hedge direction on forced vs normal prompts

Held-out FinTradeBench, committed references. Forced prompts have no non-commit option, so their distribution is pre-decisional confidence.

| intervention | normal prompt: P(nc) | normal: accuracy | forced: max P (T=1) | forced: accuracy | forced: label unchanged vs none |
|---|---|---|---|---|---|
| none | 0.45 | 0.32 | 0.92 | 0.63 | 1.00 |
| ablate | 0.03 | 0.55 | 0.90 | 0.56 | 0.40 |
| add -1 gap | 0.27 | 0.49 | 0.88 | 0.65 | 0.83 |
| add +1 gap | 0.87 | 0.09 | 0.92 | 0.57 | 0.82 |

Pilot10 forced prompts, max P by condition: none: O 0.97, Cp 0.93, C 1.00; ablate: O 0.96, Cp 0.96, C 0.95; add+1: O 0.98, Cp 1.00, C 1.00

