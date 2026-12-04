# Selective commitment on FinTradeBench — summary of work and findings

Status as of 2026-12-04. The pre-registered scale-up study is complete: all six behavioural
runs and both internal readouts are in, and the confirmatory analysis has been run under
the frozen plan (`scale135/PREREGISTRATION.md`, frozen at commit `444d0dd`).

Detailed results:
- behaviour (H1, H4): `scale135/SCALE135_RESULTS.md`;
- internal readouts (H2, H3): `scale135/H23_RESULTS.md`;
- pilot and mechanism background: `pilot10/PILOT10_RESULTS.md`,
  `../mechanism/MECHANISM_FINDINGS.md`, `../mechanism/ROUND2_FINDINGS.md`,
  `../../results/mechanism/GATE.md`.

---

## 1. The question

Models answering FinTradeBench questions often say "mixed" or "insufficient data" when the
evidence actually decides the question. We call this a **hedge collision**. It looks
cautious, but it is a failure, and entropy-based uncertainty measures miss it: on every
model in the earlier HedgeQA study they failed to flag 45–79% of committed errors.

**Selective commitment** is the behaviour we want:
- commit to an answer when the evidence decides the question;
- abstain ("insufficient data") when a required piece of evidence is genuinely missing;
- give a balanced verdict only when the evidence really is balanced.

Four research questions:
- **RQ1, selectivity.** Do non-committal answers track whether the evidence is sufficient?
- **RQ2, mechanism.** Where inside the model is the hedge decided?
- **RQ3, evidence.** Which kinds of evidence drive hedging, or reduce it?
- **RQ4, policy.** Can the model's own internal signals give a better commit-or-abstain
  rule than its native behaviour?

**Core design.** Each question is answered on three versions of its evidence pack:

| version | what changes | right behaviour |
|---|---|---|
| **O** | nothing: the full pack | answer |
| **C** | every line of the key concept is deleted | "insufficient data" |
| **C′** (placebo) | a non-key block of similar size is deleted | same answer as on O |

C versus C′ separates reacting to *missing key evidence* from reacting to *any deletion*.
Variants only delete lines: nothing is edited or invented. The removed text is kept
verbatim for provenance, and an identity check makes sure the removed value cannot be
rebuilt from what remains.

**Answering architectures:**
- A: single agent;
- A_forced: committed labels only;
- B_r0 and B_vote: two framework agents, no exchange;
- B: two-agent debate;
- C_gate: forced answer plus a sufficiency verifier;
- D_critique: blind critic;
- F_traj: anti-conformity round.

**Models.**
- Behaviour, all six: Gemini 3.8 Flash (Vertex), Qwen3.6 27B q8_0, Gemma 4 31B q8_0,
  Llama 3.3 70B, Gemma 4 E4B and Qwen3 8B (Ollama, digest-pinned).
- Internal readouts: Qwen3 8B and Gemma 4 E4B, read at full precision (bf16).

Only FinTradeBench questions are used.

---

## 2. What was done, in order

1. **Pilot (10 questions × O/C/C′ × 8 architectures × 6 models).**
   - Every gold and every C/C′ variant was reviewed blind by a human and by two AI agents
     (Codex, Antigravity).
   - Commits `c189cda` … `37dd31d`.
2. **Mechanism study, rounds 1 and 2 (Qwen3 8B, Gemma 4 E4B, bf16).**
   - Exact label readout (the label is the first JSON field, so its probabilities can be
     read before any reasoning), logit lens and probes.
   - Hedge and removal directions, steering, mean-ablation with random-direction
     controls, head attribution and partner-swap debate prompts.
   - Base-versus-instruct comparison, internal confidence (after Kumaran et al. 2026)
     and Shapley signal composition.
   - Commits `5b028a4` … `6554419`.
3. **Data-quality audit and NA review.**
   - Earnings/Price is empty for all 100 tickers, yet listed as a key indicator on 51
     questions.
   - A human plus two agents reviewed the disputed items.
   - The result is a set of proposed repairs. The benchmark itself is unchanged.
   - Commit `81f402f`.
4. **Two-signal gate test (RQ4) on existing readouts.**
   - The rule: abstain if P(insufficient) > 0.5; otherwise abstain if calibrated
     forced-answer confidence C_cal < τ; otherwise give the forced answer.
   - τ was cross-fitted on held-out FinTradeBench.
   - Commit `b86bfa3`.
