# NA-indicator review — instructions

You are an independent expert reviewer of a financial question-answering benchmark. Each of these
questions lists "golden indicators": the evidence the benchmark says the answer rests on. In every item
here, at least one golden indicator is printed as **NA** (missing) in the evidence the models see.
Models hedge far more on these items. Decide whether hedging could be right, and whether the item
needs repair. Your judgements will be compared with a human expert's and another AI reviewer's.

Dataset fact: F_Earnings/Price and F_Forecast Earnings/Price are empty in every source file of this
dataset (all 100 tickers), so they are NA wherever they appear. E/P can sometimes be derived as
ROE x Book/Price from printed values.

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
| na_needed | required (no defensible answer without it), substitutable (other printed evidence does the same job), not_needed (decidable without it) | always |
| na_substitute | which printed evidence substitutes, e.g. "ROE and B/P give E/P" | only if substitutable |
| suff_label | A, B1, B2, C, D for the evidence as printed | always |
| your_answer | exactly one of the item's `options` | always |
| rationale | which evidence decides it; what the NA blocks (1-3 sentences) | always |
| confidence | 1 (low), 2, 3 (high) | always |

## Phase 2 (file `reference.json`, given after phase 1) — one row per question

You now see the gold label, the gold evidence note, the full reference answer, and for each NA cell
where the nearest non-missing value sits in the source data (dates only). Do not change phase-1 answers.

| column | values | when |
|---|---|---|
| qid | as given | always |
| gold_ok | yes, no, partly — is the gold label defensible on the evidence as printed? | always |
| ref_uses_na | ignores_it, notes_gap_and_works_around, infers_from_NA (treats NA as information, e.g. "NA means losses"), cites_a_value (quotes a number the evidence does not contain) | always |
| action | keep, fix_golden_list (gold stands but the NA indicator should not be listed as golden), relabel_gold, repair_evidence (source has the value near the window; not possible if the column is empty dataset-wide), drop_item | always |
| gold_alt | the option you would make gold | only if relabel_gold |
| notes | free text | if anything is not routine |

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
