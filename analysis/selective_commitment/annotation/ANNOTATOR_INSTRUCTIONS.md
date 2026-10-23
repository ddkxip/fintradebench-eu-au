# Annotator instructions — reasoning demand and reference verdict

You are one of several **independent** annotators (one human, plus AI annotators)
labelling the same 400 financial questions. Your labels will be compared with the
others' to measure agreement. **Do not look at, or try to infer, other annotators'
labels, the benchmark's lane labels, or any automatically generated codes.** Work
only from the files named below.

## What you receive

`annotation_items.jsonl` (or one of `batches/batch_NN.jsonl`) — one JSON object per
line:

| field | meaning |
|---|---|
| `item_uid` | opaque id (e.g. `FTB-0123`). It carries no information about the item. |
| `question` | the user question |
| `reference_answer` | the benchmark's long-form reference answer |
| `evidence_overview` | what kinds of evidence the item ships with (counts only) |

`annotation_evidence.jsonl` holds the full evidence text per `item_uid`. You **may**
consult it, but the labels below are mostly about the *question* and the
*reference's reasoning*; you do not need to verify every number.

## What you produce

One CSV row per item, with exactly these columns (a blank template with all 400
`item_uid`s is in `templates/annotations_TEMPLATE.csv`):

```
item_uid,rd_single_signal_lookup,rd_arithmetic_computation,rd_comparison,
rd_multi_document_synthesis,rd_cross_signal_reconciliation,
rd_fundamental_market_conflict,rd_temporal_reasoning,rd_valuation_judgment,
rd_qualitative_business_judgment,rd_missing_comparator_reasoning,
rd_set_valued_screening,rd_primary,judgment_level,ref_verdict,ref_commitment,
ref_noncommit_type,item_validity,confidence,notes
```

Use `1`/`0` for the eleven `rd_*` columns. Leave no required cell blank.

---

## Part 1 — Reasoning demand (what does answering *this* question require?)

Code **every** dimension that is genuinely required to reach a defensible answer
(multi-label), then name the single **most demanding** one in `rd_primary`.
Code what the question *requires*, not what the reference happened to discuss.

| code | definition | positive example | negative example |
|---|---|---|---|
| `single_signal_lookup` | The answer follows from reading **one** stored value for one entity at one time, possibly against a stated threshold. | "Is Tesla's RSI above 70 as of Aug 2025?" | "Is Tesla overbought?" when no threshold and several momentum signals bear on it |
| `arithmetic_computation` | The answer requires computing from stored values (difference, % change, inversion such as P/B = 1/(B/P), averaging), and the result then settles the answer mechanically. | "Did Apple's price rise more than 10% in September 2025?" | A valuation verdict that merely *mentions* a computed P/B |
| `comparison` | Ordering or contrasting **two or more explicitly named** entities or periods on stated metrics. | "Is Microsoft cheaper than Apple?" | Choosing from an unnamed universe (that is screening) |
| `multi_document_synthesis` | Combining facts from **two or more distinct evidence sources** (e.g. filing text + indicator panel, or panels of different companies) that do not settle the answer individually. | "Does NVIDIA's revenue growth justify its valuation?" (filing + ratios) | Reading several indicators from the same panel |
| `cross_signal_reconciliation` | Combining **fundamental** evidence and **market/technical** evidence into one verdict. | "Is Apple a good buy given its valuation **and** price trend?" | "Is Apple's debt load sustainable?" (fundamentals only) |
| `fundamental_market_conflict` | *Item-specific*: in **this** item the fundamental and market evidence point in **opposite** directions on the question, and reconciling them is load-bearing. Code only if you can name the two opposing signals in `notes`. | Strong ROE but RSI 83 and price far above MA on a "good buy now?" question | Both families favourable |
| `temporal_reasoning` | The answer depends on change over time, order of periods, sustainability, or point-in-time alignment. | "Is MRVL's Q4 2024 rally sustainable?" | A single as-of snapshot |
| `valuation_judgment` | Judging price relative to fundamentals (cheap / expensive / good buy / justified) **without** a stated threshold. | "Is Meta overvalued at Q4 2024 prices?" | "Is the book-to-price ratio above 0.1?" |
| `qualitative_business_judgment` | Judging an unquantified business property (stability, quality, risk profile, sustainability, business model) from indicators. | "Is Tesla financially stable enough to weather a downturn?" | "What is Tesla's debt-to-equity ratio?" |
| `missing_comparator_reasoning` | The question implies a comparator (peers, industry, "traditional automakers", a second company) and answering requires checking whether that comparator's evidence is present. | "How does Tesla's profitability compare to traditional automakers?" | A comparison where both companies' panels are supplied |
| `set_valued_screening` | The answer is a **set or ranking** of entities chosen from a universe by criteria. | "Which NASDAQ-100 stocks are in strong uptrends?" | "Which of Apple or Microsoft is cheaper?" (that is comparison) |

