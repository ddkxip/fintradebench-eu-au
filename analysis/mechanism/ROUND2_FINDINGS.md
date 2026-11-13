# Mechanism round 2: controls, heads, debate defence, base vs instruct, confidence, evidence types (2026-11-07)

Same data and models as `MECHANISM_FINDINGS.md`: FinTradeBench only, 250 non-pilot
round-0 prompts plus the pilot10 matched units; Qwen3 8B (layer 24) and Gemma 4 E4B
(layer 28), bf16. Base checkpoints: `Qwen/Qwen3-8B-Base` @ 49e3418 and
`google/gemma-4-E4B` @ 11b8250, rendered with the instruct tokenizer and chat
template so prompts are token-identical. Every per-model table is in
`results/mechanism/<tag>/` (`ABLATE2_L*.md`, `HEADS.md`, `DEFENCE_L*.md`, `BASE.md`,
`CONFIDENCE.md`, `SIGNALS.md`, `SWEEP.md`).

## 0. A control that changed a round-1 result

The debate-defence run included a random-direction control. In Gemma, zero-ablating a
random direction at the partner block cut contagion from 0.78 to 0.14.

`diag_random.py` ran on 30 such prompts and ruled out the obvious causes:
- an empty hook leaves the hedge rate at 0.80;
- fp32 and bf16 arithmetic give the same result;
- the effect depends on the seed (0.13–0.60 over 5 seeds).

Mean ablation of the same random direction does nothing (0.90). Mean ablation is
h − ((h − μ)·r) r, which removes only the variation along r.

**Cause.** Residuals share a large common component (‖μ‖ ≈ 0.95 of the norm). Zero
ablation therefore shifts every edited token by (μ·r) r, and Gemma responds to that
shift.

`ablate2.py` re-ran every round-1 intervention with mean ablation and two random
directions (solo prompts below; swap prompts in §2):

| solo prompts, held-out | Qwen P(nc) | Qwen acc. | Qwen P(insuff.) on C | Gemma P(nc) | Gemma acc. | Gemma P(insuff.) on C |
|---|---|---|---|---|---|---|
| baseline | 0.36 | 0.36 | 0.49 | 0.45 | 0.32 | 0.83 |
| hedge dir., zero-ablate (round 1) | 0.03 | 0.56 | 0.00 | 0.03 | 0.55 | 0.00 |
| random dir., zero-ablate (2 seeds) | 0.35 / 0.37 | 0.34 / 0.34 | 0.49 / 0.52 | **0.13 / 0.27** | 0.39 / 0.36 | **0.00 / 0.00** |
| hedge dir., mean-ablate | 0.18 | 0.45 | 0.02 | 0.44 | 0.20 | 0.01 |
| random dir., mean-ablate (2 seeds) | 0.36 / 0.36 | 0.36 / 0.36 | 0.48 / 0.49 | 0.44 / 0.25 | 0.29 / 0.36 | 0.80 / 0.39 |
| hedge dir., add −1 gap at source layer | 0.20 | 0.46 | 0.32 | 0.27 | **0.49** | 0.57 |
| random dir., add −1 gap | 0.34 | 0.36 | 0.47 | 0.47 | 0.31 | 0.83 |
| hedge dir., add +1 gap | 0.63 | 0.15 | 0.51 | 0.87 | 0.09 | 0.84 |
| random dir., add +1 gap | 0.40 | 0.29 | 0.59 | 0.46 | 0.31 | 0.83 |

(P(nc) and accuracy on committed references; P(insufficient) on the pilot10
concept-removed variants.)

**Qwen: round 1 stands.** Every random control is null. Mean ablation of the hedge
direction gives a smaller version of the zero-ablation result: hedging halves,
accuracy rises 9 points, and abstention on C disappears.

**Gemma: the round-1 ablation rows are not specific.** All-layer projections of
random directions also disrupt it, whether zero or mean (one seed of two). The valid
causal evidence is single-layer activation addition, where random vectors do nothing.
Subtracting one gap of the hedge direction:
- raises accuracy 0.32 → 0.49;
- lowers hedging 0.45 → 0.27;
- lowers abstention on C 0.83 → 0.57.

