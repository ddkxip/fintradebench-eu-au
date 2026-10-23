# New paper direction: selective commitment in financial judgment

**Status:** proposal. No model was run for this document. Everything marked
**observed** is an existing result in this repository; everything marked
**hypothesis** is untested. Sample sizes come from `FINTRADEBENCH_400_AUDIT.md` and
the first (Claude-only) annotation pass, and will shrink after human review.

---

## 1. Research question (one sentence)

When the evidence for a financial judgment is held fixed except for one controlled
change, do language models commit when the evidence supports a decision and abstain
only when it does not — and do sampling-based uncertainty measures notice when they
get this wrong?

## 2. Layman motivation

An analyst who answers every hard question with "it depends" is never wrong and
never useful. One who always picks a side is useful until the data run out. We want
the analyst who commits when the numbers support a call, says "not enough
information" when something essential is missing, and says "the signals genuinely
conflict" only when they do. Today's language models, asked financial judgment
questions, often give the same non-answer every time they are asked. Because the
answer never varies, standard uncertainty checks — which look for disagreement
between repeated answers — rate the model as confident. The model is, in effect,
confidently declining to decide, and nothing in the usual tooling flags it.

## 3. Paper story (one paragraph)

Across five to seven open and closed models, financial judgment questions produce a
distinctive failure: models converge, with near-zero sampling entropy, on
non-committal labels where the reference makes a decision ("hedge collision"), and
this failure is concentrated on questions that mix fundamental and market evidence
(**observed**). Straightforward financial QA does not show it (**observed**, across
benchmarks, so confounded). What is not yet known is *why*: whether models hedge
because the evidence conflicts, because something is missing, because of the label
menu, or because of question style. The paper would answer this with a matched-
evidence experiment on human-verified FinTradeBench items: the question is fixed
and only the evidence changes — the original bundle, the same bundle with a whole
load-bearing concept removed, and a placebo removal — scored against **human
evidence-sufficiency labels**, not against model confidence. It reports
selective-commitment metrics (hedge collision on sufficient evidence, overcommitment
on insufficient evidence, and conflict-as-insufficiency confusion), shows what
entropy and `p_noncommit` can and cannot see in each cell, and tests one cheap
mitigation that separates "answer" from "is the evidence sufficient?". If the
manipulation shows abstention does **not** track sufficiency, that is the result,
and the paper says so.

## 4. Primary hypotheses

All are **hypotheses**. Each is stated with the comparison that tests it.

| id | hypothesis | test | direction that would refute |
|---|---|---|---|
| **H1** | Abstention responds to genuine insufficiency: removing the load-bearing concept raises `insufficient_data` relative to a placebo removal of equal size. | paired O→C vs O→C′ on the same items | C ≈ C′ (reproduces the E-C′ null with a cleaner manipulation) |
| **H2** | Hedging on sufficient evidence is not explained by missing evidence: on items humans label sufficient (A, B1), the hedge rate stays high in O and does not drop when a placebo is removed. | hedge-collision rate on A/B1 items, O vs C′ | hedge collisions concentrate on items humans label C or D (then they are not collisions) |
| **H3** | Models confuse conflict with insufficiency: on human-labelled conflict items (B1/B2) a material share of abstentions is `insufficient_data` although nothing required is missing. | label distribution on B1/B2 vs C | `insufficient_data` appears only on C items |
| **H4** | Sampling entropy cannot see these failures: most hedge collisions and most overcommitments have zero entropy. | share of zero-entropy rows per failure cell | failures carry entropy comparable to correct rows |
| **H5** | Separating the answer from the sufficiency judgment (forced answer + verifier) lowers hedge collision on A/B1 without raising overcommitment on C by more than a pre-registered margin. | mitigation C vs single agent vs compute-matched vote | gain only via more overcommitment, or no gain over voting |

H1–H3 are causal only in the narrow sense that evidence is manipulated with the
question held fixed. H4 is descriptive. H5 is an intervention on the procedure.

## 5. Proposed experiments

Detailed designs live in the phase documents; this is the ordering.

