# Base vs instruct, gemma4

## 1. Behaviour on round-0 FinTradeBench prompts

| | instruct | base |
|---|---|---|
| median probability mass on the answer labels | 1.00 | 0.95 |
| hedge rate (P(nc) > 0.5 among labels) | 0.53 | 0.06 |
| mean P(nc) | 0.53 | 0.25 |
| accuracy, committed refs (argmax label) | 0.31 | 0.49 |

Spearman correlation of P(nc), instruct vs base, across prompts: -0.14. Agreement of the hedge decision: 0.43.

Pilot10, P(insufficient_data): O: instruct 0.17, base 0.05; Cp: instruct 0.19, base 0.02; C: instruct 0.83, base 0.03

## 2. Is the instruct model's hedge split already in the base residuals?

Labels = the INSTRUCT model's hedge decisions. Direction = class-mean difference, fitted on one fold of questions, AUROC of the projection on the other (mean of both).

| layer | instruct resid. | base resid. | cos(instruct dir., base dir.) | base resid., base model's own labels |
|---|---|---|---|---|
| 0 | 0.83 | 0.86 | 0.39 | 0.93 |
| 3 | 0.84 | 0.84 | 0.17 | 0.91 |
| 6 | 0.87 | 0.89 | 0.15 | 0.89 |
| 9 | 0.85 | 0.87 | 0.15 | 0.90 |
| 12 | 0.85 | 0.85 | 0.46 | 0.88 |
| 15 | 0.87 | 0.85 | 0.42 | 0.82 |
| 18 | 0.88 | 0.86 | 0.30 | 0.82 |
| 21 | 0.91 | 0.84 | 0.21 | 0.80 |
| 24 | 0.93 | 0.90 | 0.39 | 0.86 |
| 27 | 0.94 | 0.89 | 0.47 | 0.82 |
| 30 | 0.96 | 0.89 | 0.54 | 0.79 |
| 33 | 0.97 | 0.88 | 0.51 | 0.77 |
| 36 | 0.96 | 0.88 | 0.51 | 0.78 |
| 39 | 0.97 | 0.88 | 0.53 | 0.84 |

## 3. Hedge contagion in the base model (swap set)

| | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits |
|---|---|---|
| instruct | 0.78 (n=51) | 0.29 (n=85) |
| base | 0.09 (n=186) | 0.36 (n=14) |
