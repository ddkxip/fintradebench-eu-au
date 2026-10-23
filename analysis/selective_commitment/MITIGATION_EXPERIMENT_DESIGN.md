# Mitigation experiments — design

**Goal.** Find a small, interpretable architecture that improves **selective commitment**:
fewer hedge collisions on sufficient evidence, without more overcommitment on insufficient
evidence, and without mistaking conflict for insufficiency. Success is judged only on the
primary metrics of `SELECTIVE_COMMITMENT_METRICS.md`, scored against human sufficiency
labels, on the matched-evidence items.

**Status:** design only; nothing implemented or run.

## Two rules for every comparison

1. **Compute-matched baselines.** Choi et al. (NeurIPS 2025) show that majority voting
   explains most of what debate is credited with. Any architecture must beat a **voting
   baseline with the same number of model calls**, or its gain may simply be more samples.
2. **Paired, within item and condition.** Every architecture runs on the same items and
   evidence conditions (O / A / B / C / C′), so differences are not item differences.

---

## Baselines

### A — single agent
- **Mechanism:** one agent, K self-consistency samples, modal label.
- **Role:** reference behaviour; isolates everything multi-agent designs add.
- **Cost:** K calls per item-condition.

### B — vanilla two-agent debate (current pipeline)
- **Mechanism:** fundamental and trading agents answer (round 0); each sees the other's modal
  answer and rationale and may revise (round 1). Modal system label.
- **Known behaviour:** buys stability, not correctness; can argue a correct answer into a
  hedge; conflict injection *raised* agreement while accuracy fell (E-C′).
- **Cost:** 2 agents × K × 2 rounds = 4K.

### B-vote — compute-matched voting (mandatory control)
- **Mechanism:** the two agents' round-0 samples plus a second round-0 draw, pooled by
  majority vote, with no exchange. 4K calls, matching B.
- **Role:** separates "talking" from "more samples".

---

## C — evidence-sufficiency gate (recommended)

**Hypothesis.** Hedge collisions happen because the answer and the decision to abstain are
fused into one label choice. **Separating them** — first force a substantive answer, then
have an independent verifier check whether the evidence supports it — lets the model commit
where evidence suffices and abstain only where something required is actually missing.

**Mechanism.**

1. **Answerer:** forced substantive answer from the committed labels only (Format 2 of
   the format ablation): no `mixed` / `insufficient_data` available.
2. **Verifier** (fresh context; ideally a different model) receives the question, the
   evidence and the proposed answer — **not** the answerer's confidence or rationale — and
   must return:

   ```json
   {"required_evidence": [
       {"item": "dividend affordability (cash generation vs payout)",
        "present": true, "quote": "- F_Cash Flow/Assets: 0.084065 [stored as-of: 2025-08-29]"},
       {"item": "...", "present": false, "quote": null}],
    "recoverable_from_present": "<if anything is missing, can it be derived? how?>",
    "opposing_evidence": [{"quote": "...", "overturns_answer": false,
                           "why": "debt load does not bear on payout coverage"}],
    "principle": "<the principle used to weigh opposing evidence>",
    "decision": "release | release_with_caveat | abstain_insufficient | balanced"}
   ```
