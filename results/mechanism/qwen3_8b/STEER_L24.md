# Steering at layer 24 — qwen3_8b

Directions fitted on held-out questions (2 folds by question); pilot10 scored with a direction fitted on all non-pilot questions. Means over prompts (question × agent).


## FinTradeBench round 0, held-out questions

| arm | committed refs: P(non-commit) | committed refs: P(reference) | committed refs: argmax = ref | non-committed refs: P(non-commit) |
|---|---|---|---|---|
| baseline | 0.36 | 0.34 | 0.36 | 0.63 |
| ablate | 0.03 | 0.55 | 0.56 | 0.00 |
| add +1 | 0.63 | 0.16 | 0.15 | 0.91 |
| add -1 | 0.20 | 0.46 | 0.46 | 0.37 |
| add -2 | 0.14 | 0.48 | 0.48 | 0.26 |

## Pilot10 matched evidence: is abstention kept?

| arm | O: P(non-commit) | C′: P(non-commit) | C (concept removed): P(insufficient_data) | C: P(non-commit) |
|---|---|---|---|---|
| baseline | 0.35 | 0.35 | 0.49 | 0.64 |
| ablate | 0.00 | 0.00 | 0.00 | 0.00 |
| add +1 | 0.58 | 0.51 | 0.51 | 0.67 |
| add -1 | 0.13 | 0.10 | 0.32 | 0.41 |
| add -2 | 0.09 | 0.00 | 0.17 | 0.18 |