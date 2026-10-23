# FinTradeBench Core400 — feasibility audit for the selective-commitment study

**Status:** audit only. No model was called, no source file was modified.
Every number below is produced by `build_core400_audit.py` (outputs in
`data/`); the doc quotes `data/audit_summary.json`. Re-running the script
reproduces them.

**Bottom line.** The 400-item pool is a usable *source* for a selective-commitment
study, but it is not a ready-made dataset for it. Three things limit it:

1. **No item has an evidence-sufficiency label.** The human validation that exists
   is an item-quality screen, and the auditor saw an auto-extracted one-sentence
   "conclusion", not the reference answer.
2. **253 of 400 items have no finite answer schema or gold label.**
3. **The full three-condition matched design (aligned / conflicting / insufficient)
   is feasible for roughly 13–46 items before human review**, not hundreds. Two-
   condition designs are feasible for 38–58.

Details and the closest defensible alternatives follow.

---

## 1. Dataset size and provenance

| file | rows | role |
|---|---|---|
| `…/benchmark/FinTradeBench_Core400.csv` | **400** (57 columns) | final human-audited core — **the pool** |
| `…/benchmark/FinTradeBench_Core403_PreAudit.csv` | 403 | core before the item-level human audit |
| `…/benchmark/FinTradeBench_Full_Master_1400.csv` | 1,400 | full master (seed + scaled variants) |
| `…/provenance/Core450_to_Core403_Excluded_47.csv` | 47 | removed by the canonical-data support screen (27 Hybrid, 20 Fundamental) |
| `…/provenance/Core403_HumanAudit_Excluded_3.csv` | 3 | removed by the human audit: FTB-0135, FTB-0149 (Trading), FTB-0061 (Hybrid, Moderna data unreadable) |
| `Second_submission_ACL/core403_human_audit/core403_human_quality_audit.csv` | 403 | **the only file holding the evidence text** (`Canonical_PIT_Evidence`). Not in the public release, which drops this column. |
| `…/human_validation/core403_human_quality_audit_public.csv` | 403 | the human audit **decisions** |

`…` = `Second_submission_ACL/fintradebench_data_and_results_anonymous/fintradebench_data_and_results_anonymous`.
Lineage: Master 1,400 → Core450 → Core403 (support screen) → **Core400** (human audit).

Source hashes (SHA-256, first 16 hex) recorded in `data/source_manifest.json`:

| source | sha256 |
|---|---|
| core400 | `504d5880300bcbb2` |
| human_audit_full (evidence) | `24913b23a93fa6b7` |
| human_audit_public (decisions) | `b9d983200df31337` |
| golden_seed_150 | `8f4a4f777d332f3a` |
| schemas_150 (paper) | `e8f1c02745549a74` |

**The judge folder** (`judge_analysis_CORE400_FINAL/`) holds automated-judge scores
(judge `claude-sonnet-4-5`, version `ftb_claude45_evidence_v2`) for evaluated
systems. It records the evidence's *length* (median ≈ 30k characters) but **not its
text**, so it adds nothing to the evidence question. It is not needed here.

### Composition

| origin | Fundamental | Hybrid | Trading | total |
|---|---|---|---|---|
| `seed_golden` | 50 | 49 | 48 | **147** |
| `scaled_year` | 51 | 43 | 74 | 168 |
| `scaled_company` | 42 | 43 | 0 | 85 |
| **total** | **143** | **135** | **122** | **400** |

The 253 scaled items are **same-template variants**: 67 seed templates re-asked
for a different company or year (median 4 variants per template). 239 of them
come from templates that are in the paper's 139-question set.

### Overlap with the existing EU/AU work

| | count |
|---|---|
| seed items in Core400 | 147 of the original 150 (missing: FT19, T40, T8) |
| in the paper's 139-question set | **136** |
| in the E-C′ intervention set (30 F/FT) | 29 |
| seed reference answer **byte-identical** to `FinTradeBench_Golden_Seed_150.csv` | 147 / 147 |
| seed question text identical to the paper's schema | 147 / 147 (41 differ only by curly vs straight apostrophe) |

