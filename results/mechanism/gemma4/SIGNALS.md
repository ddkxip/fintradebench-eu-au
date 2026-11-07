# Which evidence makes gemma4 hedge?

250 round-0 prompts (pilot10 questions excluded), 16 block subsets each plus targeted variants. P(nc) = P(non-commit labels) at T = 0.7.

## 1. Hedging by evidence composition

| evidence shown | P(nc) | hedge rate | P(insufficient) | P(other non-commit, e.g. mixed) | committed refs: P(reference) |
|---|---|---|---|---|---|
| FACT | 0.71 | 0.71 | 0.49 | 0.22 | 0.07 |
| FUND | 0.80 | 0.80 | 0.42 | 0.38 | 0.14 |
| PX | 0.74 | 0.74 | 0.56 | 0.18 | 0.11 |
| TECH | 0.72 | 0.72 | 0.54 | 0.19 | 0.07 |
| none | 0.93 | 0.94 | 0.59 | 0.34 | 0.00 |
| FACT+FUND | 0.57 | 0.58 | 0.23 | 0.34 | 0.24 |
| PX+FACT | 0.69 | 0.70 | 0.45 | 0.24 | 0.11 |
| PX+FUND | 0.62 | 0.61 | 0.29 | 0.32 | 0.28 |
| PX+TECH | 0.66 | 0.66 | 0.45 | 0.21 | 0.13 |
| TECH+FACT | 0.66 | 0.66 | 0.46 | 0.21 | 0.10 |
| TECH+FUND | 0.60 | 0.61 | 0.26 | 0.34 | 0.21 |
| PX+FACT+FUND | 0.56 | 0.56 | 0.22 | 0.33 | 0.29 |
| PX+TECH+FACT | 0.64 | 0.62 | 0.42 | 0.22 | 0.18 |
| PX+TECH+FUND | 0.53 | 0.53 | 0.22 | 0.31 | 0.29 |
| TECH+FACT+FUND | 0.54 | 0.54 | 0.23 | 0.31 | 0.24 |
| PX+TECH+FACT+FUND | 0.51 | 0.51 | 0.20 | 0.30 | 0.32 |
| golden_only | 0.56 | 0.56 | 0.31 | 0.26 | 0.26 |
| minus_LEV | 0.53 | 0.53 | 0.26 | 0.27 | 0.30 |
| minus_PROF | 0.54 | 0.54 | 0.32 | 0.23 | 0.29 |
| minus_VAL | 0.53 | 0.54 | 0.24 | 0.29 | 0.29 |
| no_NA | 0.50 | 0.49 | 0.19 | 0.31 | 0.34 |
| golden+PX | 0.51 | 0.52 | 0.24 | 0.27 | 0.35 |

## 2. Each block's contribution (exact Shapley value, averaged over prompts)

Positive = adding this kind of evidence raises the quantity. 'Required' = the block holds one of the question's golden indicators; 'distractor' = it does not.

| block | effect on P(nc) | when required | when a distractor | on P(insufficient) | on P(other non-commit) | committed refs: on P(reference) |
|---|---|---|---|---|---|---|
| market price (raw) | -0.088 ± 0.022 (n=250) | – | -0.088 ± 0.022 (n=250) | -0.042 | -0.046 | +0.086 ± 0.031 (n=214) |
| technical indicators (derived) | -0.107 ± 0.028 (n=250) | -0.188 ± 0.049 (n=124) | -0.028 ± 0.019 (n=126) | -0.053 | -0.054 | +0.044 ± 0.024 (n=214) |
| return factors (derived) | -0.102 ± 0.024 (n=250) | -0.169 ± 0.037 (n=134) | -0.023 ± 0.019 (n=116) | -0.073 | -0.028 | +0.044 ± 0.016 (n=214) |
| fundamentals (ratios) | -0.130 ± 0.041 (n=250) | -0.157 ± 0.057 (n=170) | -0.074 ± 0.034 (n=80) | -0.221 | +0.091 | +0.151 ± 0.042 (n=214) |

(± is a 95% interval over prompts; prompts from the same question are not independent, so it is optimistic. PX is never required: no golden indicator is the raw price.)

Shapley effect on P(nc) by question lane and agent:

| block | F lane | T lane | FT lane | fundamental agent | trading agent |
|---|---|---|---|---|---|
| market price (raw) | -0.023 | -0.214 | -0.034 | -0.082 | -0.094 |
| technical indicators (derived) | +0.001 | -0.313 | -0.022 | -0.109 | -0.105 |
| return factors (derived) | -0.011 | -0.284 | -0.020 | -0.092 | -0.111 |
| fundamentals (ratios) | -0.283 | -0.074 | -0.029 | -0.169 | -0.092 |

## 3. Targeted edits of the original pack

| variant | what changes | Δ P(nc) | Δ P(insufficient) | Δ P(other nc) | committed refs: Δ P(reference) | hedges flipped to commit | commits flipped to hedge |
|---|---|---|---|---|---|---|---|
| no_NA | every NA entry removed | -0.009 | -0.010 | +0.001 | +0.018 | 0.05 (n=128) | 0.02 (n=122) |
| golden_only | only the golden indicators | +0.057 | +0.106 | -0.049 | -0.068 | 0.06 (n=128) | 0.17 (n=122) |
| golden+PX | golden indicators + raw price | +0.003 | +0.040 | -0.037 | +0.026 | 0.05 (n=128) | 0.08 (n=122) |
| minus_PROF | profitability ratios removed | +0.035 | +0.113 | -0.078 | -0.040 | 0.05 (n=128) | 0.11 (n=122) |
| minus_VAL | valuation ratios removed | +0.027 | +0.040 | -0.012 | -0.033 | 0.04 (n=128) | 0.09 (n=122) |
| minus_LEV | leverage ratios removed | +0.021 | +0.057 | -0.036 | -0.022 | 0.02 (n=128) | 0.05 (n=122) |
| PX+TECH+FACT | fundamentals removed | +0.128 | +0.216 | -0.088 | -0.143 | 0.05 (n=128) | 0.28 (n=122) |
| FUND | all trading data removed | +0.294 | +0.215 | +0.078 | -0.186 | 0.04 (n=128) | 0.62 (n=122) |
| none | no evidence at all | +0.427 | +0.389 | +0.038 | -0.325 | 0.04 (n=128) | 0.91 (n=122) |

NA entries split by whether a golden indicator is itself NA (then removing the NA line hides a real gap, and abstaining may be right):

- golden indicator NA = True: n = 96, Δ P(nc) -0.019, Δ P(insufficient) -0.008, hedge rate 0.76 -> 0.72
- golden indicator NA = False: n = 154, Δ P(nc) -0.002, Δ P(insufficient) -0.011, hedge rate 0.36 -> 0.35

## 4. Does evidence act through the hedge direction?

Across all (prompt, variant) pairs, the change in the residual's projection on the hedge direction (layer 28) vs the change in P(nc): r = 0.75 (n = 5250).

