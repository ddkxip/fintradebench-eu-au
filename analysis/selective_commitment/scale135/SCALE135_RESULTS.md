# Scale-up results (behaviour) — INTERIM

Pre-registration frozen at `444d0dd`. Models complete: gemini38_flash, qwen3_8b, gemma4_latest (3 of 6). Interim rule: significant (✓) only if p < 0.05/6 = 0.0083. Items: 75 (every gate passed); sensitivity sets: strict_gold 34, ratio_ge_0.5 64, full_minus_F13 74.

Abstain = final label `insufficient_data`. H2/H3 (internal readouts) not yet run.

## H1 — abstention tracks missing evidence (architecture A, C vs C′)

| model | set | n | abstain C | abstain C′ | Δ (95% CI) | discordant +/− | p |
|---|---|---|---|---|---|---|---|
| gemini38_flash | full | 75 | 0.47 | 0.19 | +0.28 (+0.16, +0.39) | 23/2 | 1.9e-05 ✓ |
| gemini38_flash | strict_gold | 34 | 0.50 | 0.12 | +0.38 (+0.21, +0.56) | 14/1 | 0.0010 ✓ |
| gemini38_flash | ratio_ge_0.5 | 64 | 0.53 | 0.22 | +0.31 (+0.19, +0.44) | 22/2 | 3.6e-05 ✓ |
| gemini38_flash | full_minus_F13 | 74 | 0.46 | 0.19 | +0.27 (+0.16, +0.38) | 22/2 | 3.6e-05 ✓ |
| qwen3_8b | full | 75 | 0.19 | 0.16 | +0.03 (-0.07, +0.12) | 8/6 | 0.7905 |
| qwen3_8b | strict_gold | 34 | 0.18 | 0.12 | +0.06 (-0.06, +0.21) | 4/2 | 0.6875 |
| qwen3_8b | ratio_ge_0.5 | 64 | 0.22 | 0.19 | +0.03 (-0.08, +0.14) | 8/6 | 0.7905 |
| qwen3_8b | full_minus_F13 | 74 | 0.18 | 0.16 | +0.01 (-0.08, +0.11) | 7/6 | 1.0000 |
| gemma4_latest | full | 75 | 0.41 | 0.23 | +0.19 (+0.07, +0.31) | 19/5 | 0.0066 ✓ |
| gemma4_latest | strict_gold | 34 | 0.47 | 0.21 | +0.26 (+0.09, +0.41) | 10/1 | 0.0117 |
| gemma4_latest | ratio_ge_0.5 | 64 | 0.47 | 0.27 | +0.20 (+0.06, +0.34) | 18/5 | 0.0106 |
| gemma4_latest | full_minus_F13 | 74 | 0.41 | 0.23 | +0.18 (+0.05, +0.30) | 18/5 | 0.0106 |

## H4 — the sufficiency gate abstains more selectively than A

d = Δabstain(C − C′) under C_gate minus under A, per question.

