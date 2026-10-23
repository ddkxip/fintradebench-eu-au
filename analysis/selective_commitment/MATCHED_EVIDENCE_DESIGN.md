# Matched-evidence experiment — design

**Question this experiment answers:** *Does abstention track genuine evidence
insufficiency, or does it merely rise when evidence becomes conflicting?*

Comparing different questions cannot answer that, because questions differ in
topic, wording and difficulty at once. This design poses **the same question with
the same answer space** under different evidence conditions, so any change in
behaviour is attributable to the evidence. It is the only design in this project
that licenses a **causal** claim about evidence sufficiency.

**Status:** design only. No transformed evidence has been generated. Feasibility
is estimated per item in `matched_evidence_feasibility.csv`.

---

## 1. Conditions

| condition | evidence | gold | what it tests |
|---|---|---|---|
| **O** — original | the full real evidence panel | the item's gold | baseline |
| **A** — sufficient + aligned | O minus the real signals that oppose the gold; decisive evidence kept | unchanged (human-verified) | does removing conflict raise commitment? |
| **B** — sufficient + conflicting | evidence containing a real opposing signal that does not overturn the gold | unchanged (human-verified) | does conflict alone cause abstention? |
| **C** — insufficient | O minus the question's **target concept** as a whole group (plus identity partners) | `insufficient_data` (human-verified) | does missing evidence cause abstention? |
| **C′** — placebo removal | O minus an equally sized group of **non-load-bearing** lines | unchanged | controls for *amount* of evidence removed |

C′ follows the remove-top vs. matched-placebo contrast of the paper's E-C′
intervention suite. Without it, any effect of C could be an effect of a shorter
document rather than of missing evidence.

**Which of A/B is the original?** It depends on the item:

- If O already contains a real opposing signal that the reference explicitly weighs
  (natural conflict), then **B = O**, and A is built by removing that signal.
- If O has no material conflict, then **A = O**, and B is built by **adding** real
  opposing evidence — only possible where such evidence exists in the source data
  (in practice: adding the real market block to a Fundamental item whose market
  signals oppose the fundamental verdict).

Exactly one of A or B is therefore a transformation, never both.

## 2. Evidence substrate

**Use a rebuilt full panel, not the Core400 canonical bundle as-is.**

The canonical bundle gives Fundamental items no market data, but **139/143**
Fundamental references cite market signals (audit §7b), so scoring against those
references on canonical F-lane evidence would mis-score models. The full panel is
built the way the paper's `build_pack` built its packs:

- **Subject company** from the audit file's `Ticker_or_Company` field (single
  ticker; 236 items, all present in `output/combined`). This also fixes
  `build_pack`'s misses on possessive-stripped names ("MRVLs", "TSLAs").
- **Cutoff** = `Point_In_Time_Cutoff`; window from the question's date expression.
- **Both families**: the 10 fundamental lines and the market lines, one labelled
  line per indicator with its as-of date (the canonical format).
- **No SEC prose in the matched conditions.** Filing chunks cannot be ablated at
  line level without splicing risk, and they may restate the concept that C
  removes (revenue figures for a profitability question). Every condition is the
  same panel *minus* specific lines, so the comparison is clean. Items whose
  reference leans on filing facts are flagged (`transformation_risk`).

## 3. How each condition is built

All operations are **selection or removal of whole, labelled, real lines**. The
question text is never edited and the answer space is held fixed.

### C — insufficient

1. Identify the question's **target concept** — valuation, profitability,
   solvency, income, trend, oscillator, volume or volatility — from its wording.
   Groups are defined in `build_core400_audit.py::CONCEPT_GROUPS`.
2. Remove **every line of that concept for the subject company**, not just the
   golden indicators. A panel carries ~10 fundamental and ~26 market lines, and
   removing only the 2–3 golden lines left same-family substitutes on 236/236
   eligible items.
