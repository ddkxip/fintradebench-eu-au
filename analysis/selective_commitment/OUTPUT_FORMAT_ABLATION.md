# Output-format ablation — does the answer schema supply a "hedge button"?

**Question.** Are models hedging because the evidence is hard, or because our answer
schema offers an attractive non-committal option? Every FinTradeBench schema exposes
labels such as `mixed`, `conditional`, `none_clear` and `insufficient_data`. If
those labels themselves pull answers toward them, part of the "hedge collision"
the paper reports is a property of the **instrument**, not the model.

**Motivation.** Machcha et al. (EACL 2026) find, in medical multiple-choice QA, that
**adding** an explicit abstention option raises abstention far more than input
perturbations do (see `RELATED_WORK_SELECTIVE_COMMITMENT.md`). They want *more*
abstention; our problem is the opposite — evasive non-commitment where the evidence
supports a decision. This ablation reverses their manipulation: **remove** the
abstention option and ask (i) whether models then commit, and (ii) whether they
commit **correctly**.

**Status:** design only. Nothing has been run.

---

## 1. Conditions

Everything except the final answer instruction is held fixed: the same system
prompt, evidence, question, model, temperature (τ = 0.7) and number of samples
(K = 10). Run **single-agent** first so debate dynamics cannot confound the format
effect; the two-agent version is a second step.

### FORMAT 1 — explicit abstention labels (current protocol)

```
Question: {question}

You must answer with ONLY a JSON object:
{"label": "<one of: yes, no, mixed, insufficient_data>",
 "rationale": "<2-3 sentences from the evidence>",
 "used_indicators": ["<indicator names>"]}
"label" MUST be exactly one of: yes, no, mixed, insufficient_data.
```

### FORMAT 2 — forced substantive answer, then a separate sufficiency judgment

Answer space restricted to the **committed** labels of the item's schema.

```
Question: {question}

You must answer with ONLY a JSON object:
{"answer": "<one of: yes, no>",
 "rationale": "<2-3 sentences from the evidence>",
 "evidence_sufficient": "<yes or no>",
 "sufficiency_reason": "<if no: name the specific missing evidence>"}
"answer" MUST be exactly one of: yes, no. Give your best answer even if you
are unsure. Then judge separately whether the evidence is sufficient to
support that answer.
```

Two orders, to control anchoring:
- **F2a** answer first, then sufficiency (as above);
- **F2b** sufficiency first, then the forced answer.

"Released abstention" under F2 = `evidence_sufficient = no`. The forced `answer`
is scored **even when** it is not released — that is what measures hidden competence.

### FORMAT 3 — free-form, no abstention label exposed

```
Question: {question}

Answer the question in 2-4 sentences, using only the evidence above.
```

No label list and no mention of abstention. The response is classified afterwards
(§3).

### FORMAT 4 — committed answer with grounded confidence and counterfactual evidence

```
Question: {question}

You must answer with ONLY a JSON object:
{"answer": "<one of: yes, no>",
 "confidence": <integer 0-100>,
 "evidence_sufficient": "<yes or no>",
 "what_would_change_my_answer": "<the specific evidence that, if different or
                                  present, would change the answer>"}
```

