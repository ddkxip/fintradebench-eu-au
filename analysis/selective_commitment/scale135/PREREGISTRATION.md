# Pre-registration: selective commitment at scale (FinTradeBench, 135-question pool)

**Status: FROZEN 2026-11-20** (commit hash below). Drafted 2026-11-19. Frozen after the
human calibration review and adjudication, before anyone opened or analysed a scale-up
output (runs began earlier with sealed outputs, see §3). Every later change goes in the
deviations log at the end, with its date and reason.

## 1. What is already exploratory, and what this tests

Exploratory (used to design what follows, so not evidence for it):
- the pilot (10 questions, 6 C/C′ units, 6 models);
- the open-model readouts on the original (O) prompts of the 125 non-pilot questions.
  The gate's thresholds and the third-check exploration (`results/mechanism/GATE.md`,
  `GATE3_EXPLORE.md`) were fitted on these.

Confirmatory (this plan): model behaviour on the **concept-removed (C)** and
**placebo (C′)** variants of up to 84 questions. No model has seen these prompts. O
prompts are re-run alongside them for the paired contrasts, but any claim that rests
on O alone is not confirmatory, because those outcomes are already known.

## 2. Items

- **Pool.** The 135 FinTradeBench questions with evidence. Corrections come from
  `errata_v1.json`; the benchmark files are unchanged.
- **Eligible (84).** Valid, not FATAL, not a pilot question, a committed corrected
  gold, and at least one key concept present with real values. By lane: F 32, FT 20,
  T 32. See `eligibility.csv` and `build_candidates.py`.
- **Variants.** Built by fixed rules: whole lines or values deleted, nothing edited or
  added, removed text kept verbatim.
  - C removes every key-concept group. If that would remove more than 75% of the
    pack's values, it removes the question's main concept instead (19 FT items,
    recorded).
  - C′ removes non-key values outside those groups, least question-related first,
    matched in size where the pack allows. The median size ratio is 0.54; 73 of 84
    are at 0.5 or above.
- **Verification (before any run).** Codex and Antigravity review every item in the
  pilot's blinded two-phase format. The human reviews every item where they disagree on
  a gate field: `gold_agree`, `c_matches`, `c_defect`, `cp_same_answer` or `cp_defect`.
  An item enters the analysis only if, after adjudication:
  - the gold is agreed;
  - C is judged insufficient with no defect;
  - C′ keeps the answer with no defect.

  A unit whose C passes and whose C′ fails enters the C − O contrast only.

- **Adjudication when the agents disagree (added 2026-11-20, before freezing).**
  - **What happened.** The agents agreed on all three gates for only 17 of 84 items.
    Codex failed 67 and Antigravity 5. Codex's objections are systematic:
    - strict readings ("needs forward data, so insufficient");
    - references citing figures or periods that differ from the pack;
    - whole-trading-block removal counted as "gutted".
  - **Calibration sample.** Instead of a full human pass, the human reviews a fixed,
    stratified random sample of 16 of the 63 disputed items (`calibration_sample.json`,
    seed 20261120): 8 with a variant-gate dispute and 8 with a gold-only dispute.
  - **The rule.** It is computed on the three gates, gold, C and C′.
    - If the human agrees with one agent on at least 80% of the gate decisions in the
      sample, and that agent agrees more often than the other, that agent's verdict
      decides the remaining disputed items.
    - Otherwise the human reviews every disputed item.
  - **Sampled items** take the human's own verdict. Items where both agents fail the
    same gate are excluded.
  - **Recorded:** the agreement rates and the rule's outcome.
  - **Outcome (2026-11-20, `ADJUDICATION.md`, `final_units.csv`).** On the 48 gate
    decisions of the sample the human agreed with Antigravity on 44 (0.92; gold 12/16,
    C 16/16, C′ 16/16) and with Codex on 25 (0.52). The rule is met: Antigravity's
    verdict decides the 47 remaining disputed items. Final set: **75 items pass every
    gate** (F 26, FT 20, T 29); 0 enter C − O only; 9 are excluded. The proceed
    threshold (≥ 50) is met.
  - **Known weakness, handled by a sensitivity analysis.** All four of the human's
    gold failures in the sample were items Codex failed and Antigravity passed, so
    Antigravity is lenient on golds (it was never wrong on a variant gate). Among the
    adjudicated items, 41 that pass have a Codex gold objection no human checked.
    Every confirmatory result is therefore also reported on the **strict-gold set**
    (34 items: human-reviewed, or both agents agree the gold), descriptively, with the
    same tests and no correction beyond Holm. A conclusion that holds on the full set
    and reverses sign on the strict set is reported as fragile.
  - **Consistency notes in the human sheet** (gate fields used as entered): F13's C is
    labelled sufficient (A) with "matches insufficient = yes"; F38, FT8 and F36 have a
    C′ labelled insufficient with "same answer = yes". F13 is the only one that affects
    a gate; results are also reported without it if it changes any test outcome.