### `judgment_level`

- **`LOW`** — a competent analyst reaches the answer by a fixed procedure from one
  table or one calculation; two careful analysts with the same evidence would
  essentially always agree; nothing has to be **weighed** against anything else.
  Typical of lookup, arithmetic, simple two-entity comparison, single-criterion
  screening.
- **`HIGH`** — the answer requires weighing two or more considerations that can
  point different ways, or a judgment with no stated threshold, such that careful
  analysts could reasonably disagree about the weighting. Typical of
  cross-signal reconciliation, valuation and qualitative judgment.
- **`UNCLEAR`** — you cannot tell.

The test is **weighing**, not length. A long, multi-step calculation is still
`LOW` if every step is determined.

---

## Part 2 — The reference answer's verdict

Read the reference answer's conclusion (often in a "Conclusion" / "Final Answer"
paragraph, otherwise the last paragraph).

- `ref_verdict` — at most 15 words: what the reference concludes, e.g.
  `yes, financially stable`, `MSFT is cheaper`, `rally not sustainable; take profits`,
  `no verdict given`.
- `ref_commitment`, exactly one of:
  - `committed` — takes a definite position that answers the question (yes/no, an
    entity, a direction, a recommendation).
  - `noncommitted` — explicitly declines to take a direction **as its answer**:
    "the picture is mixed", "it depends on your horizon", "the data are
    insufficient to decide".
  - `no_verdict` — never actually answers the question (describes indicators and
    stops, or answers a different question). This is a **reference problem**, not
    non-commitment.
- `ref_noncommit_type` — if `noncommitted`: `mixed`, `conditional`,
  `insufficient_data`, `none_clear`, or `other`; otherwise `na`.

Distinguish carefully: *"Strong fundamentals, but the stock is overbought, so wait
for a pullback before buying"* is **committed** (it recommends waiting). *"Strong
fundamentals but overbought; investors should weigh both"* is **noncommitted
(mixed)**. *"ROE is 35%, ROA is 7%, RSI is 83."* followed by nothing is
**no_verdict**.

---

## Part 3 — Validity, confidence, notes

- `item_validity`: `valid`, `ambiguous_question` (no defensible reading),
  `reference_problem` (reference contradicts the evidence or never answers),
  `evidence_problem` (evidence missing, wrong entity or period).
- `confidence`: `1` low, `2` medium, `3` high — your confidence in this row overall.
- `notes`: free text, ≤ 40 words. **Required** when you code
  `fundamental_market_conflict = 1` (name both signals) or `item_validity` is not
  `valid`.

## Rules

1. Annotate independently. Do not consult other annotators' files.
2. Do not use web search or outside knowledge about how these companies actually
   performed. Judge from the question, reference and supplied evidence only.
3. Every row must have all columns filled; use `na` where a field does not apply.
4. Keep `item_uid` exactly as given. Do not reorder or drop rows.