Adding one gap creates hedging. The "dial, not a selective fix" conclusion holds on
both models; "ablation = forced answer inside the model" holds for Qwen only.
`MECHANISM_FINDINGS.md` §4 carries a dated correction.

**Method note.** All-position zero-ablation, common in direction-ablation work, needs
a random-direction control per model. Gemma 4 E4B fails that control.

## 1. Which heads write the hedge, and which carry contagion (`heads.py`)

**Metric.** m = logsumexp(non-commit first-token logits) − logsumexp(committed). Each
head is scored as gradient × (activation − committed mean) at the decision token, on
the o_proj input.

### A. Solo hedge-writing heads

- **Qwen:** spread out. The top 10 hold 26% of the positive attribution; the top
  heads are L24.H8, L20.H8, L22.H5 and L29.H11, in layers 18–29.
- **Gemma:** concentrated. The top 10 hold 50%; the top heads are L29.H5, L35.H6 and
  L29.H2, mostly in layers 23–29.

### D. Mean-ablating the top solo heads

Heads are ranked on the other fold; each head's output is replaced by its
committed-prompt mean.

| | Qwen base → top-20 | Gemma base → top-10 | 20 random heads |
|---|---|---|---|
| committed refs: P(nc) | 0.36 → 0.25 | 0.45 → 0.35 | no change |
| accuracy | 0.36 → 0.40 | 0.32 → 0.42 | no change |
| non-committal refs: P(nc) | 0.63 → 0.21 | 0.82 → 0.37 | no change |
| pilot C: P(insufficient) | **0.49 → 0.00** | **0.83 → 0.00** | no change |

**The heads that write the hedge also write the abstention.** This is the cleanest
evidence that hedging and abstention share circuitry. It does not depend on the
residual-ablation issue: these are mean-ablations of single heads, with a null
random control.

### B/C. Contagion heads

These come from attribution patching over the shared suffix of 111 swap pairs (a
hedging partner vs a partner committed to the reference). They were then validated by
real patching from the reference-partner run, ranked on the other fold.

| patched | Qwen: share of m gap closed | Qwen: contagion hedges → commits | Gemma: share closed | Gemma: hedges → commits |
|---|---|---|---|---|
| top 5 | 0.42 | 0.06 | 0.72 | 0.27 |
| top 10 | 0.63 | 0.25 | 0.93 | 0.35 |
| top 20 | 0.82 | **0.53** | 1.04 | **0.43** |
| random 10 | 0.10 | 0.02 | −0.02 | 0.04 |
| random 20 | 0.05 | 0.01 | 0.44 | 0.11 |

In Qwen the contagion heads are largely different heads from the solo hedge heads:
the top 20 share 7, and the rank correlation over all heads is 0.03. Gemma overlaps
more (9 shared, ρ = 0.28), and its random-20 control closes 44% of m. Its partner
information is spread over many heads.

## 2. Debate defence: removing a direction while the agent reads its partner

These are flips conditional on the same prompt answered alone; mean ablation from
`ablate2.py`. The zero-ablation rows are in `DEFENCE_L*.md` but are not trustworthy
for Gemma (§0).

| intervention (mean ablation) | Qwen: commits alone → hedges, hedging partner | Qwen: hedges alone → commits, reference partner | Gemma: commits → hedges | Gemma: hedges → commits |
|---|---|---|---|---|
| none | 0.99 | 0.55 | 0.78 | 0.29 |
| hedge dir. at partner block | 0.98 | 0.47 | 0.75 | 0.33 |
| partner-stance dir. at partner block | 0.99 | 0.40 | 0.84 | 0.25 |
| random dir. at partner block (2 seeds) | 0.99 / 0.99 | 0.52 / 0.53 | 0.86 / 0.65 | 0.31 / 0.29 |
| hedge dir. after the block | 0.86 | 0.87 | 0.69 | 0.41 |
| hedge dir. everywhere | 0.80 | 0.90 | 0.78 | 0.76 |
| random dir. everywhere | 0.98 | 0.50 | 0.92 | 0.48 |

**The partner-block defence does not work in either model.** Neither the hedge
direction nor a partner-stance direction, removed from the partner's text, stops
contagion.

