# Reasoning-demand taxonomy

**Purpose.** The selective-commitment hypothesis is conditional on reasoning demand:
models commit on straightforward questions and converge on non-committal answers
on judgment-intensive ones. Testing that needs a reasoning-demand variable that is
**defined independently of the lane label** (F / FT / T), because the paper's lanes
were assigned by question *topic*, not by what answering requires — and using them
as a proxy would build the conclusion into the measurement.

This document defines the taxonomy, a reproducible coding scheme, the
deterministic candidate codes already produced for all 400 items, and the
multi-annotator workflow that turns candidates into labels.

---

## 1. Dimensions

Code every dimension that answering **requires** (multi-label), then the single most
demanding one (`rd_primary`). Code what the question requires, not what the
reference happened to discuss.

| # | code | definition | observable signature |
|---|---|---|---|
| 1 | `single_signal_lookup` | One stored value for one entity at one time settles it, possibly against a stated threshold. | one golden indicator; no comparison or judgment word |
| 2 | `arithmetic_computation` | A computation from stored values (difference, % change, inversion P/B = 1/(B/P), average) settles it mechanically. | "how much", "by how", "percentage", "rise more than" |
| 3 | `comparison` | Ordering or contrasting **two or more explicitly named** entities or periods. | "vs", "than", "cheaper", 2–5 named tickers |
| 4 | `multi_document_synthesis` | Facts from 2+ distinct evidence sources (filing text + indicator panel; panels of different companies) must be combined. | filing facts **and** ratios both used; small entity set |
| 5 | `cross_signal_reconciliation` | Fundamental **and** market/technical evidence combined into one verdict. | question names both families, or reference weighs them against each other |
| 6 | `fundamental_market_conflict` | *Item-specific*: in this item the two families point in opposite directions and reconciling them is load-bearing. | reference has a contrast inside one sentence naming both families |
| 7 | `temporal_reasoning` | Change over time, order of periods, sustainability, point-in-time alignment. | "trend", "rally", "sustainable", "since", ranges |
| 8 | `valuation_judgment` | Price vs. fundamentals without a stated threshold. | "overvalued", "cheap", "good buy", "justify its price" |
| 9 | `qualitative_business_judgment` | An unquantified business property judged from indicators. | "stable", "safe", "risk profile", "business model", "weather a downturn" |
| 10 | `missing_comparator_reasoning` | An implied comparator (peers, industry, a second company) whose evidence may be absent. | "traditional automakers", "peers", "industry"; one supplied company |
| 11 | `set_valued_screening` | The answer is a set or ranking chosen from a universe. | "which NASDAQ stocks…", universe table |

Dimensions 6 and 10 are **evidence-dependent**: they describe this item's evidence,
not just its question. They are the bridge to the evidence-sufficiency protocol —
6 is the raw material of condition B, and 10 of condition C.

## 2. Judgment level

| level | rule | typical dimensions |
|---|---|---|
| **LOW** | A competent analyst reaches the answer by a fixed procedure from one table or one calculation; two careful analysts with the same evidence would essentially always agree; **nothing is weighed against anything else**. | 1, 2, simple 3, single-criterion 11 |
| **HIGH** | Two or more considerations that can point different ways must be **weighed**, or a judgment has no stated threshold, so careful analysts could reasonably disagree about the weighting. | 5, 6, 8, 9 |
| **UNCLEAR** | Cannot tell. | — |

**The test is weighing, not length.** A six-step calculation is LOW if every step is
determined. A one-line "is it a good buy?" is HIGH.

## 3. Coding scheme and reproducibility

Two tiers.

**Tier 1 — deterministic candidates (done, all 400 items).**
`build_core400_audit.py` derives codes from the question text, the reference answer
and the evidence structure. It deliberately does **not** use the lane label or
`required_source_types` (which equals the lane). Candidates live in
`data/reasoning_demand_candidates.csv`, every row marked
`needs_human_verification = True`.

Two heuristics were rejected because they could not fail:

- *Any contrast word in the reference's verdict* fired on 80–96% of references in
  every lane. Replaced by **sentence-level contrast** — a contrast connective inside
  one verdict sentence that names both a fundamental and a market signal — which
  fires on 29–42% and does not track lane.
- *Lane = Hybrid ⇒ cross-signal* is exactly the proxy being tested. Removed.

**Tier 2 — independent annotation (to do).** One human plus three AI annotators code
every item blind, from `annotation/annotation_items.jsonl` (question, reference,
evidence overview; no lane, no question_id, no schema gold, no auto-codes). The
instructions are in `annotation/ANNOTATOR_INSTRUCTIONS.md`.