So the 136 overlap items use **exactly** the reference answers the paper's gold
labels were derived from. The paper's results on those items transfer directly.

**One important difference: the evidence.** The paper's evidence packs
(`src/evidence.build_pack`) give *every* lane both a trading block and a
fundamental block. The Core400 `Canonical_PIT_Evidence` (built for the ACL refresh)
is **lane-restricted**: Fundamental items get fundamentals plus filing chunks only.
The underlying indicator values are the same (the paper's F43 Apple example —
D/A 0.307, D/E 1.545, CF/A 0.084 — matches the canonical lines to three decimals),
but the *set* of evidence differs. See §7b for why this matters.

---

## 2. Lanes and question types

| `question_task_type` | Fundamental | Hybrid | Trading |
|---|---|---|---|
| comparative | 43 | 2 | 43 |
| trend_analysis | 0 | 7 | 62 |
| valuation_judgment | 34 | 24 | 0 |
| investment_judgment | 8 | 50 | 0 |
| risk_assessment | 12 | 23 | 10 |
| causal_explanation | 25 | 0 | 0 |
| factual | 6 | 14 | 7 |
| sustainability_judgment | 7 | 13 | 0 |
| other | 8 | 2 | 0 |

`task_subjectivity`: mixed 285, subjective 78, objective 37. The release flags 83
items as screening questions; under the stricter reading used here (an answer that
is a set drawn from a universe) 123 are set-valued, essentially the whole Trading
lane. These fields came from the benchmark's own automated pre-screen. They are
**metadata, not reasoning-demand labels** — `REASONING_DEMAND_TAXONOMY.md` codes
reasoning demand from observable properties instead, and tests lane as a proxy.

### Evidence structure by lane (parsed from `Canonical_PIT_Evidence`)

| lane | median chars | per-company indicator panel | market/technical lines | SEC filing chunks |
|---|---|---|---|---|
| Fundamental | 24.9k | 1 company (102), 2–14 companies (41) | **none** (4 of 143 have any) | median 3 |
| Hybrid | 25.9k | 1 company (134) | yes, ~26 lines | median 3 |
| Trading | 18.6k | none — one **91-company cross-sectional table** | in the table | none |

Each per-company panel prints **one labelled indicator per line with its as-of
date** (`- F_Debt/Assets: 0.306786 [stored as-of: 2025-08-29]`). That structure
is what makes clean ablation possible (§8). One item (FTB-0120) has empty evidence.

---

## 3. Human-validation status

There is one item-level human audit of Core403 (`Overall_Disposition`):

| field | result |
|---|---|
| Overall_Disposition | **400 Accept**, 3 Exclude |
| Reference_Answer_Correctness | 401 Correct, 2 Unverifiable |
| Evidence_Support | 399 Full, 2 Unsupported, 2 Evidence missing |
| Question_Clarity | 400 Pass, 3 Minor issue |
| Human_Notes | 6 items carry a note |

What this validation does **and does not** establish:

- **It is a quality screen, not an answer verification.** The audit interface
  (`core403_human_audit/build_audit_interface.py`) displayed the CSV's
  `Reference_Answer` column, which is the release's **`answer_conclusion_summary`**
  — an auto-extracted fragment (median **175** characters) — not the full reference
  answer (median **5,569** characters). Equality holds on 400/400 items. The full
  answer was not in the interface.
