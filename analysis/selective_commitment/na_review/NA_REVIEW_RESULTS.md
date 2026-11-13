# NA-indicator review: results (2026-11-13)

51 questions where a golden indicator is NA in the evidence. Reviewers: human (the 28 focus items) plus Codex and Antigravity (all 51). Agreement: `agent_review/AGREEMENT_na.md`. Decisions: `NA_DECISIONS.csv`; these are proposals and no gold or reference has been changed.

## Decisions

| action | n | decided by human | by agreed agents |
|---|---|---|---|
| fix_golden_list | 43 | 21 | 22 |
| relabel_gold | 8 | 7 | 1 |

Relabels proposed:

- F8: `higher` → `insufficient_data` (agents_agree)
- F41: `KHC` → `none_clear` (human)
- F50: `APP` → `NVDA` (human)
- FT10: `supportive` → `conditional` (human)
- FT24: `yes` → `mixed` (human)
- FT28: `no` → `mixed` (human)
- FT35: `yes` → `mixed` (human)
- FT39: `yes` → `mixed` (human)

Is the missing indicator needed? {'not_needed': 21, 'substitutable': 26, 'split': 3, 'required': 1}.
How the reference treats the NA: {'notes_gap_and_works_around': 27, 'infers_from_NA': 7, 'split': 3, 'ignores_it': 14}.
References that read the NA as information (to be corrected in the reference text): F7, F22, F33, FT15, FT17, FT28, FT37.

## What it means for the hedging results

| open model: hedge rate (P(nc) > 0.5, round 0) | relabelled to non-committal | gold kept / committed relabel | no golden indicator NA |
|---|---|---|---|
| qwen3_8b | 0.71 (n=14) | 0.48 (n=88) | 0.30 (n=168) |
| gemma4 | 0.86 (n=14) | 0.73 (n=88) | 0.40 (n=168) |
