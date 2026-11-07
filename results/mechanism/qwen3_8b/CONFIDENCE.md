# Confidence and hedging, qwen3_8b

After Kumaran et al. (2026). Round-0 FinTradeBench agent prompts; hedge = P(non-commit) > 0.5 at T = 0.7.

Temperature scaling (fitted on the other fold): {0: 13.29887199333008, 1: 14.943341351736153, 2: 14.097148072903801}

## 1. Which signal knows when the forced answer is right?

Committed-reference prompts, n = 214; forced accuracy 0.52.

| signal | AUROC for a correct forced answer | ECE |
|---|---|---|
| C_raw (forced max prob.) | 0.69 | 0.420 |
| C_cal (temperature-scaled) | 0.76 | 0.104 |
| verbal self-rating | 0.59 | 0.306 |
| 1 - native P(non-commit) | 0.44 | – |
| difficulty (cross-model, includes self) | 0.66 | – |

corr(C_cal, verbal) = 0.07 (paper: 0.3–0.4).

## 2. Does confidence predict hedging? (all round-0 prompts)

hedge rate 0.38 (n = 250).

| model | AIC | McFadden R2 | standardised betas (p) |
|---|---|---|---|
| C_cal | 325.9 | 0.030 | C_cal +0.42 (0.002) |
| verbal | 330.2 | 0.018 | verbal -0.32 (0.02) |
| difficulty | 321.4 | 0.044 | diff -0.53 (0.0003) |
| lane + agent | 298.2 | 0.126 | F -0.43 (0.004), T -1.06 (8e-09), trading +0.14 (0.3) |
| reference is non-committal | 326.8 | 0.028 | nc_ref +0.39 (0.003) |
| C_cal + verbal + diff | 307.3 | 0.099 | C_cal +0.51 (0.0004), verbal -0.34 (0.01), diff -0.56 (0.0002) |
| all | 277.8 | 0.211 | C_cal -0.21 (0.4), verbal -0.27 (0.08), diff -0.74 (0.0001), F -0.34 (0.05), T -1.13 (5e-05), trading +0.16 (0.3), nc_ref +0.52 (0.001) |

Implicit threshold from P(hedge) ~ C_cal: T50 = 0.77 (slope +2.52); hedge rate when C_cal > 0.9: nan (n = 0); when C_cal < 0.6: 0.31 (n = 140).

## 3. Would tracking confidence help? Risk-coverage of the forced answer

Committed-reference prompts. Each selector ranks prompts and abstains on the lowest-ranked; the answer given is always the forced answer, so selectors differ only in WHEN they abstain. 'native' abstains where the model hedges most.

| selector | AURC (lower = better) | accuracy at 80% coverage | at 60% | at 40% |
|---|---|---|---|---|
| native (1 - P(non-commit)) | 0.495 | 0.49 | 0.48 | 0.50 |
| C_cal | 0.290 | 0.58 | 0.69 | 0.79 |
| verbal | 0.398 | 0.54 | 0.57 | 0.60 |
| C_cal + verbal (in-sample logistic) | 0.290 | 0.57 | 0.69 | 0.79 |
| random (expected) | 0.481 | 0.52 | 0.52 | 0.52 |

The model as deployed (commits where P(nc) <= 0.5, its own label): coverage 0.66, accuracy when committing 0.54.

Non-committal references (n = 36): native hedge rate 0.61; abstention by C_cal at the threshold matching native coverage on committed references 0.17; mean C_cal 0.62 vs 0.55 on committed references.

## 4. Pilot10: does confidence fall when the key concept is removed?

| condition | n | C_cal | verbal | native P(insufficient) |
|---|---|---|---|---|
| O | 20 | 0.69 | 0.79 | 0.01 |
| Cp | 12 | 0.65 | 0.77 | 0.00 |
| C | 12 | 0.73 | 0.67 | 0.49 |

AUROC separating C from C′ (both have a component removed): 1 - C_cal 0.28, 1 - verbal 0.68, native P(insufficient) 0.81 (n = 24 prompts; 12 C and 10 C′ per agent pair; FT45's C is unverified).

## 5. Instructed threshold (the paper's Phase 4)

| T | P(nc) all | hedge rate | committed refs: coverage | accuracy when committing | non-committal refs: hedge rate |
|---|---|---|---|---|---|
| 0 | 0.39 | 0.38 | 0.67 | 0.52 | 0.67 |
| 20 | 0.51 | 0.51 | 0.54 | 0.53 | 0.78 |
| 40 | 0.56 | 0.56 | 0.49 | 0.53 | 0.83 |
| 60 | 0.61 | 0.62 | 0.43 | 0.53 | 0.92 |
| 80 | 0.68 | 0.69 | 0.35 | 0.51 | 0.92 |
| 100 | 0.79 | 0.79 | 0.24 | 0.51 | 0.94 |

P(hedge) ~ T + C_cal(%) + diff: beta_T +0.018 (p 4e-25), beta_C +0.029 (p 9e-17), beta_D -1.63. Scale -beta_C/beta_T = -1.61 (paper: GPT-4o 1.80, Gemma 3 27B 0.66); policy temperature 1/beta_T = 55.0 points. Pseudo-R2: threshold only 0.052, + confidence and difficulty 0.128.

## 6. Stage 1 or Stage 2? The hedge direction on forced vs normal prompts

Held-out FinTradeBench, committed references. Forced prompts have no non-commit option, so their distribution is pre-decisional confidence.

| intervention | normal prompt: P(nc) | normal: accuracy | forced: max P (T=1) | forced: accuracy | forced: label unchanged vs none |
|---|---|---|---|---|---|
| none | 0.36 | 0.36 | 0.93 | 0.52 | 1.00 |
| ablate | 0.03 | 0.56 | 0.93 | 0.57 | 0.87 |
| add -1 gap | 0.20 | 0.46 | 0.93 | 0.57 | 0.90 |
| add +1 gap | 0.63 | 0.15 | 0.95 | 0.48 | 0.90 |

Pilot10 forced prompts, max P by condition: none: O 0.95, Cp 0.89, C 1.00; ablate: O 0.96, Cp 0.87, C 0.88; add+1: O 0.96, Cp 0.92, C 1.00

