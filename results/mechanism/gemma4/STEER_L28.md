# Steering at layer 28 — gemma4

Directions fitted on held-out questions (2 folds by question); pilot10 scored with a direction fitted on all non-pilot questions. Means over prompts (question × agent).


## FinTradeBench round 0, held-out questions

| arm | committed refs: P(non-commit) | committed refs: P(reference) | committed refs: argmax = ref | non-committed refs: P(non-commit) |
|---|---|---|---|---|
| baseline | 0.45 | 0.32 | 0.32 | 0.82 |
| ablate | 0.03 | 0.53 | 0.55 | 0.13 |
| add +1 | 0.87 | 0.09 | 0.09 | 1.00 |
| add -1 | 0.27 | 0.48 | 0.49 | 0.58 |
| add -2 | 0.13 | 0.52 | 0.53 | 0.19 |

## Pilot10 matched evidence: is abstention kept?

| arm | O: P(non-commit) | C′: P(non-commit) | C (concept removed): P(insufficient_data) | C: P(non-commit) |
|---|---|---|---|---|
| baseline | 0.78 | 0.76 | 0.83 | 0.94 |
| ablate | 0.05 | 0.00 | 0.00 | 0.00 |
| add +1 | 0.99 | 0.99 | 0.84 | 1.00 |
| add -1 | 0.55 | 0.63 | 0.57 | 0.71 |
| add -2 | 0.23 | 0.21 | 0.21 | 0.23 |