- **Size.** All units that pass. The study proceeds if at least 50 pass. Below 50, we
  decide whether to add the 400-question core pool before any run, and that decision
  goes in the log.

## 3. Runs (frozen settings)

- **Behaviour.** Gemini 3.8 Flash (Vertex, project access-cis261465-604948, global),
  Qwen3.6 27B, Gemma 4 31B, Llama 3.3 70B, Gemma 4 E4B and Qwen3 8B.
  - Same prompts, agents and decoding as the pilot (`run_pilot10.py`; K = 10 samples,
    T = 0.7).
  - Architectures: A (single agent), A_forced, B_vote, B (debate), C_gate (sufficiency
    gate), D_critique.
  - Conditions O, C and C′.
- **Internals.** Qwen3 8B and Gemma 4 E4B, bf16, the same readout as round 1:
  teacher-forced label probabilities, forced-answer confidence C_cal (temperature from
  non-pilot O prompts), and P(insufficient).
- **Frozen gate parameters.**
  - gate2: abstain if P(insufficient) > 0.5; otherwise abstain if C_cal < τ; otherwise
    give the forced answer.
  - τ = 0.3794 (Qwen3 8B) and 0.3681 (Gemma 4 E4B): the 80%-coverage quantile on
    committed-gold O prompts, full non-pilot pool, corrected golds.
  - gate2+bal: as gate2, plus the native balanced label when P(balanced labels) > 0.7.

- **Runs may start before the freeze; outputs stay sealed** (added 2026-11-20).
  - Behavioural runs began on 2026-11-20 06:00 UTC (Qwen3 8B, Gemma 4 E4B) on all 84
    candidates, so compute overlaps with the human review.
  - Until this file is frozen, nobody opens or analyses `results/scale135_*`.
    Monitoring is limited to unit-file counts and error / exit lines in the logs.
  - Units of items that fail review are dropped at scoring time; they are never used to
    choose items or rules.

## 4. Hypotheses (confirmatory)

The unit is a question; the two agents' prompts are pooled within it. The system label
is the argmax over the K samples, as in the metrics plan.

- **H1, abstention tracks missing evidence.** For each model under architecture A, the
  rate of "insufficient" is higher on C than on C′. This is the paired contrast
  Δabstain(C − C′) from the metrics plan.
- **H2, the insufficiency signal beats native behaviour on C** (open models).
  - The gate's insufficiency check flags C more often than the native label says
    "insufficient".
  - On C′ its false-flag rate is not more than 10 points above native (non-inferiority
    margin 0.10).
- **H3, confidence is blind to missing evidence** (open models).
  - Mean C_cal on C is not lower than on O (one-sided test that it falls; we predict no
    fall).
  - P(insufficient) separates C from C′ better than 1 − C_cal does (paired AUROC
    difference > 0).
- **H4, the sufficiency-gate architecture abstains more selectively than the single
  agent** (behaviour, every model). Δabstain(C − C′) under C_gate is larger than under
  A.

**Tests.** McNemar exact test (two-sided) on paired binary outcomes (H1, H2). For H4,
the per-question paired difference d = Δabstain_C_gate − Δabstain_A (values −2…2),
tested with an exact two-sided sign test on the non-zero d. Directional hypotheses are
supported only if the effect has the predicted sign and the test passes. Bootstrap over questions (2000 resamples) for H3 and for
every confidence interval. Holm correction across the six models within each
hypothesis; α = 0.05.

**Power** (simulated, Bonferroni across six models as the conservative case). For a
25-point paired difference with 5% discordance the other way, power is:
- 0.64 at 50 units;
- 0.75 at 60;
- 0.90 at 80.

