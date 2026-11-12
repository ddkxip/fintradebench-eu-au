# NA-indicator review — phase 2 of 2 (codex)

`reference.json` is now in the folder. It reveals the gold labels and reference answers, and where the missing values sit in the source data.
Do not edit `na_codex_phase1.csv`. Follow the Phase 2 section of `INSTRUCTIONS.md`.

Write **`na_codex_phase2.csv`** with exactly these columns, in this order:
`qid,gold_ok,ref_uses_na,action,gold_alt,notes`
One row per item (51 rows). Start from `template_phase2.csv`.

When done, run `python validate.py 2 na_codex_phase2.csv` (if Python is available) and fix
every problem.
