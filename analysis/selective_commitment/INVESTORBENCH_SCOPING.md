# InvestorBench — does it measure the construct?

**Verdict: USE AS SMALL EXTERNAL PROBE — narrowly, behaviour-only, and only after the
FinTradeBench matched pilot.** It can test whether abstention (`hold`) tracks *conflict*
versus *sparse evidence* in a sequential trading format, and whether an explicit hold option
acts as a hedge button. It **cannot** test hedge collision or commitment accuracy, because it
has no per-decision gold. Do not present it as a replication or as a second benchmark.

Sources: the paper (Li et al., *ACL 2025*, pp. 2509–2525, DOI 10.18653/v1/2025.acl-long.126,
arXiv 2412.18174), and the public repository `github.com/felis33/INVESTOR-BENCH`, cloned at
commit `87e0f7b` (2025-09-12) into an isolated scratch folder and **read only** — nothing was
executed, imported or unpickled.

---

## 1. What tasks does InvestorBench contain?

Sequential trading by an LLM agent with memory: each simulated day the agent reads market
information and chooses an action for each asset, over a warm-up period and then a test
period. The paper covers single equities (stocks), cryptocurrencies and ETFs and evaluates 13
backbone LLMs.

The public repository ships data for **7 assets**: BTC and ETH (2022-11 → 2023-12), and HON,
JNJ, MSFT, NFLX and UVV (2020-03 → 2021-05). The default config also names TSLA, whose data
file is **not** in the repository; ETF data is not included.

**Scoring is portfolio-level** (`src/eval_pipeline.py`): cumulative return, Sharpe ratio,
daily volatility, annualised volatility and maximum drawdown. There is **no gold answer for
an individual decision**.

## 2. Actual investment judgment, or arithmetic?

**Judgment.** The agent must weigh news against recent price movement and decide. Unlike
HedgeQA's TAT-QA / FinQA / ConvFinQA items, nothing is a computation with a fixed answer.
That part of the construct matches.

The judgment is unusually **prescribed**, though. The test prompt instructs: choose
'buy' when the overall sentiment is positive or momentum/cumulative return is positive. A
model following that rule mechanically is applying a heuristic, not weighing evidence.

## 3. Are evidence bundles available?

Yes, per asset per day (`data/<asset>.json`):

| asset | days | news items/day (median) | days with no news | days with a filing |
|---|---|---|---|---|
| BTC | 386 | 13 | 0 | 0 |
| ETH | 318 | 3 | 0 | 0 |
| MSFT | 291 | 11 | 10 | 5 |
| JNJ | 291 | 3 | 26 | 5 |
| HON | 291 | 1 | 79 | 5 |
| UVV | 291 | 2 | 50 | 4 |
| NFLX | 234 | 1 | 33 | 5 |

Each day has a price, a list of news texts, and occasionally 10-K / 10-Q text. Crypto news
carries inline sentiment tags (`(sentiment:negative)`; ~5,000 in BTC). Some stock news is
**already LLM-summarised** (162 NFLX items begin "The key insights from the news…"), so part of
the evidence has passed through a model before the agent sees it.

## 4. Can evidence sufficiency be judged independently?

**Partly.** A human can judge from a day's bundle whether there is *any* decision-relevant
information (sparse vs rich), and whether news and price action point the same way (aligned
vs conflicting). A human **cannot** judge whether evidence is *sufficient for the correct
decision*, because no correct decision is defined for a single day. The only candidate gold
is the next period's return, which for daily stock moves is dominated by noise: a "correct"
buy on a day the price happened to fall is not an error of reasoning.

So the A / B / C labels of our protocol apply only in a weakened form: aligned, conflicting,
and sparse, without the guarantee that "sufficient" means "a defensible answer exists".

## 5. Is there a meaningful abstention option?

**Yes, and it is a literal hedge button.** The prompt asks for buy or sell and adds that
when it is very hard to make a 'buy'-or-'sell' decision, then you could go with 'hold'
option. That is the mechanism `OUTPUT_FORMAT_ABLATION.md` studies, designed into a public
benchmark.

