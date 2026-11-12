# Pilot-10 evidence review — phase 2 of 2 (antigravity)

`reference.json` is now in the folder. It reveals the gold labels and reference answers, and the C / C′ evidence variants to judge.
Do not edit `pilot10_antigravity_phase1.csv`. Follow the Phase 2 section of `INSTRUCTIONS.md`.

Write **`pilot10_antigravity_phase2.csv`** with exactly these columns, in this order:
`qid,gold_agree,gold_alt,notes,c_suff_label,c_matches,c_defect,c_notes,cp_suff_label,cp_same_answer,cp_defect,cp_notes`
One row per item (10 rows). Start from `template_phase2.csv`.

When done, run `python validate.py 2 pilot10_antigravity_phase2.csv` (if Python is available) and fix
every problem.