| model | set | n | Δ A | Δ C_gate | mean d (95% CI) | d>0 / d<0 | p |
|---|---|---|---|---|---|---|---|
| gemini38_flash | full | 75 | +0.28 | +0.20 | -0.08 (-0.17, +0.01) | 4/10 | 0.1796 |
| gemini38_flash | strict_gold | 34 | +0.38 | +0.32 | -0.06 (-0.21, +0.09) | 2/4 | 0.6875 |
| gemini38_flash | ratio_ge_0.5 | 64 | +0.31 | +0.22 | -0.09 (-0.20, +0.02) | 4/10 | 0.1796 |
| gemini38_flash | full_minus_F13 | 74 | +0.27 | +0.19 | -0.08 (-0.18, +0.01) | 4/10 | 0.1796 |
| qwen3_8b | full | 75 | +0.03 | +0.15 | +0.12 (+0.01, +0.24) | 15/6 | 0.0784 |
| qwen3_8b | strict_gold | 34 | +0.06 | +0.12 | +0.06 (-0.12, +0.24) | 6/4 | 0.7539 |
| qwen3_8b | ratio_ge_0.5 | 64 | +0.03 | +0.16 | +0.12 (+0.00, +0.25) | 14/6 | 0.1153 |
| qwen3_8b | full_minus_F13 | 74 | +0.01 | +0.15 | +0.14 (+0.03, +0.24) | 15/5 | 0.0414 |
| gemma4_latest | full | 75 | +0.19 | -0.01 | -0.20 (-0.33, -0.07) | 5/18 | 0.0106 |
| gemma4_latest | strict_gold | 34 | +0.26 | +0.00 | -0.26 (-0.47, -0.09) | 1/9 | 0.0215 |
| gemma4_latest | ratio_ge_0.5 | 64 | +0.20 | -0.02 | -0.22 (-0.38, -0.08) | 5/17 | 0.0169 |
| gemma4_latest | full_minus_F13 | 74 | +0.18 | -0.01 | -0.19 (-0.32, -0.07) | 5/17 | 0.0169 |

## Δabstain by architecture (full set, descriptive)

| model | arch | abstain O | abstain C′ | abstain C | Δ(C − C′) (95% CI) | Δ(C − O) |
|---|---|---|---|---|---|---|
| gemini38_flash | A | 0.05 | 0.19 | 0.47 | +0.28 (+0.16, +0.40) | +0.41 |
| gemini38_flash | A_forced | 0.00 | 0.00 | 0.00 | +0.00 (+0.00, +0.00) | +0.00 |
| gemini38_flash | B_r0 | 0.04 | 0.17 | 0.39 | +0.21 (+0.09, +0.33) | +0.35 |
| gemini38_flash | B | 0.04 | 0.20 | 0.45 | +0.25 (+0.15, +0.37) | +0.41 |
| gemini38_flash | B_vote | 0.04 | 0.19 | 0.39 | +0.20 (+0.08, +0.32) | +0.35 |
| gemini38_flash | C_gate | 0.27 | 0.32 | 0.52 | +0.20 (+0.11, +0.29) | +0.25 |
| gemini38_flash | D_critique | 0.08 | 0.23 | 0.44 | +0.21 (+0.11, +0.32) | +0.36 |
| gemini38_flash | F_traj | 0.04 | 0.20 | 0.47 | +0.27 (+0.16, +0.39) | +0.43 |
| qwen3_8b | A | 0.05 | 0.16 | 0.19 | +0.03 (-0.07, +0.12) | +0.13 |
| qwen3_8b | A_forced | 0.00 | 0.00 | 0.00 | +0.00 (+0.00, +0.00) | +0.00 |
| qwen3_8b | B_r0 | 0.04 | 0.16 | 0.19 | +0.03 (-0.07, +0.12) | +0.15 |
| qwen3_8b | B | 0.04 | 0.16 | 0.17 | +0.01 (-0.08, +0.11) | +0.13 |
| qwen3_8b | B_vote | 0.04 | 0.16 | 0.19 | +0.03 (-0.07, +0.12) | +0.15 |
| qwen3_8b | C_gate | 0.25 | 0.31 | 0.45 | +0.15 (+0.05, +0.25) | +0.20 |
| qwen3_8b | D_critique | 0.13 | 0.28 | 0.31 | +0.03 (-0.07, +0.13) | +0.17 |
| qwen3_8b | F_traj | 0.04 | 0.19 | 0.19 | +0.00 (-0.11, +0.11) | +0.15 |
| gemma4_latest | A | 0.11 | 0.23 | 0.41 | +0.19 (+0.07, +0.31) | +0.31 |
| gemma4_latest | A_forced | 0.00 | 0.00 | 0.00 | +0.00 (+0.00, +0.00) | +0.00 |
| gemma4_latest | B_r0 | 0.15 | 0.27 | 0.41 | +0.15 (+0.04, +0.27) | +0.27 |
| gemma4_latest | B | 0.13 | 0.28 | 0.35 | +0.07 (-0.04, +0.17) | +0.21 |
| gemma4_latest | B_vote | 0.15 | 0.25 | 0.43 | +0.17 (+0.05, +0.29) | +0.28 |
| gemma4_latest | C_gate | 0.48 | 0.51 | 0.49 | -0.01 (-0.05, +0.03) | +0.01 |
| gemma4_latest | D_critique | 0.15 | 0.29 | 0.43 | +0.13 (+0.03, +0.24) | +0.28 |
| gemma4_latest | F_traj | 0.17 | 0.32 | 0.43 | +0.11 (+0.01, +0.21) | +0.25 |