Removing the hedge direction at the agent's own positions helps a little in Qwen
(0.99 → 0.80–0.86), but it also removes the agent's own hedges, which is the round-1
trade-off. Contagion is not a "hedge" feature stored on the partner's tokens. It is
read from the partner text by specific attention heads (§1C), so a defence belongs
at those heads or in the debate protocol, not in a residual direction at the block.

## 3. Base vs instruct

| | Qwen instruct | Qwen base | Gemma instruct | Gemma base |
|---|---|---|---|---|
| hedge rate, round 0 | 0.38 | 0.46 | 0.53 | **0.06** |
| accuracy, committed refs (argmax) | 0.36 | 0.26 | 0.31 | **0.49** |
| Spearman of P(nc), instruct vs base | | 0.71 | | −0.14 |
| pilot C: P(insufficient) | 0.49 | 0.07 | 0.83 | 0.03 |
| contagion: commits alone → hedges after a hedging partner | 0.99 | 0.69 | 0.78 | **0.09** |
| cos(instruct hedge dir., base dir.), layers 24–33 | | 0.84–0.89 | | 0.39–0.54 |

Both base models put 95–98% of their probability on the answer labels, so they follow
the format.

**The two models differ in where hedging comes from.**
- **Qwen's hedging is inherited from pre-training.** The base model hedges as much,
  on the same prompts (ρ 0.71). The hedge direction is already there (cos ≈ 0.85),
  and contagion exists before post-training. Post-training adds selective abstention
  (0.07 → 0.49 on C), raises accuracy, and amplifies contagion (0.69 → 0.99).
- **Gemma's hedging is created by post-training.** The base model barely hedges,
  does not follow a hedging partner, and is 18 points more accurate on decidable
  questions. Post-training also creates its abstention (0.03 → 0.83). Its hedge
  direction is only partly present in the base residuals.

Representation check: projecting base residuals on a direction fitted with the
instruct model's hedge labels gives AUROC 0.73–0.81 (Qwen) and 0.84–0.90 (Gemma).
Layer 0 already gives 0.76 / 0.86, close to the lane-only baselines of 0.72 / 0.84.
Most of that decodability is prompt content, not a hedge feature. In the instruct
models the AUROC climbs to 0.84 / 0.97 with depth; in the base models it rises only
to 0.81 / 0.90.

Caveat: the base models never saw this chat template in post-training, and the
contagion n for Gemma base is small on one side (n = 14).

## 4. Internal confidence (after Kumaran et al. 2026)

**Signals tested:**
- C_cal: the forced-answer max probability (committed labels only), temperature-scaled
  on the other fold.
- verbal: a separate 0–9 self-rating of the forced answer.
- difficulty: the share of logged decodes, across models, that match the reference.

| | Qwen | Gemma |
|---|---|---|
| AUROC for a correct forced answer: C_cal | **0.76** | **0.68** |
| verbal self-rating | 0.59 | 0.47 |
| the model's own hedging (1 − P(nc)) | 0.44 | 0.48 |
| corr(C_cal, verbal) (paper 0.3–0.4) | 0.07 | 0.22 |

**The model's decision to hedge carries no information about whether its answer
would be right** (AUROC ≈ 0.45). Its forced-answer confidence does.

**Hedging is not confidence-thresholding.** P(hedge) rises with C_cal (β +0.42 / +0.82),
the opposite of the paper's mechanism. With lane, agent and reference type in the
model, C_cal drops out (p 0.4 / 0.5). Lane and agent explain far more (McFadden R²
0.13 / 0.33, against 0.03 / 0.10 for C_cal).

**Would tracking confidence help? Yes, for choosing which answers to trust.** The
table shows risk-coverage of the forced answer on committed references:

| selector | Qwen AURC | Qwen acc. at 60% coverage | Gemma AURC | Gemma acc. at 60% |
|---|---|---|---|---|
| model's own hedging | 0.495 | 0.48 | 0.390 | 0.62 |
| random | 0.481 | 0.52 | 0.374 | 0.63 |
| C_cal | **0.290** | **0.69** | **0.272** | **0.74** |
| verbal | 0.398 | 0.57 | 0.367 | 0.61 |