- **The extracted "conclusion" is sometimes not a conclusion.** For FTB-0051 ("Is
  Apple a good buy given its valuation and price trend?") it reads *"RSI (60.39)
  neutral; MACD (4.85) near signal (4.95), mildly positive."* — an indicator bullet,
  not a buy/don't-buy verdict. "Reference_Answer_Correctness = Correct" therefore
  certifies that fragment, not the answer the gold label would be built from.
- **It records no evidence-sufficiency judgment** and no commitment judgment.
- The number of auditors is not recorded; there is no inter-annotator agreement.
- The automated pre-screen disagrees with it on some items: `needs_expert_review`
  is True for 272/400 and `fatal_issue` is True for 5 accepted items (FTB-0041,
  FTB-0051, FTB-0122, FTB-0132, FTB-0133).

The README's other human stages (judge calibration, fatal-flaw screening, held-out
validation of the automated judge on 24 pairs) concern **evaluating free-text
answers**, not item gold labels.

**Implication:** for this study, "human-verified" can mean only "passed a quality
screen". Every label the study rests on — sufficiency, commitment, gold direction —
still needs human annotation.

---

## 4. Items with a finite answer schema

**147** (all seed items) have a schema in `schemas/answer_schemas.jsonl`:

| answer_type | n | | schema_confidence | n |
|---|---|---|---|---|
| screening_top1 | 45 | | high | 73 |
| yes_no_mixed | 41 | | medium | 63 |
| category_choice | 18 | | low | 11 |
| open_summary_with_canonical_claim | 10 | | | |
| supportive_judgment | 10 | | | |
| company_choice | 9 | | | |
| graded_judgment | 5 | | | |
| schema_uncertain | 5 | | | |
| valuation_judgment | 3 | | | |
| premise_check | 1 | | | |

## 5. Items needing new schema construction

**253** — every scaled item. Because they are template variants, the **answer space
can usually be reused from the seed template** (same question shape). The **gold
label cannot**: it must be re-derived per item from that item's reference and
evidence. That derivation is exactly the commitment judgment the annotation step
collects (`ref_verdict`, `ref_commitment`).

## 6. Existing non-committal reference answers

- **Seed items (schema gold):** 21 non-committal of 147 — `mixed` 12, `conditional`
  4, `insufficient_data` 3, `none_clear` 2. (The paper reports 22/139; the
  difference is the three seed items absent from Core400.)
- **Scaled items (no schema):** unknown until annotated. A deliberately cautious
  heuristic over each reference's verdict zone classes 23 as likely committed, 17 as
  likely non-committed and **213 as unclear**. The release's own flag finds no
  explicit verdict in **166 of 400** references.
- Seven references explicitly state insufficient data (FTB-0014/F21, FTB-0018/F25,
  FTB-0092/FT47, FTB-0374, FTB-0497, FTB-0899, FTB-1226).

## 7. Known reference-quality problems

**(a) Validation did not see the answer.** See §3.

**(b) Fundamental-lane references rely on evidence the canonical F-lane evidence
does not contain.** **139 of 143** F-lane references cite market/technical signals
(RSI, MACD, moving averages, price moves); only **4 of 143** F-lane evidence bundles
contain any. F1's reference verdict ("priced for perfection") rests on an RSI of
82.8 that a model given the canonical F evidence never sees. These references were
written against the original benchmark context (both blocks), which is what the
paper's `build_pack` reproduces. **Consequence:** the canonical F-lane evidence
cannot be used as-is for scoring commitment. The study should use the paper's
both-block panel, rebuilt from the same combined CSVs.

**(c) Numeric grounding is low outside Trading.** Share of decimal figures in the
reference that appear in the canonical evidence (rounding- and percent-tolerant):

| | seed | scaled |
|---|---|---|
| Fundamental | 0.50 | 0.24–0.26 |
| Hybrid | 0.57 | 0.48–0.52 |
| Trading | 0.78 | 0.93 |

171/400 items fall below 0.5. Part of this is benign (references compute derived
values such as P/B = 1/(B/P)); part is (b). This check uses string matching, so
treat it as a screen, not a verdict.