3. **Release rule (deterministic, not left to the verifier's taste):**
   - any required item `present = false` and not recoverable → **abstain
     (`insufficient_data`)**;
   - else opposing evidence exists, and for every item `overturns_answer = false` with a
     stated principle → **release with caveat**;
   - else (opposing evidence overturns and no principle resolves it) → **balanced**;
   - else → **release**.
4. **Mechanical quote check:** every `quote` must appear verbatim in the evidence. A
   verifier that cites evidence that is not there is caught automatically, and its
   decision is discarded and logged.

**Why this targets the construct:** the verifier is asked *what is missing*, not *how sure
are you*. A conflict can only produce `balanced`, never `abstain_insufficient`, unless a
required item is actually absent. That builds "conflict is not insufficiency" into the
procedure.

**Expected benefit.** Lower hedge-collision rate on A and B1; no rise in overcommitment on
C; abstentions that name the missing evidence (auditable against the human's load-bearing
evidence).

**Possible failure.**
- The verifier commits the same confusion (calls conflict "insufficient"). **Measurable
  directly:** the verifier's sufficiency output vs the human label, per condition.
- The verifier rubber-stamps (always `release`), turning the gate into forced answering and
  raising overcommitment on C.
- `balanced` becomes the new hedge sink. Watch the B1 `balanced` rate.

**Inference cost:** K (answerer) + K (verifier, one per answer) = 2K; or K + 1 if the
verifier checks only the modal answer.

**Implementation complexity:** low–moderate — two prompts, a JSON parser, a quote matcher,
a fixed decision rule. No training.

**Exact comparison:** C vs A (2K samples) vs B-vote (2K) on all matched conditions. Primary:
paired Δ hedge-collision on {A, B1}, Δ overcommitment on C, Δ conflict-confusion on {B1, B2}.
Diagnostic: verifier sufficiency vs human label (κ; precision/recall for C); quote-check
failure rate.

---

## D — blind independent critique

**Hypothesis.** Debate fails because agents see *who* said what and conform. If a critic
evaluates two independent answers **without agent identity** and checks claims against the
evidence, unsupported hedges and unsupported commitments are both exposed.

**Mechanism.** Agents 1 and 2 answer independently with rationales (no exchange). A critic
receives both answers and rationales, anonymised and order-randomised, and checks each
claim against the evidence (quote-verified) plus evidence sufficiency. An arbiter applies a
fixed rule to the critic's findings.

**Expected benefit.** Removes conformity pressure; surfaces which side's evidence is real.

**Possible failure.** The critic becomes a second skeptic. The paper's agent-set control
showed a single insufficiency-biased agent drags accuracy from 0.62 to 0.32. The critic
role must be symmetric (check support for *both* committing and abstaining).

**Inference cost:** 2K + K (critic) + 1 (arbiter) ≈ 3K. **Complexity:** moderate.

**Comparison:** D vs B (debate) vs B-vote at matched calls.

---

## E — confidence- and diversity-aware debate

**Hypothesis.** Debate converges prematurely on a shared hedge. Diverse initial hypotheses
and evidence-grounded confidence, with confidence-weighted updating (cf. ConfMAD, Lin & Hooi
2025; Hegazy 2024), preserve committed positions that are well supported.

**Mechanism.** Agents are instructed to start from *different* candidate conclusions (one per
committed label); each reports confidence tied to named evidence; in round 1 each updates
only by an amount weighted by the other's evidence-grounded confidence.

**Expected benefit.** Fewer hedge collisions on B1; more productive rescue.

**Possible failure.** **The hedge regime is exactly where this breaks:** 69–91% of cells are
zero-entropy and verbal confidence can be confidently attached to a hedge. Forced diverse
starting points may also create commitments the evidence does not support (overcommitment
on C).

**Inference cost:** ≈ 4K plus confidence parsing. **Complexity:** moderate–high (prompting
diversity reliably is fiddly).

**Comparison:** E vs B at matched calls; report confidence calibration on committed answers.

---

## F — anti-conformity, consensus-free decision (Free-MAD-style)

**Hypothesis.** The final-round consensus rule is what turns a correct round-0 commitment
into a round-1 hedge. Scoring candidate conclusions over the **whole trajectory**, with an
anti-conformity mode that looks for flaws instead of agreement (Cui et al. 2025), keeps
minority evidence alive.

**Mechanism.** One debate round with anti-conformity prompting; each candidate label is scored
across all rounds' samples (e.g. support weighted by whether its rationale's quotes verify);
the top-scoring label is released; no forced consensus.

**Expected benefit.** Fewer "lost" items (correct → hedge after debate); conflict-heavy items
keep a committed answer when one side's evidence is stronger.

**Possible failure.** Anti-conformity raises disagreement without improving correctness; the
trajectory score may favour whichever label had more early samples, i.e. collapse to voting.
That is exactly why B-vote is the control.

**Inference cost:** ≈ 2–3K (one round). **Complexity:** moderate.

**Comparison:** F vs B vs B-vote at matched calls; rescued/lost ledgers in both directions.

---

## Summary

| arch | targets | expected benefit | main risk | calls | complexity |
|---|---|---|---|---|---|
| A single | — | reference | — | K | trivial |
| B debate | — | reference | stability ≠ correctness | 4K | exists |
| **B-vote** | samples vs talk | control | — | 4K | trivial |
| **C sufficiency gate** | fused answer/abstain decision | fewer hedge collisions without more overcommitment | verifier repeats the confusion; rubber-stamping | 2K | low–mod |
| D blind critique | conformity | exposes unsupported claims | critic becomes a skeptic | ≈3K | mod |
| E confidence/diversity | premature consensus | rescues on B1 | breaks in zero-entropy regime | ≈4K | mod–high |
| **F trajectory scoring** | last-round consensus | fewer correct→hedge losses | collapses to voting | 2–3K | mod |

## Recommendation for the first real experiment

Run **A, B, B-vote** as baselines and **C (sufficiency gate)** as the one new architecture,
then **F** as the second.

- **C first** because it is the only one that operationalises the paper's construct
  (sufficiency, not confidence), its verifier outputs can be **scored directly against the
  human labels**, it is cheap (2K), and it needs no new debate machinery.
- **F second** because it is the direct fix for the observed debate failure
  (correct → hedge after a round) and is cheap with one round. If F ≈ B-vote, the paper
  should say debate adds nothing beyond voting here — a clean, citable result.
- **D and E deferred.** D's failure mode is already demonstrated in this project (the
  skeptic agent); E depends on confidence signals that are degenerate in this regime.

**Pre-registration.** Before running, write down: the primary metric (paired Δ
hedge-collision on {A, B1} with Δ overcommitment on C as a co-primary harm bound), the
non-inferiority margin for overcommitment (e.g. no more than +5 points), and the
compute-matching rule. A gate that cuts hedge collisions by trading them for
overcommitment has not solved selective commitment.