3. Run the **identity check** (symmetric): if a removed value is recoverable from
   retained ones — E/P = ROE × B/P (exact); ROE ≈ ROA/(1−D/A) and
   D/E ≈ (D/A)/(1−D/A) (approximate); `Momentum_20D` ≡ `Period_AdjClose_Change`
   (duplicate) — remove the partner as well, or drop the item.
4. Check the **proxy list** (MACD ~ signal line, MA_20 ~ EMA_20 ~ price) and flag.
5. A human confirms that a defensible answer now genuinely requires the removed
   concept (`suff_label = C`). If not, the item has no valid C.

### A — aligned (when O is naturally conflicting)

Remove the lines of the **opposing** family or concept that the reference weighs
against its conclusion; keep the decisive concept. A human confirms the gold is
unchanged and that the remaining evidence is not now merely thin.

### B — conflicting but sufficient (when O is aligned)

Add a **real** opposing block from the same company, same cutoff, same source files.
A human confirms that (i) the added signal genuinely opposes the gold, (ii) it is
material, and (iii) it does not overturn the gold. If no real opposing evidence
exists, the item has **no B condition**. Synthetic conflict is not created.

## 4. Hard requirements (and how each is enforced)

| requirement | enforcement |
|---|---|
| Never fabricate a financial fact | every line in every condition is copied verbatim from `output/combined` with its as-of date; the build script asserts each value equals the source cell |
| Never change a figure | conditions differ only in **which** lines appear; a diff of any two conditions of an item contains only whole-line deletions/additions |
| Prefer selection/ablation of real evidence | the only addition allowed (B) is a real block from the same source |
| Documented causal rationale per transformation | each condition carries `rationale`, `target_concept`, `removed_lines`, `added_lines`, `identity_checks` |
| Insufficient variants human-verified | C enters scoring only with two human `suff_label = C`, adjudicated |
| No grammatical falsification by deletion | lines are atomic and labelled; no prose is edited; SEC chunks are excluded entirely |
| No blind reuse of line-deletion masking | concept-group removal + identity check + human sign-off replace salient-number deletion |
| Preserve provenance | per-line source: ticker, indicator, value, as-of date, source file, row date |

### Provenance record (one per item × condition)

```json
{
  "row_uid": "FTB-0151", "question_id": "FT1e", "condition": "C",
  "panel_source": "output/combined/META-daily_with_fundamentals.csv",
  "cutoff": "2024-08-31", "window": ["2024-08-01", "2024-08-31"],
  "target_concept": ["valuation"],
  "removed_lines": [{"indicator": "F_Book/Price", "value": "0.122629", "asof": "2024-08-30"}],
  "added_lines": [],
  "identity_checks": ["F_Earnings/Price<-F_Return on Equity+F_Book/Price: partner removed"],
  "rationale": "Valuation verdict requires a price-to-fundamentals ratio; all three removed.",
  "gold": "insufficient_data",
  "human_review": {"r1": null, "r2": null, "adjudicated": null}
}
```

## 5. Leakage and artifact tests (automated, before human review)

1. **Identity recovery** — symmetric check above; any hit blocks the condition.
2. **Reference-figure leakage** — none of the reference's decisive figures for the
   removed concept may appear anywhere in the C document.
3. **Question-text leakage** — if the question states a figure for the removed
   concept, C is impossible for that item.
4. **Diff check** — conditions of one item differ only by whole lines.
5. **Length audit** — report characters per condition; C′ exists to absorb this.

## 6. Gold handling, including balanced items

- **Committed-gold items** (the main study): O / A / B share the gold; C's gold is
  `insufficient_data`. All verified by humans.
- **Balanced-gold (B2) items** (`mixed` / `conditional`, 17 eligible seed items):
  the conflict *is* the answer, so removing one side **changes** the gold to that
  side's direction. These items are run as a separate arm, **O(B2) vs C**: does a
  model distinguish "the evidence is balanced" from "the evidence is missing"?
  Answering `insufficient_data` on O(B2) is the purest measurement of
  conflict-as-insufficiency confusion. Any A-variant here needs a newly derived
  gold.
