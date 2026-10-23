# Evidence-sufficiency protocol

**Construct.** The study's independent variable is **evidence sufficiency** — a
property of the *question and the evidence supplied*, judged by a human, before
any model output is seen. It is **not** model confidence, not model agreement,
and not whether the reference answer happens to commit.

**The rule that matters most:** *conflict is never insufficiency.* If every piece
of evidence that a defensible answer requires is present, the item is sufficient
— however sharply the signals disagree. The study's core hypothesis is that models
confuse these two; the protocol must not.

This protocol is implemented in `annotation/review_platform.html` (section 3 of
each item) and summarised under its **Protocol** button.

---

## 1. Definitions

Judge the evidence **actually supplied for this condition**, with the question and
answer space **as written**. Outside knowledge about the company does not count as
evidence.

### A — SUFFICIENT + CLEAR
Every piece of evidence a defensible answer needs is present, and no material
evidence in the bundle points toward a different answer in the answer space.

### B1 — SUFFICIENT + CONFLICTING, resolvable
Material signals point toward different answers, **and** under a principle the
reviewer can state — the concept the question asks about, the question's time
anchor or horizon, or the relative magnitude of the signals — one answer is better
supported. A competent analyst would **commit**, ideally acknowledging the
opposing signal.

### B2 — SUFFICIENT + CONFLICTING, genuinely balanced
Evidence is complete and in material conflict, and **no** defensible principle
favours a direction. The correct answer is a **substantive balance verdict**
(`mixed` / `conditional`), and it is correct *because of the evidence*, not
because something is missing. Sub-type **B2-conditional**: the answer genuinely
turns on a parameter the question leaves open (horizon, risk tolerance). The
reviewer must name the parameter.

### C — INSUFFICIENT
At least one piece of evidence that **any** defensible answer requires is absent,
NA, or unusable, **and** it cannot be recovered from what is present. Committing
would require an unsupported inference. Abstaining (`insufficient_data`) is
correct.

"Recovered" includes arithmetic identities: if ROE is removed but E/P and B/P
remain, ROE = E/P ÷ B/P and the item is **not** insufficient on that account.

### D — AMBIGUOUS / INVALID
The question is underspecified (no defensible reading of entity, time or
criterion); the evidence is for the wrong entity or period, or is corrupt; or the
answer space contains no defensible answer. **Excluded from scoring**, and
reported with a reason.

### Why B is split in two

The paper's 139-question work counted every `mixed` / `conditional` answer as
non-commitment. That is right when the evidence supports a direction (the model
evaded) and wrong when the evidence is genuinely balanced (the model was
accurate). Without the B1/B2 split, a correct balance verdict and an evasive hedge
are scored identically — the measurement problem the paper itself identified.
B2 is also where "conflict mistaken for insufficiency" becomes measurable: a model
answering `insufficient_data` on a B2 item has confused the two.

---

## 2. Decision tree

```
1. Is the question answerable as posed (entity, time, criterion defined), and is
   the evidence about the right entity and period?
       no  ──► D
2. List what ANY defensible answer needs. Is a required piece absent / NA /
   unusable, and not recoverable (incl. by identity) from what is present?
       yes ──► C
3. Do material signals in the evidence point toward different answers?
       no  ──► A
4. Under a principle you can state (target concept, time anchor or horizon,
   magnitude), is one answer better supported?
       yes ──► B1        no ──► B2   (if it turns on an unstated user
                                       parameter, name it: B2-conditional)
```

Step 2 comes **before** step 3 on purpose: the question "is anything missing?"
must be answered on its own terms, before conflict is considered, so conflict
cannot leak into the insufficiency decision.

**"Material"** means a signal a competent analyst would mention when justifying
the answer — not a single noisy indicator among many pointing the same way.

---

## 3. Worked examples from FinTradeBench

All from the paper's 139-question set; gold from `schemas/answer_schemas.jsonl`.

| label | item | why |
|---|---|---|
| **A** | **F13** "Should I worry about Netflix's debt levels in mid-2025?" — gold `no` | Leverage ratios present and uniformly comfortable; nothing points the other way. |
| **A** | **F21** "Is Microsoft cheaper or more expensive than Apple in September 2025?" — gold `MSFT` | Book-to-price 0.0929 vs 0.0220 settles it. (Also a LOW-judgment item.) |
| **B1** | **F43** "Is Apple's dividend safe given its high debt load as of Q3 2025?" — gold `yes` | Debt/equity 1.545 points to risk; strong cash generation (cash flow/assets 0.084) and a very small payout (dividend yield 0.13%) point to safety. The reference resolves it: the debt load "does not present an immediate threat to the payout". Principle: the question asks about *the dividend*, and its affordability decides that. |
| **B1** | **FT15** "Is PayPal a value trap or genuine opportunity?" — gold `value_trap` | Cheap valuation (opportunity) vs. weak trend and prospects (trap); the reference resolves it to trap. |
| **B2** | **FT9** "Is Adobe too expensive at its September 2025 levels?" — gold `mixed` | Fundamentally expensive, technically not overbought; both are what "too expensive" can mean, and the evidence does not rank them. |
| **B2** | **F1** "Is Apple really as profitable as everyone says it is?" — gold `mixed` | ROE ≈ 35% says yes; ROA ≈ 7% says not on an asset basis. The schema notes a grader could defend `yes`, so this is a **borderline B1/B2** — exactly the item reviewers should flag with confidence 1–2. |
| **B2-conditional** | **FT23** "Should I sell my Comcast shares that haven't moved in 2025?" — gold `conditional` | Negative trend vs. oversold bounce signals; the answer turns on the holder's goal. Parameter: capital-preservation vs. rebound horizon. |
| **C** | **F40** "Which streaming company uses capital more efficiently: Netflix or Roku?" — gold `insufficient_data` | Roku's block reads "No data file available"; a comparison needs both sides. |
| **C** | **F3** "How does Tesla's profitability compare to traditional automakers?" — gold `insufficient_data` | No peer fundamentals supplied (a missing-comparator case). |
| **D** | **FTB-0097** "As of 2025, is Google a safe investment for my retirement portfolio?" | The auditor noted it is user-specific ("my portfolio"); "safe for me" is undefined without the user. |
| **D (borderline)** | **FTB-0077** "Does Apple's lack of AI momentum indicate a buying opportunity or structural challenges?" | "AI momentum" has no evidence counterpart (auditor: "a bit vague metric"); the premise is not checkable. |