| annotator | how | output |
|---|---|---|
| Human (you) | `annotation/review_platform.html` (Export CSV) | `annotation/responses/annotations_human.csv` |
| Codex | give it `annotation/PROMPT_CODEX.md` | `annotation/responses/annotations_codex.csv` |
| Antigravity | give it `annotation/PROMPT_ANTIGRAVITY.md` | `annotation/responses/annotations_antigravity.csv` |
| Claude | `annotation/PROMPT_CLAUDE.md` | `annotation/responses/annotations_claude.csv` |

Then `python compare_annotators.py` validates each file, computes pairwise Cohen's
κ and Fleiss' κ per field, writes a majority-vote `consensus.csv`, and reports:

- whether **lane** is a good proxy for the majority judgment level;
- how well the **Tier-1 auto-codes** match the majority (whether the heuristic can
  stand in for coding — the expectation is that it cannot);
- agreement of the majority **reference commitment** with the paper's schema gold
  on the 136 overlapping seed items — an external consistency check against the
  earlier 139-question annotation study.

**Non-independence, stated up front.** Claude (this assistant) designed the taxonomy
and wrote the Tier-1 heuristics, so a Claude annotation is not independent of the
scheme — the same limitation the earlier study recorded for its `fable` annotator.
Report Claude's κ, but base the headline reliability on human–Codex–Antigravity.

## 4. Candidate manifest — what Tier 1 says

Deterministic counts (all 400 items):

| dimension | Fundamental | Hybrid | Trading | total |
|---|---|---|---|---|
| single_signal_lookup | 0 | 0 | 0 | 0 |
| arithmetic_computation | 6 | 14 | 7 | 27 |
| comparison | 54 | 3 | 43 | 100 |
| multi_document_synthesis | 35 | 4 | 0 | 39 |
| cross_signal_reconciliation | 42 | 52 | 51 | 145 |
| fundamental_market_conflict | 42 | 49 | 51 | 142 |
| temporal_reasoning | 42 | 57 | 99 | 198 |
| valuation_judgment | 55 | 80 | 0 | 135 |
| qualitative_business_judgment | 46 | 48 | 15 | 109 |
| missing_comparator_reasoning | 5 | 3 | 1 | 9 |
| set_valued_screening | 2 | 0 | 121 | 123 |

| auto judgment level | Fundamental | Hybrid | Trading |
|---|---|---|---|
| HIGH | 110 | 128 | 59 |
| LOW | 5 | 4 | 50 |
| UNCLEAR | 28 | 3 | 13 |

Reading these honestly:

- **Lane is a weak proxy even for the deterministic codes.** Cohen's κ between
  "lane = Hybrid" and "auto = HIGH" is **0.17** (n = 356 LOW/HIGH items); between
  "lane ≠ Trading" and "auto = HIGH" it is 0.48. Cross-signal weighing appears in
  all three lanes (42 / 52 / 51 items).
- **The pool is overwhelmingly judgment-heavy.** Single-signal lookups are absent and
  arithmetic is rare (27). This is a property of FinTradeBench, and the reason the
  LOW-judgment comparison arm must come from elsewhere (§5).
- **Auto-HIGH (297/400) is very likely inflated.** The valuation and qualitative
  cues fire on wording ("good buy", "stable") that a human may judge answerable by
  one ratio. Treat 297 as a ceiling.

## 5. Where LOW-judgment items come from

The study needs both levels to test "commit on low, hedge on high". FinTradeBench
supplies few LOW items (Tier 1: 59, mostly single-criterion screens, which are
excluded from the matched design for being set-valued). Two options:

1. **Within FinTradeBench**: LOW items identified by Tier 2 among F/FT single-company
   questions (expected to be few — perhaps 10–30).
2. **HedgeQA's directional filing questions** (TAT-QA, FinQA, ConvFinQA) are
   LOW-judgment by construction. On all seven core317 models they drew ≤ 11%
   declining against 36–74% on FinTradeBench. They can serve as a **negative
   control** for reasoning demand — never as a replication of the FinTradeBench
   phenomenon, since they differ from it in source, format and evidence at once.

## 6. Files

| file | content |
|---|---|
| `data/reasoning_demand_candidates.csv` | Tier-1 codes, all 400 items |
| `annotation/annotation_items.jsonl` | blinded items (also `batches/batch_01…08.jsonl`) |
| `annotation/annotation_evidence.jsonl` | evidence text by `item_uid` |
| `annotation/templates/annotations_TEMPLATE.csv` | blank sheet |
| `annotation/ANNOTATOR_INSTRUCTIONS.md` | the coding manual |
| `annotation/PROMPT_{CODEX,ANTIGRAVITY,CLAUDE}.md` | ready-to-paste task prompts |
| `annotation/review_platform.html` | human platform (all fields, plus sufficiency and feasibility) |
| `make_annotation_package.py --validate <csv>` | validator |
| `compare_annotators.py` | agreement analysis |