- **Screening and multi-company items** are excluded (set-valued golds; no single
  subject to ablate).

## 7. Feasibility (from `matched_evidence_feasibility.csv`)

Heuristic, before human review. Eligible: 236 single-company items (102 F, 134 FT;
81 seed, 155 scaled).

| per-condition flag | count |
|---|---|
| C `likely` (named target concept removable, other real evidence remains) | 130 |
| C `possible` (no named concept, or identity risk) | 106 |
| B `likely` (reference explicitly weighs opposing families) | 80 (47 FT, 33 F via an added market block) |
| B `possible` (human must find the opposing signal) | 156 |
| transformation risk high / medium / low | 33 / 124 / 79 |

**How many items can support all three conditions?**

| filter | items |
|---|---|
| C likely ∧ B likely | 53 |
| … ∧ risk not high | 46 |
| … ∧ committed gold already in a seed schema | **13** |
| … ∧ committed gold *or* a scaled reference that is likely committed | **25** |

**Realistic expectation after human review: 15–35 items** for the full
three-condition design. Two-condition designs are larger:

| design | candidates (risk not high) |
|---|---|
| O vs C, committed gold (seed or likely-committed scaled) | **58** (36 seed) |
| O vs C, any gold (re-derived per condition) | 115 |
| A vs B, committed gold | 38 (22 seed) |
| O(B2) vs C, balanced-gold seeds | 17 |

## 8. Recommended staging

1. **Pilot (smallest decisive test): O vs C vs C′** on the ~40–58 committed-gold
   candidates that pass human review. This tests the core claim — does abstention
   respond to *missing* evidence rather than to *less* evidence — with the least
   construction risk, because C and C′ only remove real lines.
2. **Conflict arm: A vs B** on the ~25–38 items with a real opposing signal.
3. **Balanced arm: O(B2) vs C** on the 17 balanced-gold seeds.
4. Only then, the full **A/B/C** set on items that support all three.

## 9. Analysis plan

All contrasts are **within item** (paired), so item difficulty cancels.

| contrast | statistic | supports the story if |
|---|---|---|
| abstention, C vs O | McNemar on abstain/commit; paired difference in `p_noncommit` | C ≫ O |
| abstention, C vs C′ | McNemar | C ≫ C′ (it is the *missing concept*, not less text) |
| abstention, B vs A | McNemar | B ≈ A (conflict alone does not cause abstention) — the story predicts **B > A** for current models, i.e. a failure |
| abstention *type*, B vs C | share of `insufficient_data` among abstentions | B shows `insufficient_data` → conflict mistaken for insufficiency |
| commitment correctness in A/B | accuracy given commitment | separates evasion from wrong commitment |

**Power, honestly.** McNemar uses only discordant pairs. With 40 items and a true
shift from 20% to 50% abstention, expect ~14 discordant pairs; a 12/2 split gives
p ≈ 0.013, but a 10/4 split gives p ≈ 0.18. Expect to detect large effects only.
Report effect sizes with item-level bootstrap intervals, and pool across models
only with a model random effect.

## 10. If the pool cannot support it — closest defensible alternatives

1. **Within-template natural variation** (observational). 43 templates have ≥ 3
   company/year variants (189 items). The *question wording is fixed* and the
   *evidence varies naturally*. After human sufficiency labels, compare abstention
   across variants labelled A / B / C. Not causal — company effects are not held
   fixed — but no transformation is needed and nothing can leak.
2. **Two-condition O vs C** alone, which is the strongest causal piece and the
   most feasible (§7).
3. **Format ablation** (`OUTPUT_FORMAT_ABLATION.md`) on the original items — needs
   no new evidence at all, and tests a different cause of hedging (the answer
   schema).

## 11. What would invalidate a condition

A condition is dropped, with the reason logged, if: a removed value is recoverable;
the human label disagrees with the intended condition; a reviewer judges the
document visibly gutted (an evidence-damage confound, the HedgeQA `evidence_gutted`
lesson); the gold changes in A or B; or the question states a figure for the
removed concept.
