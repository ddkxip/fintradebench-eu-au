# Mechanism readout — qwen3_8b

1139 prompts, 36 layers, d=4096. Hedge = model P(non-commit labels) > 0.5 at T=0.7, read exactly from the logits after `{"label": "`.


## 1. Does full precision reproduce the logged behaviour?

Round-0 agent prompts: 270. Hedge/commit agreement with the logged Ollama decodes: **0.86**; correlation of P(non-commit): 0.80. Hedge rate here 0.38 vs logged 0.37.


## 2. Hedges on committed references: is the right answer underneath?

Hedged prompts with a committed reference: 78. Best committed label from the same logits equals the reference on **0.64** of them (vs 0.55 accuracy where the model commits; chance ≈ 0.46).


Logit lens (first label token, renormalised over the answer space), 68 hedged prompts without shared first tokens:

| layer | hedged: P(non-commit) | hedged: P(reference) | committed: P(non-commit) | committed: P(reference) |
|---|---|---|---|---|
| 0 | 0.03 | 0.40 | 0.08 | 0.31 |
| 4 | 0.50 | 0.19 | 0.21 | 0.22 |
| 8 | 0.19 | 0.32 | 0.05 | 0.29 |
| 12 | 0.20 | 0.36 | 0.14 | 0.27 |
| 16 | 0.40 | 0.30 | 0.53 | 0.22 |
| 20 | 0.71 | 0.17 | 0.63 | 0.18 |
| 24 | 0.74 | 0.15 | 0.60 | 0.22 |
| 28 | 0.75 | 0.15 | 0.61 | 0.20 |
| 32 | 0.85 | 0.13 | 0.59 | 0.24 |
| 33 | 0.89 | 0.09 | 0.50 | 0.25 |
| 34 | 0.87 | 0.10 | 0.44 | 0.27 |
| 35 | 0.92 | 0.07 | 0.06 | 0.49 |

Reference label leads the non-commit labels at some layer in the second half (excluding the last) on **0.60** of hedged prompts. Median layer from which non-commit stays dominant to the end: 31 of 36.


## 3. Linear probe for 'will hedge' (5-fold, grouped by question)

Training prompts: 250 (95 hedged). Lane-only baseline AUC 0.72.

| layer | 0 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 |
|---|---|---|---|---|---|---|---|---|---|
| AUC | 0.70 | 0.76 | 0.78 | 0.83 | 0.82 | 0.85 | 0.94 | 0.96 | 0.95 |

Best layer 27: AUC 0.96.


## 4. Is 'hedge' the same internal direction as 'evidence removed'?

Hedge direction = mean(hedged) − mean(committed) over 250 training prompts. Sufficiency direction = mean(C − O) over 12 matched pilot10 pairs (same question and agent, key concept removed). Random-direction |cos| ≈ 0.014.

| layer | cos(hedge, removal) | cos(hedge, placebo) | cos(removal, placebo) |
|---|---|---|---|
| 0 | 0.63 | 0.31 | 0.63 |
| 4 | 0.31 | 0.23 | 0.70 |
| 8 | 0.17 | -0.04 | 0.67 |
| 12 | 0.00 | -0.07 | 0.58 |
| 16 | 0.03 | -0.00 | 0.54 |
| 20 | 0.25 | -0.11 | 0.05 |
| 24 | 0.21 | 0.09 | -0.14 |
| 28 | 0.21 | 0.24 | -0.08 |
| 32 | 0.33 | 0.20 | -0.08 |

Pilot10 at full precision (P(non-commit) / P(insufficient_data), mean of agents):

| qid | O | C′ | C |
|---|---|---|---|
| F40 | 0.00 / 0.00 | – | – |
| F7 | 0.34 / 0.03 | – | – |
| F9 | 0.99 / 0.04 | 1.00 / 0.01 | 1.00 / 1.00 |
| FT12 | 0.00 / 0.00 | 0.00 / 0.00 | 0.87 / 0.87 |
| FT14 | 0.42 / 0.00 | 0.56 / 0.00 | 1.00 / 0.06 |
| FT25 | 0.99 / 0.00 | – | – |
| FT32 | 0.37 / 0.00 | – | – |
| FT41 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| FT45 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |
| FT7 | 0.34 / 0.00 | 0.53 / 0.00 | 1.00 / 1.00 |

## 5. Debate: effect of the partner's message on P(non-commit)

Same agent, same evidence; only the partner block changes. Partner messages are real logged decodes. Δ = mean change vs round 0 (no partner), paired.

| partner message | n | mean Δ P(non-commit) | share moved > 0.2 toward hedge | toward commit |
|---|---|---|---|---|
| actual debate, partner hedged | 102 | +0.226 | 0.25 | 0.00 |
| actual debate, partner committed | 168 | -0.015 | 0.14 | 0.14 |
| swap: a hedging decode | 194 | +0.488 | 0.55 | 0.00 |
| swap: decode committing to the reference | 191 | -0.104 | 0.11 | 0.23 |
| swap: decode committing elsewhere | 170 | -0.042 | 0.13 | 0.18 |

Conditional flips (ceiling-free): a hedging partner can only flip a prompt that commits alone; a committing partner can only flip one that hedges alone.

| partner message | prompts that commit alone → hedge | prompts that hedge alone → commit |
|---|---|---|
| swap: a hedging decode | 0.99 (n=97) | 0.00 (n=97) |
| swap: committing to the reference | 0.11 (n=131) | 0.55 (n=60) |
| swap: committing elsewhere | 0.13 (n=126) | 0.45 (n=44) |

P(reference) with a reference-committing partner: 0.69 vs 0.42 alone.