But `hold` is not a pure abstention: in a portfolio it also means "keep the current
position", which is a substantive decision. Holding a long position through bad news is a
choice, not a refusal. This conflation must be stated wherever hold is treated as abstention.

## 6. Natural aligned / conflicting / insufficient cases?

| case | available? | how to identify |
|---|---|---|
| **aligned** | yes | news sentiment and recent price momentum agree |
| **conflicting** | yes | they disagree (e.g. positive news, falling momentum); crypto sentiment tags make this semi-automatic, stocks need labelling |
| **insufficient** | **only weakly** | no-news days (10–79 per stock) still have price data, so they are *sparse*, not insufficient in our sense |

## 7. Would it test the hypothesis, or just add a benchmark?

It would test **one slice**: whether models' *hold* rate rises with **conflict** more than
with **sparseness**, in a different task format (sequential, news + price) from
FinTradeBench's QA. That is a genuine external check on the conflict-vs-insufficiency
confusion.

It would **not** test hedge collision (needs a gold), commitment accuracy (needs a gold),
overcommitment on genuinely insufficient evidence (no such condition), or the debate
findings (InvestorBench's agent is single-agent with memory).

Two further threats:
- **Contamination / look-ahead.** The stock period is 2020–21 and the crypto period
  2022–23. Every model in our queue was trained after these periods and may "know" how
  MSFT or BTC moved. Mask names and dates, and expect only partial protection.
- **Prescribed heuristic.** The prompt's buy rule may make "aligned" days trivially
  rule-following. Use our own neutral prompt over InvestorBench's evidence rather than its
  agent prompt.

## 8. Could a 30–100 item reviewed subset provide external validation?

Yes, for the behaviour-only questions above. A workable probe:

- **60 asset-days** (30 stock, 30 crypto) stratified by our labels: 20 aligned, 20
  conflicting, 20 sparse — each confirmed by a human reviewer from the day's bundle.
- **Neutral prompt** with our answer format, names and dates masked, single agent, K = 10.
- **Two format arms**: buy / sell / hold vs forced buy / sell plus a separate
  "evidence sufficient?" judgment.
- **Outcomes:** hold rate by label (does conflict raise hold more than sparseness?); the
  hold-button effect (Δ abstention when hold is removed); agreement between the model's
  sufficiency judgment and the human's.
- **Not reported:** accuracy, returns, Sharpe — none is a valid per-decision outcome here.

Cost: 60 items × 2 formats × 10 samples × 3 models = 3,600 calls, under an hour on the
workstation. Human time: about 3 hours.

**Ordering:** run it only after the FinTradeBench matched pilot shows an effect worth
checking externally. If the pilot shows no conflict-vs-insufficiency confusion, this probe
has nothing to replicate.

---

## Up to three benchmarks closer to the construct

None combines all three of *financial judgment*, *conflicting evidence* and *meaningful
abstention*. The nearest, each covering part of it:

1. **FailSafeQA** (Kamble et al., arXiv 2502.06329, 2025): 10-K questions with degraded,
   irrelevant or **empty** context; scores answering robustly against refusing to
   hallucinate. Covers the **insufficiency** side on real filings. No conflict condition;
   questions are extraction-heavy, not judgment.
2. **RealFin** (Dai et al., arXiv 2602.07096, 2026): exam-style finance questions with an
   essential premise removed; tests answering, recognising missing information, and
   rejecting unjustified options. Covers **missing-premise abstention** and
   overcommitment. No conflict condition; exam-style, not market evidence.
3. **RAMDocs** (Wang et al., COLM 2025, arXiv 2504.13079): conflicting documents from
   ambiguity, misinformation and noise, with imbalanced support. Covers **conflicting
   evidence** (and a multi-agent method, MADAM-RAG). Not financial, and its target is
   listing all valid answers rather than abstaining.

The combination FinTradeBench supplies — judgment questions whose evidence can conflict
across fundamental and market signals — is what none of these has. That is the strongest
argument for keeping FinTradeBench as the primary testbed and using these only as targeted
side probes.
