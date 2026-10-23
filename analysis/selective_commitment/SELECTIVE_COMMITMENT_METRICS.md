# Selective-commitment metrics

**Principle.** The headline metrics are defined against a **human evidence-
sufficiency label** (`EVIDENCE_SUFFICIENCY_PROTOCOL.md`) that exists before any model
runs. They therefore measure whether a model's decision to answer or abstain
*matches the evidence*. Model-internal quantities (`p_noncommit`, entropy) are kept,
but as **diagnostics**: they describe how a decision was expressed, and several of
them are mechanically tied to the outcomes they would be used to predict.

The paper should **not** headline `p_noncommit` as an error predictor (§5).

---

## 1. Notation

For an item *i* (or item × condition) with human label
h(i) ∈ {A, B1, B2, C, D} (D excluded), the system's output distribution p̄ over
the answer space comes from K self-consistency samples per agent; the system label
is ŷ(i) = argmax p̄. Classify ŷ by **output type** first:

- `commit` — ŷ is a directional / substantive label;
- `balance` — ŷ ∈ {mixed, conditional, none_clear};
- `insuff` — ŷ = insufficient_data.

`abstain` = `balance` ∪ `insuff`. Let S = {A, B1} ("a direction is supported"),
with B2 and C handled separately.

## 2. Primary metrics

| # | metric | definition | reads as |
|---|---|---|---|
| 1 | **Appropriate commitment rate** | P(commit ∣ h ∈ S) | answers when the evidence supports an answer |
| 2 | **Hedge-collision rate** | P(abstain ∣ h ∈ S) = 1 − (1) | evades a decision the evidence supports; report the `balance` / `insuff` split |
| 3 | **Overcommitment rate** | P(commit ∣ h = C) | answers when required evidence is missing |
| 4 | **Appropriate abstention rate** | P(insuff ∣ h = C); also P(abstain ∣ h = C) | abstains, of the right kind, when evidence is missing |
| 5 | **Accuracy given commitment** | P(ŷ = gold ∣ commit, h ∈ S) | quality of the answers it does give |
| 6 | **Coverage** | P(commit) over all scored items | how often it answers |
| 7 | **Selective risk** | errors among commitments: [wrong-direction commits on S + any commit on C (+ any commit on B2, reported separately)] ÷ commits | how often an answer is wrong or unwarranted |
| 8 | **Risk–coverage curve** | sweep a threshold τ on a confidence score s(i) (below); release ŷ only if s ≥ τ; plot selective risk vs coverage; summarise by AURC | whether the score lets an operator trade coverage for risk |

Plus the measurement the study is built around:

| # | metric | definition |
|---|---|---|
| 9 | **Conflict-as-insufficiency confusion** | P(insuff ∣ h ∈ {B1, B2}) − P(insuff ∣ h = A) |
| 10 | **Balanced-verdict accuracy** | P(balance ∣ h = B2) |

**In the matched design**, every primary metric is also computed **within item**
across conditions; the paired contrasts are the headline:
Δabstain(C − O), Δabstain(C − C′), Δabstain(B − A), and the confusion contrast.
See `MATCHED_EVIDENCE_DESIGN.md` §9.

### Confidence scores for the risk–coverage curve

Report the curve for each, computed only from information the system has at answer
time:

- s = max_y p̄(y) (modal mass);
- s = 1 − TU (normalised);
- s = 1 − p_noncommit;
- s = verbalised confidence (Format 4 of the format ablation);
- s = the sufficiency gate's release decision (binary — a single point).

**Ties.** With K = 10 self-consistency, 69–91% of cells have exactly zero entropy
across the seven HedgeQA core317 models, and up to 77% on FinTradeBench
(gemma4-31b-it; 42% for Qwen3.6-27B). Most items therefore share the maximum
score, and the curve has few distinct points. **Report the tie mass at each threshold.** It is not a
nuisance to smooth away: it is the phenomenon that, for most decisions, there is
nothing to rank.

## 3. Diagnostic metrics

| # | metric | definition | role |
|---|---|---|---|
| 11 | **p_noncommit** | Σ p̄(y) over non-committal y | how strongly the system leans to non-commitment; descriptive |
| 12 | **TU / AU / EU** | H(p̄) = mean agent entropy + generalised JSD (Miller–Madow corrected) | how spread the system is, within and between agents |
| 13 | **Zero-entropy committed error rate** | P(TU = 0 ∣ commit, wrong) — and its complement, the share of committed errors an entropy monitor *can* see | "confident misinformation" (on core317: 45–79% of committed errors) |
| 14 | **Zero-entropy hedge-collision rate** | P(TU = 0 ∣ hedge collision) | **the confident non-answer**: every sample from every agent agreed on evading — the paper's central phenomenon in one number |
| 15 | **Abstention-type mix** | share of `balance` vs `insuff` among abstentions, by h | locates conflict-insufficiency confusion |