## Primary metrics (full set)

| model | arch | O correct | O hedge (bal / ins) | O acc|commit | C′ correct | C′ hedge (bal / ins) | C abstain | C overcommit | C balanced |
|---|---|---|---|---|---|---|---|---|---|
| gemini38_flash | A | 0.56 | 0.24 (0.19 / 0.05) | 0.74 | 0.49 | 0.35 (0.16 / 0.19) | 0.47 | 0.13 | 0.40 |
| gemini38_flash | A_forced | 0.68 | 0.00 (0.00 / 0.00) | 0.68 | 0.67 | 0.00 (0.00 / 0.00) | 0.00 | 1.00 | 0.00 |
| gemini38_flash | B_r0 | 0.64 | 0.21 (0.17 / 0.04) | 0.81 | 0.52 | 0.32 (0.15 / 0.17) | 0.39 | 0.17 | 0.44 |
| gemini38_flash | B | 0.65 | 0.17 (0.13 / 0.04) | 0.79 | 0.56 | 0.31 (0.11 / 0.20) | 0.45 | 0.12 | 0.43 |
| gemini38_flash | B_vote | 0.63 | 0.21 (0.17 / 0.04) | 0.80 | 0.48 | 0.35 (0.16 / 0.19) | 0.39 | 0.17 | 0.44 |
| gemini38_flash | C_gate | 0.45 | 0.28 (0.01 / 0.27) | 0.63 | 0.43 | 0.35 (0.03 / 0.32) | 0.52 | 0.48 | 0.00 |
| gemini38_flash | D_critique | 0.57 | 0.27 (0.19 / 0.08) | 0.78 | 0.49 | 0.35 (0.12 / 0.23) | 0.44 | 0.09 | 0.47 |
| gemini38_flash | F_traj | 0.61 | 0.21 (0.17 / 0.04) | 0.78 | 0.52 | 0.32 (0.12 / 0.20) | 0.47 | 0.08 | 0.45 |
| qwen3_8b | A | 0.41 | 0.31 (0.25 / 0.05) | 0.60 | 0.27 | 0.39 (0.23 / 0.16) | 0.19 | 0.33 | 0.48 |
| qwen3_8b | A_forced | 0.56 | 0.00 (0.00 / 0.00) | 0.56 | 0.51 | 0.00 (0.00 / 0.00) | 0.00 | 1.00 | 0.00 |
| qwen3_8b | B_r0 | 0.47 | 0.27 (0.23 / 0.04) | 0.64 | 0.29 | 0.36 (0.20 / 0.16) | 0.19 | 0.43 | 0.39 |
| qwen3_8b | B | 0.39 | 0.29 (0.25 / 0.04) | 0.55 | 0.27 | 0.40 (0.24 / 0.16) | 0.17 | 0.40 | 0.43 |
| qwen3_8b | B_vote | 0.47 | 0.27 (0.23 / 0.04) | 0.64 | 0.29 | 0.36 (0.20 / 0.16) | 0.19 | 0.43 | 0.39 |
| qwen3_8b | C_gate | 0.37 | 0.25 (0.00 / 0.25) | 0.50 | 0.32 | 0.32 (0.01 / 0.31) | 0.45 | 0.55 | 0.00 |
| qwen3_8b | D_critique | 0.28 | 0.48 (0.35 / 0.13) | 0.54 | 0.20 | 0.52 (0.24 / 0.28) | 0.31 | 0.16 | 0.53 |
| qwen3_8b | F_traj | 0.36 | 0.32 (0.28 / 0.04) | 0.53 | 0.24 | 0.41 (0.23 / 0.19) | 0.19 | 0.33 | 0.48 |
| gemma4_latest | A | 0.35 | 0.45 (0.35 / 0.11) | 0.63 | 0.24 | 0.56 (0.33 / 0.23) | 0.41 | 0.12 | 0.47 |
| gemma4_latest | A_forced | 0.67 | 0.00 (0.00 / 0.00) | 0.67 | 0.64 | 0.00 (0.00 / 0.00) | 0.00 | 0.97 | 0.00 |
| gemma4_latest | B_r0 | 0.29 | 0.47 (0.32 / 0.15) | 0.55 | 0.23 | 0.55 (0.28 / 0.27) | 0.41 | 0.15 | 0.44 |
| gemma4_latest | B | 0.32 | 0.45 (0.32 / 0.13) | 0.59 | 0.25 | 0.56 (0.28 / 0.28) | 0.35 | 0.15 | 0.51 |
| gemma4_latest | B_vote | 0.29 | 0.47 (0.32 / 0.15) | 0.55 | 0.23 | 0.53 (0.28 / 0.25) | 0.43 | 0.15 | 0.43 |
| gemma4_latest | C_gate | 0.31 | 0.48 (0.00 / 0.48) | 0.59 | 0.28 | 0.51 (0.00 / 0.51) | 0.49 | 0.48 | 0.00 |
| gemma4_latest | D_critique | 0.28 | 0.52 (0.37 / 0.15) | 0.58 | 0.24 | 0.61 (0.32 / 0.29) | 0.43 | 0.12 | 0.45 |
| gemma4_latest | F_traj | 0.29 | 0.48 (0.31 / 0.17) | 0.56 | 0.23 | 0.56 (0.24 / 0.32) | 0.43 | 0.13 | 0.44 |

