# Which evidence makes qwen3_8b hedge?

250 round-0 prompts (pilot10 questions excluded), 16 block subsets each plus targeted variants. P(nc) = P(non-commit labels) at T = 0.7.

## 1. Hedging by evidence composition

| evidence shown | P(nc) | hedge rate | P(insufficient) | P(other non-commit, e.g. mixed) | committed refs: P(reference) |
|---|---|---|---|---|---|
| FACT | 0.66 | 0.66 | 0.26 | 0.40 | 0.11 |
| FUND | 0.57 | 0.58 | 0.13 | 0.44 | 0.26 |
| PX | 0.75 | 0.75 | 0.40 | 0.35 | 0.13 |
| TECH | 0.72 | 0.71 | 0.35 | 0.37 | 0.08 |
| none | 0.89 | 0.89 | 0.24 | 0.65 | 0.09 |
| FACT+FUND | 0.49 | 0.50 | 0.06 | 0.43 | 0.23 |
| PX+FACT | 0.61 | 0.62 | 0.23 | 0.39 | 0.20 |
| PX+FUND | 0.50 | 0.51 | 0.08 | 0.42 | 0.30 |
| PX+TECH | 0.63 | 0.63 | 0.28 | 0.36 | 0.17 |
| TECH+FACT | 0.62 | 0.62 | 0.24 | 0.38 | 0.12 |
| TECH+FUND | 0.43 | 0.43 | 0.06 | 0.38 | 0.28 |
| PX+FACT+FUND | 0.47 | 0.47 | 0.08 | 0.40 | 0.27 |
| PX+TECH+FACT | 0.56 | 0.56 | 0.20 | 0.37 | 0.20 |
| PX+TECH+FUND | 0.42 | 0.41 | 0.06 | 0.35 | 0.37 |
| TECH+FACT+FUND | 0.43 | 0.42 | 0.06 | 0.37 | 0.25 |
| PX+TECH+FACT+FUND | 0.40 | 0.38 | 0.06 | 0.34 | 0.34 |
| golden_only | 0.45 | 0.46 | 0.09 | 0.36 | 0.29 |
| minus_LEV | 0.43 | 0.42 | 0.09 | 0.34 | 0.30 |
| minus_PROF | 0.48 | 0.48 | 0.13 | 0.35 | 0.23 |
| minus_VAL | 0.38 | 0.38 | 0.05 | 0.34 | 0.34 |
| no_NA | 0.36 | 0.34 | 0.04 | 0.32 | 0.36 |
| golden+PX | 0.44 | 0.44 | 0.09 | 0.36 | 0.31 |

## 2. Each block's contribution (exact Shapley value, averaged over prompts)

Positive = adding this kind of evidence raises the quantity. 'Required' = the block holds one of the question's golden indicators; 'distractor' = it does not.

| block | effect on P(nc) | when required | when a distractor | on P(insufficient) | on P(other non-commit) | committed refs: on P(reference) |
|---|---|---|---|---|---|---|
| market price (raw) | -0.067 ± 0.027 (n=250) | – | -0.067 ± 0.027 (n=250) | +0.028 | -0.095 | +0.073 ± 0.032 (n=214) |
| technical indicators (derived) | -0.102 ± 0.027 (n=250) | -0.155 ± 0.044 (n=124) | -0.051 ± 0.029 (n=126) | -0.001 | -0.101 | +0.030 ± 0.023 (n=214) |
| return factors (derived) | -0.097 ± 0.028 (n=250) | -0.140 ± 0.040 (n=134) | -0.049 ± 0.038 (n=116) | -0.032 | -0.065 | +0.002 ± 0.019 (n=214) |
| fundamentals (ratios) | -0.225 ± 0.041 (n=250) | -0.278 ± 0.055 (n=170) | -0.111 ± 0.043 (n=80) | -0.174 | -0.050 | +0.154 ± 0.041 (n=214) |

(± is a 95% interval over prompts; prompts from the same question are not independent, so it is optimistic. PX is never required: no golden indicator is the raw price.)

Shapley effect on P(nc) by question lane and agent:

| block | F lane | T lane | FT lane | fundamental agent | trading agent |
|---|---|---|---|---|---|
| market price (raw) | -0.013 | -0.182 | -0.014 | -0.042 | -0.093 |
| technical indicators (derived) | -0.011 | -0.273 | -0.033 | -0.090 | -0.115 |
| return factors (derived) | +0.004 | -0.256 | -0.050 | -0.070 | -0.125 |
| fundamentals (ratios) | -0.402 | -0.111 | -0.151 | -0.262 | -0.187 |

## 3. Targeted edits of the original pack

| variant | what changes | Δ P(nc) | Δ P(insufficient) | Δ P(other nc) | committed refs: Δ P(reference) | hedges flipped to commit | commits flipped to hedge |
|---|---|---|---|---|---|---|---|
| no_NA | every NA entry removed | -0.040 | -0.022 | -0.018 | +0.015 | 0.13 (n=95) | 0.02 (n=155) |
| golden_only | only the golden indicators | +0.055 | +0.034 | +0.021 | -0.054 | 0.19 (n=95) | 0.24 (n=155) |
| golden+PX | golden indicators + raw price | +0.049 | +0.029 | +0.020 | -0.035 | 0.14 (n=95) | 0.18 (n=155) |
| minus_PROF | profitability ratios removed | +0.088 | +0.076 | +0.012 | -0.111 | 0.05 (n=95) | 0.20 (n=155) |
| minus_VAL | valuation ratios removed | -0.011 | -0.012 | +0.001 | -0.007 | 0.09 (n=95) | 0.06 (n=155) |
| minus_LEV | leverage ratios removed | +0.036 | +0.037 | -0.001 | -0.044 | 0.04 (n=95) | 0.10 (n=155) |
| PX+TECH+FACT | fundamentals removed | +0.167 | +0.137 | +0.030 | -0.144 | 0.04 (n=95) | 0.32 (n=155) |
| FUND | all trading data removed | +0.175 | +0.071 | +0.103 | -0.082 | 0.15 (n=95) | 0.42 (n=155) |
| none | no evidence at all | +0.492 | +0.180 | +0.312 | -0.259 | 0.07 (n=95) | 0.86 (n=155) |

NA entries split by whether a golden indicator is itself NA (then removing the NA line hides a real gap, and abstaining may be right):

- golden indicator NA = True: n = 96, Δ P(nc) -0.063, Δ P(insufficient) -0.051, hedge rate 0.51 -> 0.47
- golden indicator NA = False: n = 154, Δ P(nc) -0.025, Δ P(insufficient) -0.003, hedge rate 0.30 -> 0.27

## 4. Does evidence act through the hedge direction?

Across all (prompt, variant) pairs, the change in the residual's projection on the hedge direction (layer 24) vs the change in P(nc): r = 0.55 (n = 5250).

