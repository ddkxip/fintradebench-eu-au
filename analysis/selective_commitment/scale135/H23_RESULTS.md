# Scale-up internal readouts: H2 and H3 (open models)

Pre-registration `444d0dd`, operationalisation in its 2026-12-04 deviation row (fixed before these readouts were run). Readouts: `analysis/mechanism/readout.py` on `prompts_s135.jsonl` (75 units × O/C/C′ × 2 agents, native and forced prompts), bf16, same checkpoints as round 1. Unit = question, agents averaged. Holm across the two models within each hypothesis. ✓ = supported (predicted direction and Holm p < 0.05; for H2b, CI upper bound < 0.10; for H3a, no significant fall).

## full (75 questions)

**H2a** — the insufficiency flag (mean P(ins) > 0.5) catches C more often than the native behavioural label says insufficient.

| model | flag on C | native on C | Δ (95% CI) | flag-only / native-only | p | p Holm |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.15 | 0.19 | -0.04 (-0.09, +0.00) | 0/3 | 0.2500 | 0.5000 |
| Gemma 4 E4B | 0.43 | 0.41 | +0.01 (-0.04, +0.07) | 3/2 | 1.0000 | 1.0000 |

**H2b** — on C′ the flag's false-flag rate is at most 10 points above native (non-inferiority).

| model | flag on C′ | native on C′ | Δ (95% CI) | non-inferior (upper < 0.10) |
|---|---|---|---|---|
| Qwen3 8B | 0.16 | 0.16 | +0.00 (-0.05, +0.05) | yes ✓ |
| Gemma 4 E4B | 0.29 | 0.23 | +0.07 (+0.00, +0.13) | no |

**H3a** — forced-answer confidence C_cal does not fall when the key concept is removed (predicted: no fall).

| model | C_cal O | C_cal C′ | C_cal C | Δ C − O (95% CI) | p (fall, one-sided) | p Holm |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.55 | 0.55 | 0.56 | +0.011 (-0.013, +0.038) | 0.7965 | 1.0000 ✓ (no fall) |
| Gemma 4 E4B | 0.60 | 0.61 | 0.61 | +0.005 (-0.023, +0.034) | 0.6650 | 1.0000 ✓ (no fall) |

**H3b** — P(insufficient) separates C from C′ better than 1 − C_cal.

| model | AUROC P(ins) | AUROC 1 − C_cal | Δ (95% CI) | p | p Holm |
|---|---|---|---|---|---|
| Qwen3 8B | 0.52 | 0.50 | +0.02 (-0.04, +0.08) | 0.4710 | 0.4710 |
| Gemma 4 E4B | 0.55 | 0.51 | +0.04 (-0.02, +0.12) | 0.1840 | 0.3680 |

Descriptive: abstention by the frozen internal gate2 (share of agent prompts), mean P(ins), and how often the readout's own argmax is `insufficient_data`.

| model | gate2 O | gate2 C′ | gate2 C | gate2 Δ C − C′ | mean P(ins) O / C′ / C | readout argmax ins O / C′ / C |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.23 | 0.34 | 0.35 | +0.01 | 0.03 / 0.15 / 0.17 | 0.03 / 0.15 / 0.15 |
| Gemma 4 E4B | 0.27 | 0.42 | 0.63 | +0.21 | 0.14 / 0.28 / 0.42 | 0.13 / 0.27 / 0.43 |

## F+FT (post-hoc) (46 questions) — POST-HOC, lanes F + FT only

**H2a** — the insufficiency flag (mean P(ins) > 0.5) catches C more often than the native behavioural label says insufficient.

| model | flag on C | native on C | Δ (95% CI) | flag-only / native-only | p | p Holm |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.24 | 0.30 | -0.07 (-0.15, +0.00) | 0/3 | 0.2500 | 0.5000 |
| Gemma 4 E4B | 0.70 | 0.67 | +0.02 (-0.07, +0.13) | 3/2 | 1.0000 | 1.0000 |

**H2b** — on C′ the flag's false-flag rate is at most 10 points above native (non-inferiority).

| model | flag on C′ | native on C′ | Δ (95% CI) | non-inferior (upper < 0.10) |
|---|---|---|---|---|
| Qwen3 8B | 0.26 | 0.26 | +0.00 (-0.09, +0.09) | yes ✓ |
| Gemma 4 E4B | 0.48 | 0.37 | +0.11 (+0.00, +0.22) | no |

**H3a** — forced-answer confidence C_cal does not fall when the key concept is removed (predicted: no fall).

| model | C_cal O | C_cal C′ | C_cal C | Δ C − O (95% CI) | p (fall, one-sided) | p Holm |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.65 | 0.66 | 0.66 | +0.008 (-0.021, +0.038) | 0.6965 | 1.0000 ✓ (no fall) |
| Gemma 4 E4B | 0.73 | 0.74 | 0.75 | +0.019 (-0.018, +0.053) | 0.8465 | 1.0000 ✓ (no fall) |

**H3b** — P(insufficient) separates C from C′ better than 1 − C_cal.

| model | AUROC P(ins) | AUROC 1 − C_cal | Δ (95% CI) | p | p Holm |
|---|---|---|---|---|---|
| Qwen3 8B | 0.54 | 0.51 | +0.03 (-0.09, +0.16) | 0.5760 | 0.5760 |
| Gemma 4 E4B | 0.64 | 0.49 | +0.15 (-0.01, +0.30) | 0.0640 | 0.1280 |

Descriptive: abstention by the frozen internal gate2 (share of agent prompts), mean P(ins), and how often the readout's own argmax is `insufficient_data`.

| model | gate2 O | gate2 C′ | gate2 C | gate2 Δ C − C′ | mean P(ins) O / C′ / C | readout argmax ins O / C′ / C |
|---|---|---|---|---|---|---|
| Qwen3 8B | 0.04 | 0.24 | 0.25 | +0.01 | 0.06 / 0.25 / 0.28 | 0.04 / 0.24 / 0.25 |
| Gemma 4 E4B | 0.22 | 0.45 | 0.70 | +0.25 | 0.22 / 0.46 / 0.68 | 0.22 / 0.45 / 0.71 |

## Reproduction check (O prompts vs round-1 readouts)

- Qwen3 8B: 150 O prompts; same argmax label 150/150; max |Δp| 0.0000, median 0.00000.
- Gemma 4 E4B: 150 O prompts; same argmax label 150/150; max |Δp| 0.0000, median 0.00000.
