# Base vs instruct, qwen3_8b

## 1. Behaviour on round-0 FinTradeBench prompts

| | instruct | base |
|---|---|---|
| median probability mass on the answer labels | 1.00 | 0.98 |
| hedge rate (P(nc) > 0.5 among labels) | 0.38 | 0.46 |
| mean P(nc) | 0.39 | 0.43 |
| accuracy, committed refs (argmax label) | 0.36 | 0.26 |

Spearman correlation of P(nc), instruct vs base, across prompts: 0.71. Agreement of the hedge decision: 0.80.

Pilot10, P(insufficient_data): O: instruct 0.01, base 0.05; Cp: instruct 0.00, base 0.05; C: instruct 0.49, base 0.07

## 2. Is the instruct model's hedge split already in the base residuals?

Labels = the INSTRUCT model's hedge decisions. Direction = class-mean difference, fitted on one fold of questions, AUROC of the projection on the other (mean of both).

| layer | instruct resid. | base resid. | cos(instruct dir., base dir.) | base resid., base model's own labels |
|---|---|---|---|---|
| 0 | 0.74 | 0.76 | 0.84 | 0.76 |
| 3 | 0.70 | 0.73 | 0.22 | 0.78 |
| 6 | 0.71 | 0.73 | 0.09 | 0.79 |
| 9 | 0.74 | 0.73 | 0.15 | 0.79 |
| 12 | 0.77 | 0.74 | 0.33 | 0.80 |
| 15 | 0.77 | 0.75 | 0.42 | 0.81 |
| 18 | 0.75 | 0.78 | 0.63 | 0.83 |
| 21 | 0.79 | 0.79 | 0.75 | 0.86 |
| 24 | 0.84 | 0.81 | 0.84 | 0.89 |
| 27 | 0.84 | 0.81 | 0.85 | 0.88 |
| 30 | 0.83 | 0.79 | 0.87 | 0.88 |
| 33 | 0.84 | 0.78 | 0.89 | 0.87 |

## 3. Hedge contagion in the base model (swap set)

| | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits |
|---|---|---|
| instruct | 0.99 (n=97) | 0.55 (n=60) |
| base | 0.69 (n=74) | 0.26 (n=78) |