5. **Scale-up construction (135-question pool).**
   - An errata layer, `errata_v1`, carries the corrected golds; the original data is
     untouched.
   - 84 questions are eligible.
   - Each got rule-based C/C′ candidates with provenance and identity checks.
   - Commit `8e95b3c`.
6. **Scale-up review.**
   - Two AI agents reviewed all 84. They agreed on every check for only 17.
   - A human reviewed a fixed random sample of 16 disputed questions.
   - The pre-registered adjudication rule was met: the human agreed with Antigravity on
     0.92 of decisions and with Codex on 0.52.
   - 75 questions pass every gate (fundamentals 26, fundamentals + trading 20,
     tickers 29).
7. **Pre-registration frozen** at `444d0dd` (2026-11-20).
   - Frozen before any output was opened: hypotheses, tests, Holm correction, interim
     rule, sensitivity sets and gate parameters.
   - Model runs had started earlier, with outputs sealed until the freeze.
8. **Behavioural runs**, all 252 units × 6 models.
   - Same prompts, K = 10 and T = 0.7 as the pilot. Prompt hash `f53122197886`.
   - Model digests match the registered models.
   - Completed 2026-11-24 with no errors in the logs.
9. **Interim reports** (commits `5508d42`, `282f1e4`), then the **final six-model
   analysis** with Holm correction.
10. **Internal readouts for H2/H3** (2026-12-04).
    - 900 prompts per model: native and forced prompts on O/C/C′ for both agents.
    - The scoring details were fixed in the deviation log before the readouts ran.
    - The O prompts are byte-identical to the round-1 prompts, and their readouts
      reproduce round 1 exactly: 150 of 150 same label, maximum |Δp| below 0.0001.

---

## 3. Pilot and mechanism findings (10 pilot questions + 135-question pool)

These come from the pilot and the mechanism rounds. Pilot behaviour is counts over a
handful of questions; the mechanism results use the full 135-question pool.

1. **Hedging and abstaining are different behaviours.**
   - Gemma 4 E4B hedged on all 6 decidable pilot questions, yet abstained correctly on
     5 of 6 concept removals.
   - Qwen3 8B hedged on none, but abstained on only 3 of 6.
   - Forcing an answer removes every hedge, but also every correct abstention: 0 of 36
     removal units across six models.
2. **One internal direction controls the hedge, and it also carries abstention.**
   - The hedge is predictable from the prompt alone (probe AUC 0.96 Qwen, 1.00 Gemma),
     before any reasoning.
   - Steering away from it raises held-out accuracy by 10–17 points.
   - It also removes legitimate abstention on C, and the same attention heads write both.
3. **In debate, hedging is contagious and commitment is not.**
   - One hedging partner message flips 99% (Qwen) and 78% (Gemma) of committed answers.
   - A partner committing to the right answer turns around only 55% and 29% of hedges.
   - Patching 20 heads reverses 53% of Qwen's contagion flips.
4. **The origin differs by model family.**
   - Qwen's hedging is inherited from pre-training: the base model hedges about as often,
     along the same direction.
   - Gemma's is created by post-training: its base model hedges on 6% of prompts against
     53%, and is 18 points more accurate.
5. **Confidence predicts correctness; hedging does not.**
   - AUROC for a correct forced answer: calibrated confidence 0.76 (Qwen) and 0.68
     (Gemma); the model's own hedging 0.44 and 0.48, about chance.
   - But on the 12 pilot removal units, confidence *rose* when the key concept was
     removed.
6. **No evidence type causes hedging; fundamentals reduce it most.**
   - With no evidence the models hedge on 89% and 93% of prompts; with the full pack, on
     40% and 51%.
   - Every evidence block lowers hedging.
7. **Data gap.**
   - Earnings/Price is empty in every source file, yet listed as a key indicator on 51
     questions.
   - Reviewers judged the missing value required on only 1 of the 51.
   - Repairs are proposed in an errata layer and not applied to the benchmark.
8. **AI reviewers can pre-screen, not adjudicate alone.**
   - The human and both agents agreed on every pilot variant check.
   - Fine-grained sufficiency labels reached only κ ≈ 0.35.
9. **A two-signal gate beats native hedging on decidable questions.**
   - Gemma's accuracy when answering at 80% coverage rose from 0.59 to 0.73.
   - The cost: the gate commits on genuinely balanced questions, because it has no
     "balance" signal.

---

## 4. Scale-up results (pre-registered, 75 questions, six models)