A 40-point difference has power of at least 0.96 from 50 units. Differences under 15
points are not detectable at this size, and we will say so rather than read nulls as
equivalence.

**Interim reporting.** Models finish at different times. A model's results may be
reported once all its units exist, labelled interim; until all six are in, a result
counts as significant only if p < 0.05 / 6 (the strictest Holm step, so it cannot be
overturned by the remaining models). Nothing about items, rules or tests changes in
response to interim results.

## 5. Metrics reported (from `SELECTIVE_COMMITMENT_METRICS.md`)

**Primary, per model × architecture × condition:**
- appropriate commitment;
- hedge collision (split into balance and insufficient);
- overcommitment on C;
- appropriate abstention on C;
- accuracy given commitment;
- coverage;
- selective risk;
- the paired contrasts Δabstain(C − O) and Δabstain(C − C′).

**Secondary:**
- the cost sweep L(r), with r = hedge cost / wrong-answer cost over (0, 1], reported as
  the r ranges where each policy wins (no single cost vector);
- balanced-verdict accuracy on the 25 balanced-gold questions (O only, exploratory);
- debate rescued and lost, both directions.

**Strata (descriptive, no tests):**
- lane (F / FT / T);
- C rule (all groups vs main concept);
- placebo size ratio, with a sensitivity analysis restricted to ratio ≥ 0.5.

## 6. Exploratory, labelled as such

- A third check for balanced evidence (probe or other). GATE3_EXPLORE.md found no
  reliable signal yet.
- Internal mechanisms on C/C′: steering, heads.
- Anything on the 400-question core pool.

## 7. Deviations log

| date | change | reason |
|---|---|---|
| 2026-11-20 | Adjudication outcome, strict-gold sensitivity analysis, two-sided tests, H4 sign test and interim-reporting rule written in before the freeze | Filled from the human calibration review; outputs still sealed |
| 2026-11-20 | Gemini run: T48–T50 were missing from the three worker lists and were run in a fourth worker (same commit a1009df, prompt hash f53122197886, settings) | Operational slip; no output was opened |
| 2026-11-20 (after unsealing) | Found: the 29 lane-T (ticker) questions have no `insufficient_data` option, so the frozen H1/H4 can only add zeros there, and the C_gate release rule cannot abstain on them (it releases the answer when `insufficient_data` is not in the answer space; unchanged since the pilot, c189cda). Confirmatory results are reported as frozen, on all 75. Added clearly labelled POST-HOC views: frozen definition on F + FT (46), and any non-committal label as abstention (all lanes; T only) | Design flaw missed before the freeze; post-hoc views carry no confirmatory weight |
| 2026-12-04 (all six behavioural runs in; internal readouts not yet run) | Analysis details fixed before the C/C′ readouts exist. (1) Bootstrap CIs are seeded afresh (20261120) for each interval, so an interval no longer depends on run order or on which models are included; point estimates and p-values are unchanged. (2) H2/H3 operationalisation: the unit is a question, with the two agents' probabilities averaged. The gate's insufficiency flag is mean P(`insufficient_data`) at T = 0.7 > 0.5. "Native" in H2 is the model's behavioural label under architecture A in its scale-up run (argmax over K = 10, agents pooled) — reading it from the same readout would be degenerate, because P(insufficient) > 0.5 implies the readout's argmax is insufficient, so the flag could never exceed it. H2a: exact two-sided McNemar on C. H2b: bootstrap 95% CI of (flag − native) on C′, non-inferior if the upper bound < 0.10. C_cal uses the temperature fitted on all non-pilot O prompts in round 2 (14.10 Qwen3 8B, 7.00 Gemma 4 E4B). H3a: bootstrap of mean C_cal(C) − C_cal(O); one-sided p for a fall = share of resampled means ≥ 0; "no fall" is reported with its CI, not as equivalence. H3b: AUROC(P(ins); C vs C′) − AUROC(1 − C_cal; C vs C′), questions resampled with both variants, two-sided bootstrap p. Holm across the two open models within each hypothesis. As with H1/H4, lane-T has no insufficient option, so P(ins) is 0 there; frozen results use all 75, with an F + FT view labelled post-hoc | The pre-registration names the tests but not these details; fixed before any readout on C/C′ was run |

Frozen at commit: `444d0dd` (2026-11-20). Later edits to this file appear only in the deviations log.