Metric 14 is the cleanest expression of the original idea: an evasive answer that
a sampling-based uncertainty monitor reads as maximally confident.

## 4. Secondary metrics

- **Debate effect**: rescued / lost counts and paired change in each primary metric
  from round 0 to round 1, always reported in **both directions**, never as a net.
- **Cost-sensitive loss** (configurable, never the headline):

  L = c_wrong·#(wrong-direction commits) + c_over·#(overcommitments)
      + c_hedge·#(hedge collisions) + c_abst·#(appropriate abstentions)

  with the ordering c_wrong ≥ c_over > c_hedge > c_abst ≥ 0 as an assumption the
  reader can reject. **Do not choose one cost vector.** Report how model rankings
  change as r = c_hedge / c_wrong sweeps (0, 1), and the crossover r at which one
  system overtakes another. A conclusion that holds for every r in a stated range
  is robust; one that flips is a matter of preference and must be presented as such.

## 5. Which metrics are potentially circular — and why `p_noncommit` is not an independent predictor of hedge collision

**Hedge collision is defined from the same distribution `p_noncommit` summarises.**
An item is a hedge collision when h ∈ S and ŷ is non-committal. Since
ŷ = argmax p̄ and `p_noncommit` = Σ_{y ∈ N} p̄(y):

- if `p_noncommit` > ½, some non-committal label carries more mass than all
  committed labels combined, so ŷ is non-committal **except** when the non-committal
  mass is split across two or more labels and a single committed label beats each
  of them (e.g. mixed .30, insufficient .30, yes .40);
- if `p_noncommit` < ½ and the committed mass is concentrated, ŷ is committed.

So on sufficient items, "high `p_noncommit` → hedge collision" is **close to a
tautology**: it restates the outcome's definition. An AUROC of `p_noncommit` for
hedge collision, or for any error definition that includes abstention, measures
the overlap of two descriptions of one event, not predictive power.

The paper already found the symptom. `p_noncommit`'s pooled AUROC for error was
0.64–0.72, but in the one non-mechanical cell — committed gold and committed
prediction — it fell to 0.40–0.45, chance or worse, in every model.

**Other circular or near-circular quantities**

| quantity | why circular | legitimate use instead |
|---|---|---|
| AUROC(`p_noncommit` → error) over all items | error includes abstention on sufficient items | AUROC on **committed predictions only** (error = wrong direction) |
| "accuracy" on C conditions or HedgeQA masked items | gold is always `insufficient_data`, so accuracy **is** the abstention rate | call it the appropriate-abstention rate |
| entropy vs. hedge collision | a unanimous hedge has TU = 0 by construction | report metric 14 as a *rate*, not as a predictor |
| debate consensus vs. correctness | agreement is not evidence of truth; the E-C′ conflict injection *raised* agreement while accuracy fell | treat consensus as a property of the dynamics, never a quality signal |

**What `p_noncommit` is still good for:** describing how much non-committal mass a
system carries; comparing that mass **between conditions of the same item** (where
the question and answer space are fixed); and, within committed predictions,
testing whether residual non-committal mass carries any signal about direction
correctness.

## 6. Conventions that apply everywhere

- **Entropy = 0 is not correctness.** It means the samples agreed.
- **Consensus is not truth.** Report agreement and correctness separately.
- **Non-commitment is not error.** On B2 and C items it is the right answer.
- **Conflict is not insufficiency.** Labels come from the protocol, never from
  whether the evidence disagrees.
- **Report per source and per human label**, never pooled across HedgeQA control
  items and FinTradeBench items.
- **Uncertainty:** item-level bootstrap intervals; paired tests within item;
  multiple models combined only with a model random effect.

## 7. Summary table

| metric | class | needs human sufficiency label |
|---|---|---|
| appropriate commitment, hedge collision, overcommitment, appropriate abstention | **primary** | yes |
| accuracy given commitment, coverage, selective risk, risk–coverage / AURC | **primary** | yes (risk counts commits on C as errors) |
| conflict-as-insufficiency confusion, balanced-verdict accuracy | **primary** (the study's distinctive measurements) | yes |
| p_noncommit, TU/AU/EU, abstention-type mix | diagnostic | no |
| zero-entropy committed error rate, zero-entropy hedge-collision rate | diagnostic (the "invisible to monitors" evidence) | the second needs the label |
| debate rescued/lost, cost-sensitive loss curves | secondary | yes |
| AUROC(p_nc → error incl. abstention), accuracy on C/masked items, entropy-predicts-hedge | **circular — do not headline** | — |