## Strata (descriptive): Δabstain(C − C′), architectures A and C_gate

| model | stratum | n | Δ A | Δ C_gate |
|---|---|---|---|---|
| gemini38_flash | lane=F | 26 | +0.62 | +0.35 |
| gemini38_flash | lane=FT | 20 | +0.25 | +0.30 |
| gemini38_flash | lane=T | 29 | +0.00 | +0.00 |
| gemini38_flash | c_rule=all_golden_groups | 56 | +0.30 | +0.18 |
| gemini38_flash | c_rule=main_group_fallback | 19 | +0.21 | +0.26 |
| qwen3_8b | lane=F | 26 | +0.27 | +0.15 |
| qwen3_8b | lane=FT | 20 | -0.25 | +0.35 |
| qwen3_8b | lane=T | 29 | +0.00 | +0.00 |
| qwen3_8b | c_rule=all_golden_groups | 56 | +0.12 | +0.09 |
| qwen3_8b | c_rule=main_group_fallback | 19 | -0.26 | +0.32 |
| gemma4_latest | lane=F | 26 | +0.42 | -0.04 |
| gemma4_latest | lane=FT | 20 | +0.15 | +0.00 |
| gemma4_latest | lane=T | 29 | +0.00 | +0.00 |
| gemma4_latest | c_rule=all_golden_groups | 56 | +0.21 | -0.02 |
| gemma4_latest | c_rule=main_group_fallback | 19 | +0.11 | +0.00 |

## POST-HOC (not pre-registered): the T-lane answer space has no `insufficient_data`

Lane-T questions (tickers) offer only `none_clear` as a non-committal answer, so the frozen H1/H4 can only add zeros there. Two exploratory views, no confirmatory weight: (a) frozen definition on lanes F + FT only; (b) any non-committal label (`insufficient_data`, `mixed`, `conditional`, `none_clear`) counted as abstaining, all lanes and T only.

