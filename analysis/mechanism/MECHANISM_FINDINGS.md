# What causes the hedging: first activation-level results (2026-11-06)

**Data.** FinTradeBench only: the 139 headline-eligible questions minus 4 whose
evidence pack is still empty (F23, F45, F49, FT19), so 135 questions × 2 agents = 270
round-0 prompts. The prompts are byte-identical to `src/runner.py`. The 17 questions
repaired after the evidence-coverage bug use their `evfix_*` decodes. The pilot10
matched units (O / C / C′) are held out from every fitted direction and probe.
Other HedgeQA sources are not used: none of their natural items has a non-committal
gold and they rarely hedge, so they carry no hedge signal (see the 2026-09-16 verdict).

**Models.** `Qwen/Qwen3-8B` @ b968826 and `google/gemma-4-E4B-it` @ 4ecc2ba
(= Ollama `gemma4:latest`, same width 2560), bf16, transformers 5.22.2, on the
workstation (`~/interp`). Residuals (`resid_last.npy`, 234–321 MB) stay on the
workstation; everything else is in `results/mechanism/<tag>/`.

**Method.** The runner's decodes begin `{"label": "`, so the label is chosen before
any rationale is written. We teacher-force that prefix and read:
- the exact probability of each label, scored as a full continuation that closes on
  any `"`-initial token;
- a logit lens per layer;
- the residual at that position.

"Hedge" = P(non-commit labels) > 0.5 at the runs' T = 0.7.

Scripts: `build_prompts.py`, `readout.py`, `analyze_readout.py`, `steer.py`,
`analyze_steer.py`.

## 1. Full precision reproduces the logged behaviour

| | agreement with Ollama decodes | corr. of P(non-commit) | hedge rate bf16 / logged |
|---|---|---|---|
| Qwen3 8B | 0.86 | 0.80 | 0.38 / 0.37 |
| Gemma 4 E4B | 0.91 | 0.87 | 0.53 / 0.59 |

## 2. The hedge is decided before any reasoning is written

A linear probe on the last prompt token (5-fold, grouped by question) predicts
"will hedge":

| | lane-only baseline AUC | best probe AUC | mid-depth AUC |
|---|---|---|---|
| Qwen3 8B | 0.72 | 0.96 (layer 27/36) | 0.85 (layer 20) |
| Gemma 4 E4B | 0.84 | 1.00 (layer 36/42) | 0.98 (layer 24) |

## 3. On many hedges a committed answer is computed and then overridden

On hedged prompts whose reference is committed:
- **Qwen:** the best committed label from the same logits equals the reference on
  0.64 of them, against 0.56 accuracy where it commits.
- **Gemma:** 0.58 against 0.59.

So hedged questions are not the ones the model gets more wrong.

The logit lens shows the reference label ahead of the non-commit labels at some
second-half layer on 0.60 (Qwen) and 0.73 (Gemma) of these prompts. Non-commit
then stays dominant only from the last layers: median layer 31/36 (Qwen) and 28/42
(Gemma). The lens is noisy at intermediate layers, so read this as direction, not
precision.

## 4. One direction causally controls non-commitment — including abstention

**Hedge direction.** The hedge direction is mean(hedged) − mean(committed). It is
fitted on half the questions and tested on the other half. The interventions:
- **Ablation:** project the direction out at every layer.
- **Activation addition:** add it at one layer (Gemma 28, Qwen 24), scaled in units
  of the class-mean gap.

| held-out FinTradeBench, committed references | Gemma P(nc) | Gemma acc. | Qwen P(nc) | Qwen acc. |
|---|---|---|---|---|
| baseline | 0.45 | 0.32 | 0.36 | 0.36 |
| ablate | 0.03 | **0.55** | 0.03 | **0.56** |
| add −1 gap | 0.27 | 0.49 | 0.20 | 0.46 |
| add −2 gaps | 0.13 | 0.53 | 0.14 | 0.48 |
| add +1 gap | 0.87 | 0.09 | 0.63 | 0.15 |

Removing one direction removes hedging and raises accuracy on held-out decidable
questions by ~20 points on both models. Adding it creates hedging. **But the same
intervention removes legitimate abstention:**