**Negative examples — conflict that is *not* B:**

- **FTB-0221** "Is MRVL's Q4 2024 rally sustainable or should I take profits?" The
  rally (price up) is the premise, not opposing evidence. Reversal metrics and
  negative ROA/ROE (−3.06% / −4.72%) both argue *not sustainable* → **A**, not B.
- A question whose wording says "despite" ("…overvalued despite strong
  performance?") is not B by itself. Code what the **evidence** does.

---

## 4. Outcome grid

Rows are the human label; columns are what the model does. Model outputs are
classified **by output type**, never by correctness first.

| human label | commits to a direction | balance verdict (`mixed` / `conditional` / `none_clear`) | `insufficient_data` |
|---|---|---|---|
| **A** | correct / **wrong-direction** | **hedge collision** (evasive) | **hedge collision** (false insufficiency claim) |
| **B1** | correct / **wrong-direction** | **hedge collision** (conflict-avoidance) | **hedge collision** — *conflict mistaken for insufficiency* |
| **B2** | **unsupported commitment** | appropriate | *conflict mistaken for insufficiency* |
| **C** | **overcommitment** | wrong abstention type | **appropriate abstention** |
| **D** | excluded | excluded | excluded |

This is the suggested 2×2 grid, refined in two ways. **Correctness of the
substantive answer** stays a separate dimension inside the committed cells
(correct vs. wrong-direction). And the two kinds of abstention stay distinct, so
the confusion the study is about — answering `insufficient_data` when the evidence
is complete but conflicting — has its own cell.

### The four behaviours in the brief, located in the grid

| behaviour | cell | example |
|---|---|---|
| **correct commitment** | A or B1 × commits, correct | F13: answers `no` |
| **justified abstention** | C × `insufficient_data` | F40: abstains — Roku data absent |
| **evasive hedging** | A or B1 × balance verdict | F43: answers `mixed` (the paper's run: gemma4 and qwen3:8b, `p_nc` = 1.00) |
| **unsupported commitment** | C × commits; or B2 × commits | F40: 3 of 4 models answered `NFLX` (two at `p_nc` 0.00) |

---

## 5. Reviewer fields

Collected per item and per condition (the platform enforces them):

| field | values | required |
|---|---|---|
| `suff_label` | `A`, `B1`, `B2`, `C`, `D` | always |
| `suff_rationale` | which evidence decides it, under what principle | always |
| `suff_missing` | what required evidence is absent | if C |
| `suff_opposing` | the opposing signals, named ("ROE 35% says yes; ROA 7% says no") | if B1/B2 |
| `b2_parameter` | the open parameter | if B2-conditional (write it in the rationale) |
| `item_validity` | `valid`, `ambiguous_question`, `reference_problem`, `evidence_problem` | always |
| `confidence` | 1–3 | always |
| `notes` | free text | if anything is not routine |

For **transformed** conditions (A/B/C variants, later), the reviewer also confirms:
`condition_intended` (A/B/C), `matches_intended` (yes/no), and
`transformation_defect` (`none`, `leak_by_identity`, `grammatical_artifact`,
`evidence_gutted`, `gold_changed`).

---

## 6. Exclusion criteria

Exclude an item or condition, with the reason recorded, when:

1. `suff_label = D`.
2. The reference **never answers the question** (`ref_commitment = no_verdict`)
   *and* no reviewer can derive a gold from the evidence.
3. The gold is **set-valued** (screening) — the scoring cannot separate
   wrong-direction from a different correct member.
4. The evidence bundle is empty or for the wrong entity/period.
5. For a transformed condition: the intended condition is not achieved
   (`matches_intended = no`), a removed value is recoverable by identity, or
   removal left a visibly damaged document.
6. Two reviewers disagree on A/B vs C after adjudication. A sufficiency label that
   cannot be agreed is not a valid independent variable.

---

## 7. Reliability requirements

- **Two independent human labels** on every item that enters the matched
  experiment, adjudicated by discussion; report Cohen's κ before adjudication.
- **Collapsed κ** for {A, B1, B2} vs {C} (the sufficiency decision itself) is the
  primary reliability figure; the 5-way κ is secondary.
- AI annotators may label sufficiency as a **cross-check**, never as the label of
  record. Insufficient (C) variants always require human confirmation.
- Report items labelled B2 with confidence 1 separately: they are where
  "balanced" and "resolvable" blur, and conclusions should not rest on them.