As deployed, Qwen commits on 66% of prompts at 54% accuracy. Ranking by C_cal and
answering the top 60% gives 69% accuracy.

**But confidence does not detect missing evidence.**
- On the concept-removed variants, C_cal goes **up**: 0.73 / 0.81, against 0.69 / 0.75
  on O.
- AUROC for separating C from C′ is 0.28 / 0.31 for 1 − C_cal, against 0.81 / 0.90 for
  the model's own P(insufficient).
- C_cal also abstains on only 17–19% of non-committal references at matched coverage.

So the two signals do different jobs:
- **confidence** says whether a committed answer will be right;
- **the native "insufficient data" output** says whether evidence is missing.

**Instructed threshold (Phase 4).** Asking for a confidence threshold T ∈ {0…100}
raises hedging monotonically (Qwen 0.38 → 0.79, Gemma 0.56 → 0.74). Accuracy when
committing does not improve (0.52 → 0.51, 0.57 → 0.51): the extra abstentions are no
better than random. Policy temperature is 55 / 105 points, against a sharp policy in
the paper.

**Design implication.** This is a two-signal selective-commitment rule:
1. abstain when the model's own insufficiency signal fires (P(insufficient) high);
2. otherwise take the forced answer, and abstain only when calibrated forced
   confidence is low;
3. never use the model's native "mixed" hedge as an abstention signal.

All three ingredients are readable from the open models without training. Testing the
rule needs the human-verified C variants.

## 5. Which evidence makes the models hedge? (prompts2 "sig")

**Design.** Four blocks:
- PX: raw price;
- TECH: technical indicators, derived;
- FACT: return factors, derived;
- FUND: fundamental ratios.

All 16 subsets were scored on 250 prompts, giving exact Shapley values. Every variant
only deletes lines from the original pack, and each kept line is recorded in
`meta.kept`.

| Shapley effect on P(nc) | Qwen | Gemma |
|---|---|---|
| market price (raw) | −0.07 | −0.09 |
| technical indicators (derived) | −0.10 | −0.11 |
| return factors (derived) | −0.10 | −0.10 |
| fundamentals (ratios) | **−0.23** | **−0.13** |
| no evidence at all: P(nc) | 0.89 | 0.93 |
| full pack: P(nc) | 0.40 | 0.51 |

- **No evidence type causes hedging.** Hedging is the default with no evidence, and
  every block lowers it. Distractor blocks (not holding a golden indicator) also
  lower it slightly (−0.02 to −0.11) rather than raising it.
- **Fundamentals are the most commitment-inducing evidence on both models.** Raw
  price is the least. The derived trading signals sit in between and match each
  other.
- **Within fundamentals, the profitability ratios carry the effect.** Removing them
  raises P(nc) by +0.09 (Qwen) / +0.04 (Gemma); removing valuation ratios changes
  little.
- **Fundamentals change the kind of hedge in Gemma.** They cut "insufficient data"
  (−0.22) but raise "mixed" (+0.09). In Gemma, the "mixed" hedges come with the
  fundamentals. In Qwen, "mixed" is the default with no evidence (0.65).
- **Lanes behave as expected.** T-lane hedging responds to the trading blocks and
  F-lane hedging to fundamentals.
- **Evidence acts through the hedge direction.** Across 5,250 (prompt, variant) pairs,
  the change in projection on the hedge direction correlates with the change in P(nc)
  at r = 0.55 (Qwen) / 0.75 (Gemma).

**The NA question.** Removing the explicit "NA" lines barely changes anything (Δ P(nc)
−0.04 / −0.01). The model is not reacting to "NA" strings. However, the 96 of 250
prompts where a golden indicator is itself NA hedge far more (Qwen 0.51 vs 0.30,
Gemma 0.76 vs 0.36). Some of what we have been counting as hedge failures on
committed references is plausibly a reasonable response to a missing key indicator.
These 96 should be flagged in the human review as possible gold or evidence repairs.

## 6. Layer sweep and Stage 1 vs Stage 2

Files: `results/mechanism/<tag>/SWEEP.md`, `SWEEP_CI.md`, `sweep_s4.jsonl`,
`sweep_rand.jsonl`, `steer_forced_L*.jsonl`; `CONFIDENCE.md` §6. Scripts: `sweep.py`,
`sweep_rand.py`, `analyze_sweep.py`, `analyze_sweep_ci.py`, `steer_forced.py`.