| pilot10 | Gemma P(insufficient) on C | Gemma P(nc) on balanced refs | Qwen P(insufficient) on C | Qwen P(nc) on balanced refs |
|---|---|---|---|---|
| baseline | 0.83 | 0.82 | 0.49 | 0.63 |
| ablate | 0.00 | 0.13 | 0.00 | 0.00 |
| add −1 gap | 0.57 | 0.58 | 0.32 | 0.37 |

("Balanced refs" here means held-out FinTradeBench questions whose reference is
itself non-committal.)

Graded steering is a dial, not a selective fix. At −1 gap, hedging on decidable
questions falls by 40–44% relative, and abstention on concept-removed evidence by
31–35%. **Ablation reproduces the forced-answer architecture inside the model.**

> **Correction (2026-11-07).** The "ablate" rows use zero-ablation, h − (h·r) r. The
> random-direction controls added in round 2 (`ablate2.py`, `ROUND2_FINDINGS.md`)
> show this is **not specific in Gemma**. Zero-ablating a random direction everywhere
> also drives Gemma's P(insufficient) on C to 0.00 (both seeds), and its P(nc) on
> committed refs to 0.13–0.27. Residuals share a large common component (≈ 95% of
> the norm), so zero-ablation shifts every token, and Gemma responds to the shift.
> The Gemma "ablate" rows therefore do not isolate the hedge direction.
>
> The Qwen rows stand: random zero-ablation changes nothing there.
>
> For Gemma, the valid causal evidence is the "add" rows, since a random vector
> added at ±1 gap changes nothing. Subtracting one gap raises accuracy 0.32 → 0.49 and
> lowers abstention on C 0.83 → 0.57; adding one creates hedging. The dial-like
> trade-off above therefore holds on both models. The "ablate = forced answer"
> statement holds for Qwen only.

**Reconciling with the geometry.** The hedge direction and the "key concept removed"
direction (mean C − O over 12 matched pairs) overlap only weakly:
- cos 0.2–0.3 in the later layers, about 0 at mid depth;
- random |cos| ≈ 0.015.

The removal direction is also distinct from the placebo removal after mid depth
(cos ≈ 0–0.2, against 0.5–0.9 in early layers, where any deletion looks alike).

Working hypothesis: the model has a separate internal signal for "evidence missing",
but routes it through the same non-commit output channel that hedging uses. A
selective fix must therefore be **conditional**: suppress the hedge direction only
when a sufficiency signal says the evidence is present.

## 5. In debate, hedging is contagious and commitment is not

The partner-swap prompts keep the agent and the evidence fixed. Only the partner
block changes, and every partner message is a real logged decode. The table counts
flips relative to the same prompt answered alone, conditioning on its solo state so
there is no ceiling effect.

| partner message | Qwen: commits alone → hedges | Qwen: hedges alone → commits | Gemma: commits alone → hedges | Gemma: hedges alone → commits |
|---|---|---|---|---|
| a hedging decode | **0.99** | – | **0.78** | – |
| committing to the reference | 0.11 | 0.55 | 0.03 | 0.29 |
| committing elsewhere | 0.13 | 0.45 | 0.08 | 0.21 |

A committing partner does help: P(reference) rises from 0.42 to 0.69 (Qwen) and
from 0.37 to 0.54 (Gemma). But one hedging message flips almost every committed
answer. The actual debates show the same sign: a hedging partner gives +0.23 (Qwen)
and +0.12 (Gemma) in P(nc). This explains why debate never cured hedging in the
pilot, and why it made Gemma worse.

## Caveats

- Two 8B models; Gemini cannot be inspected. The 31B/70B pilot runs are separate.
- The removal direction rests on 12 matched pairs whose C variants are not yet
  human-verified (FT45's may not be insufficient).
- The logit lens is untuned; intermediate-layer probabilities are indicative only.
- Partner messages differ in content as well as stance: "hedging decode" is a
  natural category, not a minimal edit.
- Single steering layer per model; no sweep yet.

## Next

1. **Conditional steering.** A sufficiency probe gates the ablation, so the hedge
   direction is removed only when the evidence is judged present. Testing it needs
   more human-verified C variants than the 12 pairs we have.
2. **Debate defence.** Project the hedge direction out of the agent only while it
   reads the partner block, and test it against the swap set.
3. **Layer and head attribution.** Find which layers and heads write the hedge
   direction (the closest thing to "which weights").
4. **Base vs instruct.** Is the direction created by post-training? This needs two
   more downloads: Qwen3-8B-Base and gemma-4-E4B.
