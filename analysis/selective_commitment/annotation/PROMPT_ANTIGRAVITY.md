# Annotation task for Antigravity (Gemini)

You are an independent annotator. Read `ANNOTATOR_INSTRUCTIONS.md` in this folder
in full before starting, and follow it exactly.

Inputs (read-only): `batches/batch_01.jsonl` ... `batches/batch_08.jsonl`
(50 items each; 400 total). Full evidence per item, if you need it:
`annotation_evidence.jsonl` (look items up by `item_uid`).

Output: write **`responses/annotations_antigravity.csv`** with exactly the columns of
`templates/annotations_TEMPLATE.csv`, one row per `item_uid`, all 400 rows.

Constraints:
- Do not open any other file in the repository. In particular do not read
  `../data/`, `../matched_evidence_feasibility.csv`, other files in `responses/`,
  `review_data.json`, or anything under `results/` or `schemas/` -- they contain
  lane labels, gold labels or other annotators' work, and reading them would
  invalidate the agreement study.
- No web search. Judge from the question, reference answer and evidence only.
- Work batch by batch. After each batch, append its 50 rows to the output file
  so progress is not lost.
- When finished, run:
  `python ../make_annotation_package.py --validate responses/annotations_antigravity.csv`
  and fix every reported problem.