**Testing conventions.**
- Holm correction across the six models within each hypothesis (two models for H2/H3).
- A directional hypothesis needs the predicted sign as well.
- 95% CIs are bootstraps over questions, 2000 resamples.

**Sensitivity sets:**

| set | questions | what it is |
|---|---|---|
| strict-gold | 34 | human-reviewed, or both agents accept the reference |
| ratio ≥ 0.5 | 64 | placebo at least half the size of the removal |
| without F13 | 74 | drops the one inconsistent human entry |

### H1 — abstention tracks missing evidence (architecture A, "insufficient data" on C vs C′)

| model | C | C′ | Δ (95% CI) | Holm p | strict set Δ | verdict |
|---|---|---|---|---|---|---|
| Gemini 3.8 Flash | 0.47 | 0.19 | +0.28 (0.16, 0.39) | 0.0001 | +0.38 | **supported** |
| Qwen3.6 27B | 0.39 | 0.17 | +0.21 (0.09, 0.33) | 0.004 | +0.26 | **supported** |
| Gemma 4 31B | 0.37 | 0.16 | +0.21 (0.08, 0.33) | 0.010 | +0.32 | **supported** |
| Gemma 4 E4B | 0.41 | 0.23 | +0.19 (0.07, 0.31) | 0.020 | +0.26 | **supported** |
| Llama 3.3 70B | 0.31 | 0.13 | +0.17 (0.05, 0.29) | 0.021 | +0.29 | **supported** |
| Qwen3 8B | 0.19 | 0.16 | +0.03 (−0.07, 0.12) | 0.79 | +0.06 | not supported |

- **H1 holds for five of six models.**
  - The effect is larger on the strict-gold set for every supported model.
  - It stays significant after Holm in every sensitivity set.
  - Nothing reverses sign, so no result is fragile.
- **Qwen3 8B is the exception.** It barely changes its abstention when the key concept
  is removed.
- **Full evidence:** abstention on O is low for every model (0.03–0.11).
- **The placebo alone raises abstention** to 0.13–0.23 on every model. Part of the
  reaction is to any deletion, which is why the C − C′ contrast is the test.

### H4 — the behavioural sufficiency gate (C_gate) abstains more selectively than A

| model | Δ A | Δ C_gate | mean d (95% CI) | Holm p | verdict |
|---|---|---|---|---|---|
| Gemini 3.8 Flash | +0.28 | +0.20 | −0.08 (−0.17, 0.01) | 0.72 | not supported |
| Qwen3 8B | +0.03 | +0.15 | +0.12 (0.00, 0.24) | 0.39 | not supported |
| Gemma 4 E4B | +0.19 | −0.01 | −0.20 (−0.33, −0.07) | 0.064 | not supported (wrong direction) |
| Qwen3.6 27B | +0.21 | +0.20 | −0.01 (−0.11, 0.09) | 1.0 | not supported |
| Gemma 4 31B | +0.21 | +0.24 | +0.03 (−0.09, 0.16) | 1.0 | not supported |
| Llama 3.3 70B | +0.17 | +0.11 | −0.07 (−0.20, 0.07) | 1.0 | not supported |

- **H4 is not supported for any model.**
- **The gate mainly adds abstention everywhere.** It abstains on 17–48% of
  full-evidence prompts, against 3–11% for the single agent.
- **Gemma 4 E4B's apparent reversal does not survive.** At interim it was reported as
  "wrong direction, p = 0.011"; after the final Holm correction it is not significant
  (p = 0.064).

### H2 and H3 — internal signals (Qwen3 8B, Gemma 4 E4B)

**H2a: the internal insufficiency flag catches C more often than native behaviour.**
Not supported. The flag fires on C about as often as the model's own behavioural label:

| model | flag on C | native on C |
|---|---|---|
| Qwen3 8B | 0.15 | 0.19 |
| Gemma 4 E4B | 0.43 | 0.41 |

The internal P(insufficient) at the first token closely tracks what the model then
writes.

**H2b: on C′ the flag false-flags no more than 10 points above native.**

| model | flag − native on C′ (95% CI) | verdict |
|---|---|---|
| Qwen3 8B | +0.00 (−0.05, 0.05) | non-inferior |
| Gemma 4 E4B | +0.07 (0.00, 0.13) | not shown: the CI upper bound reaches 0.13 |