1. **E1 — Matched insufficiency (core).** Conditions O / C / C′ on ~40–60 committed-
   gold, single-company items (`MATCHED_EVIDENCE_DESIGN.md`). C removes a whole
   concept group with the identity guard; C′ removes an equal number of
   non-load-bearing lines. Each C variant is human-verified as insufficient.
   K = 10 samples, 3–4 models, single agent. Tests H1, H2, H4.
2. **E2 — Natural conflict.** Conditions A (aligned) vs B (conflicting) using **only
   real evidence**: for Fundamental items, add the real market block at the same
   point-in-time cutoff; for Hybrid items, select items humans label aligned vs
   conflicting. No value is ever edited. ~25–40 items. Tests H3. This replaces the
   E-C′ `inject_conflict` operator, which rewrote indicator values and is excluded
   under the new rules.
3. **E3 — Output format (`OUTPUT_FORMAT_ABLATION.md`).** F1 explicit abstention
   labels vs F2 forced answer + separate sufficiency judgment, on the E1 items. It
   separates "hedge as menu artifact" from "hedge as belief" and is the input stage
   of mitigation C.
4. **E4 — Mitigation (`MITIGATION_EXPERIMENT_DESIGN.md`).** Single agent, debate,
   compute-matched vote, and the evidence-sufficiency gate (C), then trajectory
   scoring (F) if C works. Only after E1–E3.
5. **E5 — External probe (optional).** InvestorBench behaviour-only probe
   (`INVESTORBENCH_SCOPING.md`), only if E1/E2 show an effect worth checking.

## 6. Existing results that remain useful

All **observed**; references point to the repository findings files.

- **Hedge collision is the modal error on FinTradeBench judgment items** (62% of
  errors for gemma4 + qwen3 on 139 questions; 0.55–0.62 under every annotator's
  commitment labels, Codex–Antigravity κ = 0.59). This is the phenomenon the new
  paper explains. *(NONCOMMIT_ERROR_DECOMPOSITION_FINDINGS, INTERANNOTATOR_FINDINGS)*
- **The mixed fundamental + market lane hedges most in 5/5 models**, and capability
  buys commitment on single-family lanes but not on the mixed one (Qwen3.6-27B: F
  p_noncommit 0.30, FT 0.74). This motivates conflict as a candidate cause — it
  does not establish it, because lane is confounded with question type.
- **Hedge certainty:** zero-entropy cells dominate (69–91% of cells on HedgeQA
  core317; up to 77% on FinTradeBench). Background for H4.
- **`p_noncommit` is a hedge-collision detector, not a general error detector**:
  strong on committed golds, inverted on non-committed golds, and at chance among
  committed predictions on FinTradeBench — where that chance result is partly a
  degeneracy artifact (FinanceBench probe: 0.815 when residual hedge mass has
  variance). Use it to describe, not to claim detection.
- **Label-removal probe:** removing `mixed`/`conditional` moved gemma4 to
  `insufficient_data` on 6/8 items. Small, observational, but it is the first sign of
  conflict-as-insufficiency confusion (H3).
- **Debate reduces within-agent instability where it exists** and does not fix
  hedging; voting must be the control (Choi et al. 2025).
- **The audit itself** (this folder): reference-quality problems, the evidence
  inventory, the feasibility table and the annotation instruments.

## 7. Existing results that should move to appendix or background

- The TU / AU / EU decomposition tables and the "AU-reduction law" (rescoped after
  gemma4-31b broke it). Supporting, not central.
- E-B′ controlled regressions and the lane-level AU contrasts (gemma-specific).
- **E-C′ interventions.** Report as the motivating null with two stated limits: the
  removal arm removed only golden lines while same-family substitutes remained
  (236/236 eligible items keep substitutes), so it did not create insufficiency;
  and the conflict arm edited indicator values, which the new design forbids.
- Debate transition taxonomy (rescue / loss ledgers) and false-consensus rates.
- Gemini 3.1 Pro subset (n = 16): illustrative of the commitment regime only.

## 8. HedgeQA results that function only as negative controls

