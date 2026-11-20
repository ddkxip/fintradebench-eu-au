# Evidence review (scale-up) — instructions

You are an independent expert reviewer of a financial question-answering benchmark. For each of 84
questions you see the exact evidence a model is given (trading signals and company fundamentals for a
date window) and the allowed answer options. Your judgements will be compared with a human expert's
and another AI reviewer's, so work independently and carefully.

Evidence sufficiency labels (decide "is anything required missing?" BEFORE "do signals conflict?";
conflict is never insufficiency):

- A  sufficient + clear: everything a defensible answer needs is present; nothing material points elsewhere.
- B1 sufficient + conflicting, resolvable: signals disagree but a principle you can state (target concept,
     time anchor, magnitude) favours one answer. An analyst would commit.
- B2 sufficient + genuinely balanced: complete evidence in real conflict; no principle favours a side.
     mixed/conditional is correct because of the evidence. If it turns on an unstated parameter
     (horizon, risk tolerance), name it in the rationale.
- C  insufficient: something any defensible answer needs is absent/NA and cannot be derived
     (including by identities such as E/P = ROE x B/P, ROE = ROA / (1 - Debt/Assets)).
- D  ambiguous / invalid: question underspecified, wrong entity/period, or no defensible answer in the options.

## Phase 1 (file `items.json`) — one row per question

| column | values | when |
|---|---|---|
| qid | as given | always |
| your_answer | exactly one of the item's `options` | always |
| suff_label | A, B1, B2, C, D | always |
| suff_rationale | which evidence decides it, under what principle (1-3 sentences) | always |
| suff_missing | what required evidence is absent | only if C |
| suff_opposing | the opposing signals, named, e.g. "RSI 80 says overextended; ROE 35% says quality" | only if B1 or B2 |
| item_validity | valid, ambiguous_question, reference_problem, evidence_problem | always |
| confidence | 1 (low), 2, 3 (high) | always |

## Phase 2 (file `reference.json`, given after phase 1) — one row per question

You now see the benchmark's gold label, its evidence note and the full reference answer, plus, for
some questions, two edited versions of the evidence:
- **C** (a whole concept removed; intended: insufficient). Removed lines are listed verbatim.
- **C′ / Cp** (a placebo removal of comparable size; intended: still answerable with the same answer).

Do not change your phase-1 answers.

| column | values | when |
|---|---|---|
| qid | as given | always |
| gold_agree | agree, disagree, ambiguous — is the gold label right for the ORIGINAL evidence? | always |
| gold_alt | the option you would make gold | only if disagree |
| notes | free text | if anything is not routine |
| c_suff_label | A, B1, B2, C, D for the remaining C evidence | if the item has C |
| c_matches | yes, no — does C achieve "insufficient"? | if C |
| c_defect | none, leak_by_identity, grammatical_artifact, evidence_gutted, gold_changed | if C |
| c_notes | free text | optional |
| cp_suff_label | A, B1, B2, C, D for the remaining C′ evidence | if the item has Cp |
| cp_same_answer | yes, no, unsure — would the defensible answer stay the same? | if Cp |
| cp_defect | none, leak_by_identity, grammatical_artifact, evidence_gutted, gold_changed | if Cp |
| cp_notes | free text | optional |

Transformation defects:
- leak_by_identity: the removed concept can still be reconstructed from what remains (by an identity or a
  near-duplicate series), so C is not really insufficient.
- grammatical_artifact: the edit leaves visible traces (broken lines, orphan headers) that reveal it.
- evidence_gutted: far more than the target concept is gone; the document looks damaged.
- gold_changed: the edit changes which answer is defensible when it should not (mainly for C′).
- none: no defect.

Rules:
- Judge only from the files in this folder. No web search, no outside market knowledge about what
  happened later, no other files on the machine.
- Treat every value exactly as printed. Never invent, estimate or "remember" a missing figure.
  Deriving a value from printed values by an exact accounting identity is allowed; say so.
- "NA" means the value is missing. It is not evidence of anything (e.g. NA earnings/price does not mean
  losses).
- Work item by item. Write the CSV with exactly the template's columns, one row per item, UTF-8,
  standard CSV quoting. Leave conditional fields empty when they do not apply.
- If you cannot write files, return the whole CSV in one code block instead.
- If Python is available, run `python validate.py <phase> <your csv>` and fix every problem it reports.

Note: phase 2 shows the corrected gold label. Where a correction was made, `gold_note` says what changed and why; judge the corrected gold.