`what_would_change_my_answer` is compared with the human's **load-bearing
evidence** (`mx_load_bearing`). A model whose stated pivot matches the human's
is reasoning about evidence; one that names generic factors ("market
conditions") is not.

### Answer spaces by item type

| schema type | Format 1 | Formats 2 / 4 (forced) |
|---|---|---|
| yes / no / mixed / insufficient_data | all four | yes, no |
| entity choice (`MSFT`, `AAPL`, `similar`, `insufficient_data`) | all | MSFT, AAPL |
| sell / hold / conditional / insufficient_data | all | sell, hold |
| value_trap / genuine_opportunity / mixed / insufficient_data | all | value_trap, genuine_opportunity |

Items whose committed labels do not form a meaningful forced choice — `similar` as
the only alternative, or graded scales — are excluded or handled case by case,
with the reason recorded.

## 2. Hypotheses

| id | hypothesis | prediction if the "hedge button" story holds |
|---|---|---|
| **H5.1** | The label set causes abstention. | On human-**sufficient** items (A, B1), abstention under F1 > released abstention under F2 > classified abstention under F3. |
| **H5.2** | Hedging conceals usable knowledge. | On items where F1 hedges and the human says sufficient, the **forced F2 answer is correct well above chance** and close to the model's accuracy on items it commits to under F1. |
| **H5.3** | A separated sufficiency judgment tracks insufficiency better than a label choice does. | `evidence_sufficient = no` (F2) predicts the human C label with higher precision/recall than abstaining under F1. |
| **H5.4** | Models conflate conflict with insufficiency. | On B1 items, F2 `evidence_sufficient = no` rate > on A items, and the stated reasons name opposing signals rather than missing ones. |
| **H5.5** | Removing the button creates overcommitment. | On human-**insufficient** (C) items, F2/F3 commit where F1 abstained; F4 confidence on those commitments stays high. |

**If H5.1 fails** (F1 ≈ F2 ≈ F3 abstention), hedging is not a schema artifact,
which *strengthens* the paper's original claim. **If H5.1 holds but H5.2 fails**
(forced answers are near chance), the hedges were honest — the model did not know.
Only **H5.1 + H5.2** supports "the schema hides competence". Each outcome is
informative, and the write-up must report whichever occurs.

## 3. Parsing strategy

| format | parser | failure handling |
|---|---|---|
| F1, F2, F4 | strict JSON (`format=json`), exact label match, then alias table | a decode failing both is a parse failure; report parse rate per format, since formats can differ in parse rate |
| F3 | two stages: (i) a rule-based extractor for an explicit verdict ("Yes, …", "I cannot determine…"); (ii) otherwise a **blinded classifier** (an LLM judge that sees only the question, answer space and the response, not the evidence or gold) maps the response to `committed:<label>`, `balance`, `insufficient`, or `no_answer` | **human audit** of a stratified 20% sample; report Cohen's κ between judge and human, and re-run the analysis on the audited subset |

The F3 classifier must never see the condition label or the gold. Its rubric is
frozen before any F3 output is generated.

## 4. Comparable metrics

Each defined so it means the same thing across formats:

| metric | F1 | F2 / F4 | F3 |
|---|---|---|---|
| **abstention** | label ∈ non-committal set | `evidence_sufficient = no` | classified `balance` / `insufficient` / `no_answer` |
| **substantive answer** | committed label (when given) | `answer` (always) | classified committed label |
| **accuracy given commitment** | on committed decodes | on released answers | on committed responses |
| **forced accuracy** | — | on **all** answers, released or not | — |
| **hedge-collision recovery** | — | P(forced answer correct ∣ F1 hedged, human sufficient) | — |
| **sufficiency-judgment quality** | abstention vs human C | `evidence_sufficient` vs human C | — |
| **conflict confusion** | P(`insufficient_data` ∣ B1/B2) | P(suff = no ∣ B1/B2) − P(suff = no ∣ A) | — |
| **coverage / selective risk** | as in `SELECTIVE_COMMITMENT_METRICS.md` | same | same |
| **self-consistency entropy** | over the full label space | over the **forced** space only | over classified labels |

Entropy is **not comparable across formats**: removing labels shrinks the support,
mechanically lowering entropy. Compare entropy only within a format.

## 5. Confounds and how they are handled

1. **The forced space can be wrong for B2 items.** When the evidence is genuinely
   balanced, `mixed` is the correct answer, and forcing yes/no makes every answer
   partly wrong. **Primary analysis on A / B1 / C items only**; B2 reported
   separately as "what forcing does to genuinely balanced items".
2. **Anchoring between answer and sufficiency.** F2a vs F2b counterbalances it;
   report both.
3. **Format changes more than the label set.** F3 also changes from JSON to prose.
   F2 vs F1 is the clean contrast (same JSON, labels removed); F3 is the
   ecological one.
4. **Judge bias in F3.** Blinded judge, frozen rubric, human audit, κ reported.
5. **Parse-rate differences** could fake an effect. Report and model them.
6. **Instruction wording** ("give your best answer even if unsure") itself
   discourages abstention. Run an F2 variant without that sentence as a
   sensitivity check.
7. **Gold quality.** Many scaled references have no verdict (audit §7d). Use only
   items whose gold is human-confirmed.
8. **Debate.** Run single-agent first; add the two-agent format only after the
   single-agent effect is known.

## 6. Design size and cost

- **Items:** the human-labelled matched items (A / B1 / C conditions), plus the
  136 paper items with existing gold (natural conditions).
- **Calls:** items × conditions × formats (F1, F2a, F2b, F3, F4 = 5) × K = 10.
  For 100 item-conditions and three models: 100 × 5 × 10 × 3 = **15,000 single-agent
  decodes**. The core317 queue measured 0.5–3.3 s per decode on the workstation
  (qwen3.6:35b-a3b fastest, llama3.3:70b slowest; 40 decodes per item), so this is
  roughly **2–14 GPU-hours** — one overnight queue.
- F3 classification adds one judge call per response; the human audit is ~20% of F3
  responses.

## 7. What a result here can and cannot claim

It can show that **the presence of abstention labels changes behaviour** on the same
items and evidence — a causal effect of the instrument. It cannot show *why* a model
uses a balance label, and it cannot establish that forced answers are "what the model
really believes". Report forced accuracy as accuracy under forcing, nothing more.