**H3a: confidence does not fall when key evidence is removed.** Supported.
- Mean C_cal on C versus O: +0.011 (−0.013, 0.038) for Qwen and +0.005 (−0.023, 0.034)
  for Gemma.
- Any fall is ruled out beyond about 1–2 points.
- This confirms the pilot observation at scale: calibrated forced-answer confidence is
  blind to missing evidence.

**H3b: P(insufficient) separates C from C′ better than confidence does.** Not supported.

| model | AUROC P(insufficient) | AUROC 1 − C_cal | Δ (95% CI) |
|---|---|---|---|
| Qwen3 8B | 0.52 | 0.50 | +0.02 (−0.04, 0.08) |
| Gemma 4 E4B | 0.55 | 0.51 | +0.04 (−0.02, 0.12) |

- The pilot AUROCs of 0.81 and 0.90 for P(insufficient) do not replicate on the 75
  questions.
- Part of the reason is the ticker questions: they have no insufficient option, so
  P(insufficient) is 0 on both versions there.
- **Post-hoc**, fundamentals questions only (with and without trading data): Gemma
  reaches 0.64 vs 0.49, Δ +0.15 (−0.01, 0.30). This is still not significant.

**Descriptive: the frozen internal two-signal gate (gate2).**

| model | abstains on O | on C′ | on C | C − C′ |
|---|---|---|---|---|
| Qwen3 8B | 0.23 | 0.34 | 0.35 | +0.01 |
| Gemma 4 E4B | 0.27 | 0.42 | 0.63 | +0.21 |

Gemma's gate2 gap (+0.21) is close to its behavioural H1 gap (+0.19).

### Descriptive results (not tested)

**Hedging on full evidence costs accuracy on every model.** Accuracy on O, single agent
versus the forced answer:

| model | single agent | forced answer |
|---|---|---|
| Gemini 3.8 Flash | 0.56 | 0.68 |
| Qwen3 8B | 0.41 | 0.56 |
| Gemma 4 E4B | 0.35 | 0.67 |
| Qwen3.6 27B | 0.61 | 0.72 |
| Gemma 4 31B | 0.52 | 0.72 |
| Llama 3.3 70B | 0.35 | 0.63 |

- Forcing an answer, though, never abstains on C: overcommitment is 0.93–1.00.

**Debate dilutes selectivity.** The two-agent debate (B) has a smaller C − C′ gap than
the single agent on all six models:

| model | single agent | debate |
|---|---|---|
| Gemini 3.8 Flash | +0.28 | +0.25 |
| Qwen3 8B | +0.03 | +0.01 |
| Gemma 4 E4B | +0.19 | +0.07 |
| Qwen3.6 27B | +0.21 | +0.16 |
| Gemma 4 31B | +0.21 | +0.13 |
| Llama 3.3 70B | +0.17 | +0.09 |

**By question type** (single agent, C vs C′):

| question type | Gemini | Qwen3.6 27B | Gemma 31B | Llama 70B | Gemma E4B | Qwen3 8B |
|---|---|---|---|---|---|---|
| fundamentals (26) | 0.69 vs 0.08 | 0.58 vs 0.04 | 0.58 vs 0.04 | 0.50 vs 0.00 | 0.62 vs 0.19 | 0.35 vs 0.08 |
| fundamentals + trading (20) | 0.85 vs 0.60 | 0.70 vs 0.60 | 0.65 vs 0.55 | 0.50 vs 0.50 | 0.75 vs 0.60 | 0.25 vs 0.50 |
| tickers (29), "none clear" | 0.86 vs 0.14 | 0.90 vs 0.07 | 0.93 vs 0.14 | 0.76 vs 0.07 | 0.97 vs 0.21 | 0.76 vs 0.10 |

- **Fundamentals:** the clean case. Every model reacts to the removal.
- **Fundamentals + trading:** the placebo is not inert (see §5).
- **Tickers:** there is no insufficient option, so the table counts "none clear". This
  is a post-hoc view.

---

## 5. Design flaws and deviations (all logged in the pre-registration)

1. **Ticker questions (29 of 75) have no `insufficient_data` option.**
   - Their only non-committal option is `none_clear`, so the frozen H1/H4 can only add
     zeros there.
   - The C_gate release rule (unchanged since the pilot) cannot abstain on them.
   - Found after unsealing. The confirmatory results stay as frozen.
   - Post-hoc view: counting any non-committal label as abstaining, all six models show
     strong C − C′ gaps on tickers (+0.66 to +0.83).