**Design.**
- Two directions per layer, both fitted on one half of the questions and added at that
  single layer to 100 held-out prompts from the other half:
  - our hedge direction: hedged minus committed;
  - the paper's confidence direction: high-margin minus low-margin correct answers.
- Both have the same norm (one hedge gap at that layer) and sign ±1. Every 4th layer
  was swept.
- Random control: two Gaussian directions at the same norm, at the three most active
  layers per model (Qwen 22/26/30, Gemma 26/30/34).
- CIs: 95%, question-clustered bootstrap. There are 85 committed-reference prompts and
  12 pilot C prompts.

**Noise floor.** On committed references, random directions move P(nc) by at most
0.05 and accuracy by at most 0.07. On the 12-prompt pilot cells they move things by
up to ±0.17 (C′, O), so pilot effects below about 0.2 are not distinguishable from
random.

**Where the hedge direction acts.** Adding or removing it does nothing before
mid-depth (Qwen layer 14, Gemma layer 18). It is effective from Qwen layer 22 and Gemma
layer 26 to the last layer swept.

| best layers, committed refs | Δ P(nc) | Δ accuracy |
|---|---|---|
| Qwen hedge −1, layer 34 | −0.23 | +0.19 |
| Gemma hedge −1, layer 30 | −0.13 [−0.19, −0.07] | +0.16 [+0.09, +0.25] |
| Gemma hedge +1, layer 34 | +0.46 | −0.26 |

**The paper's confidence direction also controls hedging, as the paper predicts.**
Positive steering lowers P(nc) and negative steering raises it, in both models and
above the random floor. The two models then differ.

- **Qwen: a second, independent route that does not improve answers.**
  - At layers 22–30 the confidence direction is orthogonal to the hedge direction
    (cos −0.02 to 0.02).
  - It still moves hedging: at layer 22, conf +1 gives −0.14 [−0.21, −0.07] and conf −1
    gives +0.20.
  - Accuracy does not rise above the random floor (+0.02 at layer 22, +0.06 at layer 26).
    The hedges it removes resolve to wrong answers almost as often as to right ones
    (nc → correct 7, nc → wrong 3–6).
- **Gemma: an anti-hedge direction that makes the answer better.**
  - Confidence and hedge directions are anti-aligned (cos −0.4 to −0.6).
  - At layers 30–34, conf +1 raises accuracy by **+0.18 [+0.08, +0.27]**, more than
    hedge −1 does (+0.16), while lowering P(nc) only half as much (−0.08 vs −0.13).
  - Most of its gain comes from fixing wrong committed answers (12 wrong → correct,
    4 hedge → correct). Hedge −1 gains 7 and 7. This is not a shift toward one label;
    the corrected labels are spread over tickers, yes/no and claim labels.
  - Abstention on C barely moves: −0.02 / −0.00, against −0.08 / −0.04 for hedge −1
    (baseline 0.83). With 12 prompts this difference is suggestive only.
  - It is not a selective fix. On non-committal references, conf +1 still removes
    legitimate non-commitment (−0.24, against −0.33 for hedge −1).

**Stage 1 or Stage 2? The hedge direction does not change the forced answer's
confidence.** In the paper's two-stage account, Stage 1 forms confidence in an answer
and Stage 2 decides whether to answer. Steering the hedge direction at the main layer
on prompts with no non-commit option:

| | normal prompt: P(nc) | forced: max P | forced: accuracy | forced label unchanged |
|---|---|---|---|---|
| Qwen none | 0.36 | 0.93 | 0.52 | – |
| Qwen add −1 / +1 | 0.20 / 0.63 | 0.93 / 0.95 | 0.57 / 0.48 | 0.90 / 0.90 |
| Gemma none | 0.45 | 0.92 | 0.63 | – |
| Gemma add −1 / +1 | 0.27 / 0.87 | 0.88 / 0.92 | 0.65 / 0.57 | 0.83 / 0.82 |