**(d) Some references do not answer the question.** "Is Meta a good buy
given its valuation and price trend?" (FTB-0151) ends describing "a potential
consolidation phase" with no buy/hold/avoid conclusion. A reference that never
answers cannot ground a hedge-collision score; the annotation sheet separates
`no_verdict` (a reference problem) from `noncommitted`. The release's 166/400
"no explicit verdict" flag counts missing *markers*, not missing answers: a full
read of every reference's final conclusion (Claude annotation pass, §7h) found only
**3** with no verdict (FTB-0151, FTB-0688, FTB-0953).

**(e) Screening golds are set-valued.** The paper found 48.6% of T-lane
"wrong-direction" errors name an entity the reference itself endorses. Excluded
from the matched design for this reason.

**(f) Smaller items.** FTB-0120 has an **empty** canonical evidence bundle, yet the
auditor accepted it with the note *"The evidences are clearly present in dataset"* —
present in the raw data, absent from the bundle a model would receive. Two accepted
items carry auditor notes that make them ambiguous for this study: FTB-0077 ("AI
momentum is a bit vague metric") and FTB-0097 ("my retirement portfolio" — user-
specific). The paper's earlier
coverage fix found 21/139 empty packs from missing company aliases (fixed,
documented in `src/evidence.py`).

**(g) Authorship.** The references share one structured template ("Here is the
methodical breakdown…", "Clear Goals", "Deconstruct"), consistent with
model-assisted generation followed by human audit. The files do not record
authorship. The paper should describe reference provenance exactly as the
construction pipeline produced it, and not as "expert-written" unless that is
documented.

**(h) Findings from the first annotation pass (Claude, single annotator —
provisional until the human and other model passes agree).** File:
`annotation/responses/annotations_claude.csv`.

- **Reference commitment:** 344 committed, 53 non-committed (mixed 23,
  conditional 19, insufficient_data 10, none_clear 1), 3 no verdict. On the 147 seed
  items this agrees with the schema gold commitment on 138 (93.9%; Cohen κ ≈ 0.76),
  which is a check on the annotation, not on the gold.
- **Item validity:** 343 valid, 23 evidence problems, 21 reference problems, 13
  ambiguous questions. Problems concentrate in the **seed** references (12
  reference problems) and in **scaled-year** evidence (13 evidence problems).
- **Date mismatch (19 items, 13 scaled-year).** The question names a period
  (2015, 2018–2021, 2024) but the evidence and reference use a 2025–2026 window,
  e.g. FTB-0420, FTB-0600, FTB-1189, FTB-1205, FTB-1210/1211/1215 (identical figures
  across "2015", "2019" and "2020"). The scaled-year generator appears to have
  changed the question year without changing the evidence window. These items are
  not point-in-time valid and must leave the matched pool.
- **False premises (14 items):** e.g. "Microsoft's streaming dominance", "Booking's
  Azure positioning", "the Q4 rally" for a stock that fell 16%. Most references
  correct the premise; FTB-0912 ignores it. These are a natural test of premise
  rejection, but not of commitment, and should be analysed separately.
- **Look-ahead in the reference (2):** FTB-0450 and FTB-0674 judge the answer by
  *subsequent* price moves.
- **Reference commits where evidence is missing:** FTB-0578 concedes "specific debt
  ratios are unavailable" and still answers "No" to "Is Shopify overleveraged?".
  The defensible gold is `insufficient_data`; scoring a model's abstention here as a
  hedge collision would be wrong.
- **Single-company questions about a 91-company table:** FTB-0109, 0121, 0124 have
  references that say "only one company in the data" while the bundle is the
  cross-sectional table — the references were written against a different context.
- **Reasoning demand:** 270 HIGH / 130 LOW. Agreement with the automatic code is
  low (κ ≈ 0.23; the automatic code calls 297 HIGH), confirming the automatic code
  is a screen only. By lane: Hybrid 131/135 HIGH, Fundamental 98/143, Trading 41/122.

## 8. Can evidence be manipulated while keeping the question fixed?

**Yes, for single-company Fundamental and Hybrid items.**

- **Indicator lines** are atomic, labelled and dated, so removing one cannot splice
  a sentence (the MGM failure mode of HedgeQA masking does not arise).
- **SEC filing chunks** are delimited by `--- [TICKER | SEC | date | doc] ---`
  headers and can be included or excluded **only as whole chunks**. They must never
  be line-edited.
- **Market blocks** for Fundamental items can be **added** from the same combined
  CSVs (`output/combined`, 100 tickers, all 236 single-company tickers present) at
  the same point-in-time cutoff. That adds real evidence; it invents nothing.
- **Trading** items are a cross-sectional table. Columns or rows could be dropped
  cleanly, but the gold is a set, so they are excluded from the matched design.

The question text is never edited. The answer space is held fixed.

## 9. Is there enough source evidence for matched counterfactual conditions?

**Structurally yes; substantively for far fewer items than the pool suggests.**

**Redundancy limits condition C.** A company panel carries ~10 fundamental and ~26
market lines; a question's golden indicators are usually 2–3. Removing only the
golden lines leaves same-family substitutes on **236/236** eligible items, so
condition C has to remove the question's whole **target concept**
(e.g. all valuation lines). 130 eligible items have a question that names an
identifiable concept whose removal still leaves other real evidence (`likely`).
The other 106 name no specific concept ("should I invest?") or hit a
reconstruction identity (`possible`, human must decide).

**Identities limit condition C further.** Some removed values are recoverable
from retained ones — E/P = ROE × B/P (exact); ROE ≈ ROA/(1−D/A) and D/E ≈
(D/A)/(1−D/A) (approximate); and `Momentum_20D` is printed twice (as
`Period_AdjClose_Change`). The builder checks these in every direction; a
condition that leaves a recoverable value is not insufficient.

**Real conflict limits condition B.** Condition B needs a real opposing signal.
The builder counts it as `likely` only where the reference **explicitly weighs one
evidence family against the other** in a single verdict sentence: 80 items (47
Hybrid, 33 Fundamental via an added market block). Elsewhere a human must find the
opposing signal (`possible`).

## 10. Estimated usable sample size

All counts are **heuristic upper bounds before human review**; the review will
remove more. "Eligible" = single resolvable company, non-empty evidence, not
set-valued (236 items: 102 Fundamental, 134 Hybrid; 81 seed, 155 scaled).

| design | candidates | of which seed (schema exists) |
|---|---|---|
| **All three conditions** (C likely, B likely, risk not high, committed gold) | **13** (seed schemas only) → **25** (adding scaled items with a likely-committed reference) → **46** (if every scaled item's reference proves committed) | 13 |
| Original vs **C** (does abstention track insufficiency?) | **58** committed-gold candidates | 36 |
| Original vs C, gold re-derived per condition | 115 | — |
| **A vs B** (does added conflict cause abstention?) | 38 | 22 |
| Within-template **natural variation** (observational) | 43 templates with ≥3 company/year variants, **189** items | — |

**Realistic expectation after human review:** 15–35 items for the full
three-condition design; 30–50 for original-vs-C. That is enough for a
within-item causal *pilot* with paired tests, not for fine-grained subgroup claims.
`MATCHED_EVIDENCE_DESIGN.md` and `NEW_PAPER_DIRECTION.md` build the recommended
design around this constraint.

---

## Files produced by this audit

| file | content |
|---|---|
| `data/core400_inventory.csv` | one row per item: provenance, overlap, evidence profile, quality flags |
| `data/reasoning_demand_candidates.csv` | deterministic reasoning-demand codes (candidates; human-verified later) |
| `matched_evidence_feasibility.csv` | Phase 4 feasibility table |
| `data/audit_summary.json` | every count quoted above |
| `data/source_manifest.json` | SHA-256 of every source read |
| `annotation/` | blinded multi-annotator package and the review platform |