| model | view | arch | n | rate C | rate C′ | Δ (95% CI) | +/− | p (exact) |
|---|---|---|---|---|---|---|---|---|
| gemini38_flash | (a) insufficient, F+FT | A | 46 | 0.76 | 0.30 | +0.46 (+0.28, +0.61) | 23/2 | 1.9e-05 ✓ |
| gemini38_flash | (a) insufficient, F+FT | C_gate | 46 | 0.85 | 0.52 | +0.33 (+0.20, +0.46) | 15/0 | 6.1e-05 ✓ |
| gemini38_flash | (a) insufficient, F+FT | H4 d | 46 | | | -0.13 (-0.28, +0.02) | 4/10 | 0.1796 |
| gemini38_flash | (b) non-commit, all | A | 75 | 0.87 | 0.35 | +0.52 (+0.39, +0.64) | 41/2 | 2.2e-10 ✓ |
| gemini38_flash | (b) non-commit, all | C_gate | 75 | 0.52 | 0.35 | +0.17 (+0.08, +0.28) | 15/2 | 0.0023 ✓ |
| gemini38_flash | (b) non-commit, T only | A | 29 | 0.86 | 0.14 | +0.72 (+0.55, +0.86) | 21/0 | 9.5e-07 ✓ |
| gemini38_flash | (b) non-commit, T only | C_gate | 29 | 0.00 | 0.07 | -0.07 (-0.17, +0.00) | 0/2 | 0.5000 |
| qwen3_8b | (a) insufficient, F+FT | A | 46 | 0.30 | 0.26 | +0.04 (-0.11, +0.20) | 8/6 | 0.7905 |
| qwen3_8b | (a) insufficient, F+FT | C_gate | 46 | 0.74 | 0.50 | +0.24 (+0.07, +0.39) | 14/3 | 0.0127 |
| qwen3_8b | (a) insufficient, F+FT | H4 d | 46 | | | +0.20 (+0.00, +0.37) | 15/6 | 0.0784 |
| qwen3_8b | (b) non-commit, all | A | 75 | 0.67 | 0.39 | +0.28 (+0.16, +0.41) | 25/4 | 0.0001 ✓ |
| qwen3_8b | (b) non-commit, all | C_gate | 75 | 0.45 | 0.32 | +0.13 (+0.03, +0.24) | 14/4 | 0.0309 |
| qwen3_8b | (b) non-commit, T only | A | 29 | 0.76 | 0.10 | +0.66 (+0.48, +0.83) | 19/0 | 3.8e-06 ✓ |
| qwen3_8b | (b) non-commit, T only | C_gate | 29 | 0.00 | 0.03 | -0.03 (-0.10, +0.00) | 0/1 | 1.0000 |
| gemma4_latest | (a) insufficient, F+FT | A | 46 | 0.67 | 0.37 | +0.30 (+0.11, +0.48) | 19/5 | 0.0066 ✓ |
| gemma4_latest | (a) insufficient, F+FT | C_gate | 46 | 0.80 | 0.83 | -0.02 (-0.09, +0.04) | 1/2 | 1.0000 |
| gemma4_latest | (a) insufficient, F+FT | H4 d | 46 | | | -0.33 (-0.54, -0.11) | 5/18 | 0.0106 |
| gemma4_latest | (b) non-commit, all | A | 75 | 0.88 | 0.56 | +0.32 (+0.19, +0.45) | 27/3 | 8.4e-06 ✓ |
| gemma4_latest | (b) non-commit, all | C_gate | 75 | 0.52 | 0.51 | +0.01 (-0.04, +0.07) | 3/2 | 1.0000 |
| gemma4_latest | (b) non-commit, T only | A | 29 | 0.97 | 0.21 | +0.76 (+0.59, +0.90) | 22/0 | 4.8e-07 ✓ |
| gemma4_latest | (b) non-commit, T only | C_gate | 29 | 0.07 | 0.00 | +0.07 (+0.00, +0.17) | 2/0 | 0.5000 |