- The four non-FinTradeBench sources (TAT-QA, FinQA, ConvFinQA, FinanceBench) in
  core317: accuracy 72–89%, hedge collision 2–28% of errors, declining ≤ 11%, and
  **0 of 174 natural items with a non-committal gold**. They show that models commit
  on computable questions. They are **not** a replication and cannot test
  selective commitment, because their golds never call for abstention.
- The masked stratum (47 items) — constructed golds, 2 construction defects found,
  not re-read end to end. Do not cite as evidence of appropriate abstention.
- The "45–79% of committed errors have zero entropy" headline is carried
  disproportionately by confident computation errors on these easy sources. Cite it
  as a property of entropy, not as evidence about judgment questions.

## 9. New evidence still required

1. **Human evidence-sufficiency labels** (A / B1 / B2 / C / D) on the candidate
   items, with at least one other annotator for κ. Nothing in the repository
   provides these; every existing gold is a reference *answer*, not a judgment about
   the evidence.
2. **Human-verified reference verdicts** for the scaled items (253 have no schema).
   The Claude pass is one annotator; Codex, Antigravity and the human are pending.
3. **Exclusion of invalid items:** 19 date-mismatched items, 14 false premises, 2
   look-ahead references, and references that commit despite missing evidence
   (e.g. FTB-0578) must be removed or relabelled before any scoring.
4. **The matched conditions themselves** (O / C / C′, then A / B), each C variant
   verified insufficient by a human.
5. **Model runs** on those conditions, with K ≥ 10, at least three models spanning
   the hedge-certainty and commitment regimes.

## 10. What would falsify the story

- **H1 fails:** removing the load-bearing concept changes abstention no more than
  the placebo. Then abstention does not track evidence, and the paper is about
  insensitivity, not selective commitment.
- **H2 fails:** humans label most hedge-collision items as insufficient (C) or
  ambiguous (D). Then the "collisions" were defensible caution, and the existing
  headline was a reference-quality artifact.
- **H3 fails:** `insufficient_data` appears only where evidence is actually missing.
  Then there is no conflict-as-insufficiency confusion.
- **Label-menu artifact:** if F2 (forced answer + sufficiency judgment) removes most
  hedge collisions, the phenomenon is mostly an artifact of offering hedge labels.
  That is still publishable, but it is a different paper (a format paper).
- **Capability washes it out:** if a strong model (Gemini, or a 27B+ local)
  commits correctly on A/B1 and abstains on C, the failure belongs to small models
  and the claim must be scoped to them.

## 11. Minimum publishable experiment set

- Human sufficiency labels + validity screen on the ~80 shortlisted items, with a
  second annotator and κ.
- **E1** on the surviving 40–60 items: O / C / C′, K = 10, three models (gemma4,
  qwen3.6-27B, one closed or larger model), single agent, F1 format.
- **E3 (F2 arm)** on the same items.
- Selective-commitment metrics with paired tests and the zero-entropy share per cell.
- Existing FinTradeBench and HedgeQA results as background and negative control.

Claimable if H1 holds: "abstention responds to removed evidence, but models also
hedge on evidence humans judge sufficient, and entropy cannot tell these apart."
Claimable if H1 fails: "in the hedge-certainty regime abstention does not track
evidence at all." Both are honest papers; neither needs the data to cooperate.

## 12. Stronger / full experiment set

- E1 + E2 (natural conflict) on 15–25 items carrying all three conditions, plus the
  larger O / C set.
- E3 all four formats; E4 mitigation C and F against debate and compute-matched
  voting; 5 models including one closed model.
- Natural-variation analysis across the 43 templates with ≥ 3 company/year
  variants (observational, no manipulation) as a robustness check.
- InvestorBench behaviour-only probe (60 asset-days) as external validity.

## 13. Expected compute

Local decode cost on the workstation is 0.5–3.3 s per decode depending on model
size (from the core317 runs).

| set | items × conditions × formats × K × models | decodes | GPU-hours |
|---|---|---|---|
| minimum | 60 × 3 × 2 × 10 × 3 | 10,800 | ~2–10 |
| full, local part | 60 × 5 × 4 × 10 × 4 + mitigation (~3× single agent on 60 × 3) | ~60,000 | ~8–55 |
| closed model | minimum set, 1 model | 3,600 calls | API cost only |
| InvestorBench probe | 60 × 2 × 10 × 3 | 3,600 | < 1 |