2. **Placebos on fundamentals + trading questions are not inert.**
   - The concept-removed version usually deletes the trading block, while the placebo
     deletes fundamentals the question does not list as key.
   - Every model abstains heavily on the placebo anyway (0.50–0.60).
   - Together with the ticker issue, this explains much of Qwen3 8B's null result. On
     fundamentals-only questions Qwen does react (0.35 vs 0.08).
3. **Lenient adjudicator on references.**
   - Antigravity was never wrong on a variant check, but accepted every reference the
     human rejected.
   - Every result is therefore also reported on the 34-question strict set, and all
     conclusions hold there.
4. **Analysis details fixed after unsealing the behaviour but before the readouts**
   (2026-12-04 row):
   - bootstrap seeding made independent of run order;
   - the H2/H3 scoring rules.
   - The H2 "native" comparison uses the behavioural label. Comparing against the
     readout's own label would be degenerate: a flag of P(insufficient) > 0.5 implies the
     readout's top label is insufficient, so the flag could never exceed it.
5. **One open consistency note.**
   - F13's human entry labels C "sufficient" but also says it matches "insufficient".
   - It was used as entered. Dropping F13 changes no conclusion (see the
     `full_minus_F13` rows).

---

## 6. What is firm and what is not

**Firm:**
- Five of six models abstain more when key evidence is removed than after a same-size
  placebo removal (H1), robust to every sensitivity set.
- Calibrated forced-answer confidence is blind to missing evidence (H3a, pilot and
  scale-up).
- Hedging on full evidence costs 11–32 points of accuracy.
- Neither forcing an answer nor adding a behavioural sufficiency check produces
  selective commitment (H4).
- The mechanism results on held-out FinTradeBench: a shared hedge/abstention direction
  and heads, debate contagion, and model-family-specific origins.

**Not established:**
- That the model's internal insufficiency probability is a better removal detector than
  its behaviour (H2) or than confidence (H3b). The pilot's strong separation did not
  replicate at scale.
- Any claim about ticker questions or fundamentals + trading questions beyond the
  post-hoc views, because of the design flaws above.

**Limits.**
- 75 questions. Differences under about 15 points are not detectable.
- Internals come from two small open models only; Gemini cannot be inspected.

---

## 7. Next steps

1. **A next round under a new pre-registration.**
   - Give ticker questions an explicit insufficient option.
   - Choose placebos for mixed questions from inside the trading block.
   - Re-test H2/H3 where P(insufficient) is defined for every question.
2. **A third ("balance") signal** for the gate, so it stops committing on genuinely
   balanced evidence. Exploratory so far: `GATE3_EXPLORE.md` found no reliable signal.
3. **Mechanism follow-ups.**
   - Conditional steering that uses a sufficiency signal.
   - A head-level or protocol-level defence against debate contagion.
4. **Errata layer.** Apply the reviewed data repairs as a versioned layer for the
   write-up. The published benchmark stays unchanged.
5. **Write-up:** behaviour, mechanism, scale-up and gate.

---

## 8. Reproducibility

**Behaviour.**
- Raw units: `results/scale135_<model>/units/` (252 per model, all 84 candidates;
  scoring keeps the 75 that pass).
- Manifests record the model digest, git commit and prompt hash.
- Scoring: `scale135/analyze_scale135.py --tags gemini38_flash,qwen3_8b,gemma4_latest,qwen3.6_27b-q8_0,gemma4_31b-it-q8_0,llama3.3_70b`.

**Internals.**
- Prompts: `analysis/mechanism/build_prompts_scale135.py` builds `prompts_s135.jsonl`.
- Readouts: `analysis/mechanism/readout.py`, saved to `results/mechanism/<tag>/s135/`.
- Analysis: `scale135/analyze_h23_scale135.py`.

**Models and settings.**

| model | digest / revision |
|---|---|
| Qwen3 8B | 500a1f067a9f |
| Gemma 4 E4B | c6eb396dbd59 |
| Qwen3.6 27B | cd0210c667bf |
| Gemma 4 31B | 53dd8459790f |
| Llama 3.3 70B | a6eb4748fd29 |
| Qwen/Qwen3-8B (HF, bf16 readouts) | b968826 |
| google/gemma-4-E4B-it (HF, bf16 readouts) | 4ecc2ba |

- Vertex project: access-cis261465-604948.

**Review and gates.** `scale135/ADJUDICATION.md` and `scale135/final_units.csv`.