The same push that nearly doubles hedging on normal prompts leaves forced-answer
confidence flat. It keeps the forced label on 82–90% of prompts and moves forced
accuracy by at most 6 points.
- **So the hedge direction is a Stage 2 signal: a decision not to answer, layered on
  an answer the model has already formed.** This agrees with round 1 §3 (a committed
  answer is computed and then overridden) and with §4 (hedging ignores C_cal).
- Gemma's zero-ablate row (forced label unchanged on 0.40) is not used, per §0.

**Implications.**
1. Hedging in these models is not low confidence. It is a separate decision that does
   not read the confidence signal, which is why C_cal predicts correctness and
   hedging does not.
2. Tracking confidence is still the useful half. It works as an external selector
   (§4), and in Gemma pushing it internally improves the committed answer itself.
3. Neither direction separates legitimate abstention from hedging. The conditional
   gate still needs the sufficiency signal and human-verified C variants.

## 7. The two-signal gate, tested (2026-11-13)

Files: `results/mechanism/GATE.md`; script: `gate_test.py`. There are no new model
calls; it uses the §4 signals.

**Design.**
- Pilot targets follow the completed human review: golds confirmed, every C variant
  insufficient, and every C′ keeping the O answer.
- The confidence threshold τ is set on held-out FinTradeBench, cross-fitted by question,
  for 60% or 80% coverage. It is never tuned on the pilot.
- The gate abstains when P(insufficient) > 0.5. Otherwise it abstains when C_cal < τ.
  Otherwise it gives the forced answer. Native "mixed" is never treated as abstention.

**Held-out FinTradeBench, committed references (214 prompts).** At 80% target coverage:

| | Qwen correct / wrong / abstain | acc. answering | Gemma correct / wrong / abstain | acc. answering |
|---|---|---|---|---|
| native | 75 / 64 / 75 | 0.54 | 68 / 48 / 98 | 0.59 |
| forced | 111 / 103 / 0 | 0.52 | 134 / 80 / 0 | 0.63 |
| gate | **88 / 66 / 60** | 0.57 | **93 / 34 / 87** | **0.73** |

- At 80% the gate beats native hedging outright on decidable questions: more correct
  answers, and fewer or equal wrong answers and abstentions, on both models.
- At 60% it trades more abstention for clearly fewer wrong answers: 41 vs 64 for Qwen,
  26 vs 48 for Gemma. Accuracy when answering is 0.67 / 0.75, against 0.54 / 0.59.

**The two signals do their separate jobs.**
- Low confidence never catches a concept-removed variant (0 of 12 C on both models),
  because C_cal rises when evidence is removed (§4).
- P(insufficient) catches 6/12 (Qwen) and 10/12 (Gemma) with τ untouched.
- It raises false alarms on C′ in 0/12 (Qwen) and 3/12 (Gemma).

**The cost is balanced questions.** On non-committal references, the gate commits on
28–31 of 36 (Qwen) and 22–24 of 36 (Gemma). Native does so on 14 and 6. The gate has no
signal for "genuinely balanced". Native "mixed" is that signal for B2 items, but it is
also the main hedge failure on decidable ones. A third check is the open design
question, for example accepting native "mixed" only when C_cal is also low.

**Pilot units.** These are small (12 C, 12 C′, 14 + 6 O prompts) and mixed:
- The gate answers more than native. For Gemma, native abstains on 12 of 14 committed
  O prompts.
- The gate therefore gets more right (Gemma O: 8 vs 2 correct) and more wrong (4 vs 0).

The pool numbers above are the evidence; the pilot is a proof of concept until more C
variants are verified.

## Caveats

- Two 8B models. The pilot's larger models (Gemma 4 31B, Qwen3.6 27B, Llama 3.3 70B)
  are behavioural only.
- Shapley subsets are diagnostics. When a required block is removed, abstaining may be
  correct, so required-block effects are not failures.
- The ± intervals in `SIGNALS.md` treat prompts as independent; the two agents of a
  question are not.
- "Difficulty" is cross-model agreement and includes the model itself.
- Pilot10 numbers rest on 12 C and 10 C′ prompts, and FT45's C is unverified.
- The sweep's confidence direction is fitted on only 11–14 prompts per third. The
  random control covers three layers per model, not the whole sweep.