Compute is not the constraint. Human review is.

## 14. Expected human review

| task | items | estimate |
|---|---|---|
| Reasoning demand + reference verdict (platform sections 1–2) | 236 eligible, or ~80 shortlisted first | ~2 min/item → 3–8 h |
| Evidence sufficiency A / B1 / B2 / C / D + matched feasibility (sections 3–4) | ~80 shortlisted | ~5 min/item → ~7 h |
| Verify each C variant is genuinely insufficient (after generation) | 40–60 | ~3 min/item → 2–3 h |
| Second annotator on sufficiency (κ) | ≥ 50% of the shortlist | ~3–4 h |
| Disagreement adjudication | ~20% of items | ~1–2 h |

**Total ≈ 15–25 human hours**, of which ~10 must come from a human (not a model)
because sufficiency is the construct being measured.

## 15. Main threats to validity

1. **Contested golds where the phenomenon lives (biggest threat).** Hedge collision
   is defined against the reference's commitment. On exactly the judgment items
   where hedging occurs, commitment is contested (Codex–Antigravity κ = 0.59), the
   original validators saw a ~175-character summary rather than the ~5,500-character
   reference, and some references commit on missing evidence. *Mitigation:* score
   against human sufficiency labels, report κ, and rely on **within-item changes**
   (O → C), which survive an imperfect O-condition gold.
2. **Small n.** 40–60 items for E1, 15–25 for the full three-condition design. Enough
   for paired tests on the main contrast, not for subgroup claims. Pre-register.
3. **Evidence redundancy and identities.** Financial ratios reconstruct each other
   (E/P = ROE × B/P). A "C" condition that leaves a recoverable value is not
   insufficient. The identity guard covers known cases; human verification covers
   the rest.
4. **Reference–evidence mismatch.** 139/143 Fundamental references cite market data
   the canonical Fundamental bundle lacks, and 19 items have a question year that
   differs from the evidence window. Use the both-block panel and exclude
   date-mismatched items.
5. **Lane confounding.** Lane, question template, reference style and evidence
   format move together. Only the within-item manipulation escapes this; lane-level
   contrasts stay descriptive.
6. **Construction artifacts.** Deleting lines can produce text that reads as a
   different claim (the HedgeQA MGM defect). C removes only whole labelled lines or
   whole SEC chunks, never parts of sentences.
7. **Label-menu effects.** A hedge may reflect the offered labels rather than the
   model's belief; E3 measures this instead of assuming it away.
8. **Contamination.** Evidence is 2015–2026 market data that models may have seen.
   Within-item contrasts are robust to memorised outcomes only if the memory does not
   interact with the manipulation; report but do not claim to remove this.
9. **Same-author annotation.** The audit, the Claude annotation and the design come
   from one pipeline. Independent annotators (human, Codex, Antigravity) are required
   before any count here becomes a claim.

---

## Can the 400-item pool support the matched experiment?

**Partly, and only at pilot scale.** It supports the original-vs-insufficient
comparison (E1) with ~40–60 usable items after review: 78 candidates survive the
first annotation pass (committed reference, valid item, condition C likely, risk not
high; 32 seed, 46 scaled). It supports the full three-condition design only for
~15–25 items (29 candidates after the first pass). It does **not** support subgroup
claims by lane, reasoning type or model family.

If human review leaves fewer than ~30 usable E1 items, the closest defensible
alternative is:
1. **Natural variation** across the 43 multi-variant templates (189 items): same
   question template, different company or year, with human sufficiency labels.
   This is observational, not causal, but holds the question form fixed.
2. **Pool E1 with seed items from the original 150** that are not in Core400 (3
   items) and with FinanceBench yes/no items whose evidence can be ablated cleanly
   (insufficiency only, no conflict).
3. Report the matched result as a **pilot** with an explicit power statement rather
   than inflating it with lower-quality items.
