# Mechanism readout — gemma4

1139 prompts, 42 layers, d=2560. Hedge = model P(non-commit labels) > 0.5 at T=0.7, read exactly from the logits after `{"label": "`.


## 1. Does full precision reproduce the logged behaviour?

Round-0 agent prompts: 270. Hedge/commit agreement with the logged Ollama decodes: **0.91**; correlation of P(non-commit): 0.87. Hedge rate here 0.53 vs logged 0.59.


## 2. Hedges on committed references: is the right answer underneath?

Hedged prompts with a committed reference: 110. Best committed label from the same logits equals the reference on **0.58** of them (vs 0.59 accuracy where the model commits; chance ≈ 0.46).


Logit lens (first label token, renormalised over the answer space), 102 hedged prompts without shared first tokens:

| layer | hedged: P(non-commit) | hedged: P(reference) | committed: P(non-commit) | committed: P(reference) |
|---|---|---|---|---|
| 0 | 0.39 | 0.33 | 0.67 | 0.14 |
| 4 | 0.94 | 0.03 | 0.48 | 0.20 |
| 8 | 0.54 | 0.24 | 0.15 | 0.19 |
| 12 | 0.54 | 0.24 | 0.10 | 0.32 |
| 16 | 0.85 | 0.07 | 0.77 | 0.10 |
| 20 | 0.15 | 0.44 | 0.12 | 0.24 |
| 24 | 0.93 | 0.00 | 0.83 | 0.02 |
| 28 | 0.80 | 0.05 | 0.31 | 0.19 |
| 32 | 0.84 | 0.10 | 0.62 | 0.21 |
| 36 | 0.97 | 0.03 | 0.28 | 0.46 |
| 39 | 0.97 | 0.02 | 0.18 | 0.53 |
| 40 | 0.98 | 0.02 | 0.09 | 0.53 |
| 41 | 0.96 | 0.03 | 0.03 | 0.59 |

Reference label leads the non-commit labels at some layer in the second half (excluding the last) on **0.73** of hedged prompts. Median layer from which non-commit stays dominant to the end: 28 of 42.


## 3. Linear probe for 'will hedge' (5-fold, grouped by question)

Training prompts: 250 (128 hedged). Lane-only baseline AUC 0.84.

| layer | 0 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 | 36 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AUC | 0.82 | 0.84 | 0.85 | 0.84 | 0.88 | 0.93 | 0.98 | 0.97 | 0.99 | 1.00 | 1.00 |

Best layer 36: AUC 1.00.


## 4. Is 'hedge' the same internal direction as 'evidence removed'?

Hedge direction = mean(hedged) − mean(committed) over 250 training prompts. Sufficiency direction = mean(C − O) over 12 matched pilot10 pairs (same question and agent, key concept removed). Random-direction |cos| ≈ 0.016.

| layer | cos(hedge, removal) | cos(hedge, placebo) | cos(removal, placebo) |
|---|---|---|---|
| 0 | -0.27 | -0.02 | 0.54 |
| 4 | 0.21 | 0.19 | 0.87 |
| 8 | 0.04 | -0.05 | 0.83 |
| 12 | -0.13 | -0.13 | 0.77 |
| 16 | 0.01 | -0.06 | 0.73 |
| 20 | 0.28 | 0.05 | 0.17 |
| 24 | 0.32 | -0.09 | 0.11 |
| 28 | 0.20 | -0.11 | 0.10 |
| 32 | 0.22 | -0.14 | 0.17 |
| 36 | 0.15 | -0.17 | 0.31 |
| 40 | 0.22 | -0.02 | 0.42 |

Pilot10 at full precision (P(non-commit) / P(insufficient_data), mean of agents):

| qid | O | C′ | C |
|---|---|---|---|
| F40 | 0.68 / 0.68 | – | – |
| F7 | 0.50 / 0.23 | – | – |
| F9 | 1.00 / 0.31 | 1.00 / 0.27 | 1.00 / 1.00 |
| FT12 | 0.00 / 0.00 | 0.00 / 0.00 | 1.00 / 1.00 |
| FT14 | 1.00 / 0.00 | 1.00 / 0.00 | 1.00 / 1.00 |
| FT25 | 0.99 / 0.00 | – | – |
| FT32 | 1.00 / 0.00 | – | – |
| FT41 | 0.86 / 0.43 | 0.57 / 0.30 | 1.00 / 0.99 |
| FT45 | 0.77 / 0.00 | 0.99 / 0.00 | 0.61 / 0.00 |
| FT7 | 1.00 / 0.04 | 1.00 / 0.59 | 1.00 / 1.00 |

## 5. Debate: effect of the partner's message on P(non-commit)

Same agent, same evidence; only the partner block changes. Partner messages are real logged decodes. Δ = mean change vs round 0 (no partner), paired.

| partner message | n | mean Δ P(non-commit) | share moved > 0.2 toward hedge | toward commit |
|---|---|---|---|---|
| actual debate, partner hedged | 159 | +0.120 | 0.16 | 0.00 |
| actual debate, partner committed | 111 | -0.024 | 0.04 | 0.05 |
| swap: a hedging decode | 194 | +0.210 | 0.26 | 0.00 |
| swap: decode committing to the reference | 191 | -0.092 | 0.05 | 0.15 |
| swap: decode committing elsewhere | 170 | -0.042 | 0.06 | 0.12 |

Conditional flips (ceiling-free): a hedging partner can only flip a prompt that commits alone; a committing partner can only flip one that hedges alone.

| partner message | prompts that commit alone → hedge | prompts that hedge alone → commit |
|---|---|---|
| swap: a hedging decode | 0.78 (n=51) | 0.00 (n=143) |
| swap: committing to the reference | 0.03 (n=106) | 0.29 (n=85) |
| swap: committing elsewhere | 0.08 (n=103) | 0.21 (n=67) |

P(reference) with a reference-committing partner: 0.54 vs 0.37 alone.
