# Related work — selective commitment

Every citation below was checked on 2026-10-23 against a primary source (ACL Anthology,
PMLR, NeurIPS / ICLR proceedings, Nature, or the arXiv record). Where a venue could not be
confirmed on a primary page, that is said explicitly. **Do not add references to the paper
from secondary summaries.** The paper's existing `refs.bib` "GROUP B" entries are still
unverified (PAPER_TASKS P0 item 1); this file does not resolve them.

Legend for the last two columns: **motivates** = the experiment it suggests here;
**novelty** = whether it **threatens** our novelty, **supports** it, or is **neutral**.

---

## 1. LLM abstention and selective prediction

**Wen, B., Yao, J., Feng, S., Xu, C., Tsvetkov, Y., Howe, B., Wang, L. L. (2025). Know Your
Limits: A Survey of Abstention in Large Language Models.** *TACL* 13:529–556.
DOI 10.1162/tacl_a_00754 · arXiv 2407.18418
- **Central result:** organises abstention around the *query* (e.g. underspecified or
  unanswerable), the *model* (knowledge limits, uncertainty) and *human values*; reviews
  methods, benchmarks and metrics.
- **Relation:** the reference framing. Our "evidence sufficiency" is a query-side,
  **context-supplied** case; the survey's taxonomy has no slot for *conflict that does not
  imply insufficiency* — our distinguishing construct.
- **Motivates:** positioning; the A / B1 / B2 / C label set. **Novelty:** supports — it
  frames abstention as under-studied outside QA answerability.

**Madhusudhan, N., Madhusudhan, S. T., Yadav, V., Hashemi, M. (2025). Do LLMs Know When to NOT
Answer? Investigating Abstention Abilities of Large Language Models.** *COLING 2025*
(ACL Anthology 2025.coling-main.627) · arXiv 2407.16221
- **Central result:** introduces **Abstain-QA** (answerable/unanswerable, fact-centric and
  reasoning, well- and under-represented domains) and an *Answerable–Unanswerable
  Confusion Matrix*. Strong models still abstain poorly; strict prompting and CoT help.
- **Relation:** the answerable/unanswerable confusion matrix is the 2-cell version of our
  outcome grid; we add the **conflicting-but-answerable** row.
- **Motivates:** reporting the full confusion matrix per condition. **Novelty:** neutral —
  shares the evaluation idea, not the conflict construct.

**Kirichenko, P., Ibrahim, M., Chaudhuri, K., Bell, S. J. (2025). AbstentionBench: Reasoning
LLMs Fail on Unanswerable Questions.** *NeurIPS 2025* · arXiv 2506.09038
- **Central result:** 20 datasets (unanswerable, underspecified, false-premise, subjective,
  outdated); 20 frontier models; scale barely helps; reasoning fine-tuning *reduces*
  abstention (~24% on average); system prompts help but do not fix it.
- **Relation:** the opposite failure (over-commitment) from the one FinTradeBench shows
  most (hedge collision). Together they make "selective commitment" two-sided.
- **Motivates:** keeping overcommitment as a primary metric; testing reasoning-enabled
  models as a separate condition (cf. gpt-oss, which would not run with reasoning off).
  **Novelty:** neutral to supportive — different domain and failure direction.

**Feng, S., Shi, W., Wang, Y., Ding, W., Balachandran, V., Tsvetkov, Y. (2024). Don't
Hallucinate, Abstain: Identifying LLM Knowledge Gaps via Multi-LLM Collaboration.**
*ACL 2024*, pp. 14664–14690 (Outstanding Paper) · arXiv 2402.00367
- **Central result:** cooperative and competitive multi-LLM probing improves abstain accuracy
  by up to 19.3% over the strongest baseline across 3 LLMs and 4 QA tasks.
- **Relation:** the closest prior on **multi-agent abstention**. Our evidence-sufficiency
  gate (Architecture C) and blind critique (D) are in this family.
- **Motivates:** C and D as mitigations; including a "competitive" critic. **Novelty:**
  **threatens** the mitigation contribution if we claim multi-agent abstention as new.
  Claim only the *evidence-grounded sufficiency* gate and the conflict/insufficiency split.

**Machcha, S., Yerra, S., Gupta, S., Sahoo, A., Sultana, S., Yu, H., Yao, Z. (2026). Knowing
When to Abstain: Medical LLMs Under Clinical Uncertainty.** *EACL 2026*, pp. 6153–6182.
DOI 10.18653/v1/2026.eacl-long.291 · arXiv 2601.12471
- **Central result:** medical MCQA benchmark combining conformal prediction, adversarial
  perturbations and explicit abstention options. High-accuracy models often fail to abstain;
  **explicit abstention options raise uncertainty and safe abstention far more than input
  perturbations**; scale and advanced prompting help little.
- **Relation:** the direct inspiration for `OUTPUT_FORMAT_ABLATION.md`, run in reverse
  (remove the option; test whether models then commit, and correctly).
- **Motivates:** the format ablation. **Novelty:** neutral — opposite target behaviour and
  domain; cite as the motivating result.

**Wen, B., Howe, B., Wang, L. L. (2024). Characterizing LLM Abstention Behavior in Science QA
with Context Perturbations.** *Findings of EMNLP 2024*, pp. 3437–3450.
DOI 10.18653/v1/2024.findings-emnlp.197 · arXiv 2404.12452
- **Central result:** removing, replacing or supplementing the context of science questions;
  models often fail to abstain on yes/no questions; adding **irrelevant** context can
  counterintuitively *raise* abstention and accuracy.
- **Relation:** **the closest prior design to our matched-evidence experiment** (same
  question, manipulated context). Their "irrelevant context raises abstention" is exactly
  why we need the C′ placebo-removal control.
- **Motivates:** C′; distinguishing quantity from sufficiency. **Novelty:** **threatens**
  any claim that context manipulation for abstention is new. Our novelty is the
  **conflict-vs-insufficiency** contrast and the financial judgment domain.

**Geifman, Y., El-Yaniv, R. (2017). Selective Classification for Deep Neural Networks.**
*NeurIPS 2017* · arXiv 1705.08500
- **Central result:** a selective classifier on a trained network guaranteeing a target risk
  with high probability by rejecting inputs; the coverage-for-risk trade-off.
- **Relation:** origin of the risk–coverage curve and selective risk in our metrics.
- **Motivates:** metric 8 (risk–coverage / AURC). **Novelty:** neutral (foundational).

## 2. Semantic entropy and self-consistency uncertainty

**Kuhn, L., Gal, Y., Farquhar, S. (2023). Semantic Uncertainty: Linguistic Invariances for
Uncertainty Estimation in Natural Language Generation.** *ICLR 2023* · arXiv 2302.09664
- **Central result:** cluster sampled generations by meaning; entropy over meaning clusters
  predicts QA accuracy better than token-level baselines.
- **Relation:** our label-space entropy over a finite schema is the discrete analogue; it
  inherits the assumption that **disagreement among samples signals uncertainty**.

**Farquhar, S., Kossen, J., Kuhn, L., Gal, Y. (2024). Detecting hallucinations in large language
models using semantic entropy.** *Nature* 630:625–630. DOI 10.1038/s41586-024-07421-0
- **Central result:** semantic entropy detects confabulations across tasks without
  task-specific data.
- **Relation:** the method our central observation challenges. A **unanimous hedge** has
  zero (semantic) entropy, so entropy-based monitors read evasion as confidence
  (core317: 45–79% of committed errors at exactly zero entropy).
- **Motivates:** the zero-entropy hedge-collision rate (metric 14). **Novelty:** **supports**
  — we identify a regime where the method's premise fails. State it as a scope condition,
  not a refutation: confabulations vary across samples; confident evasion does not.

**Wang, X., Wei, J., Schuurmans, D., Le, Q., Chi, E., Narang, S., Chowdhery, A., Zhou, D.
(2023). Self-Consistency Improves Chain of Thought Reasoning in Language Models.**
*ICLR 2023* · arXiv 2203.11171
- **Central result:** sample diverse reasoning paths and take the majority answer; large
  gains on arithmetic and commonsense benchmarks.
- **Relation:** our K-sample estimation is self-consistency. Majority voting turns a
  consistent hedge into a confident hedge.
- **Motivates:** reporting modal-label and full-distribution metrics separately.

## 3. Confidence calibration

**Kadavath, S., et al. (2022). Language Models (Mostly) Know What They Know.** arXiv 2207.05221
(Anthropic). Not peer-reviewed to our knowledge.
- **Central result:** larger models are well calibrated on diverse multiple-choice and
  true/false questions when the format is right; models can be trained to predict whether
  they know the answer.
- **Relation:** "when the format is right" is the point. Our format ablation tests whether
  the *answer format* changes commitment behaviour on judgment questions.

**Xiong, M., Hu, Z., Lu, X., Li, Y., Fu, J., He, J., Hooi, B. (2024). Can LLMs Express Their
Uncertainty? An Empirical Evaluation of Confidence Elicitation in LLMs.** *ICLR 2024* ·
arXiv 2306.13063
- **Central result:** black-box framework (verbalised confidence × sampling × aggregation);
  no single method dominates; all struggle on tasks requiring professional knowledge.
- **Relation:** justifies Format 4 (verbalised confidence) and the multi-score
  risk–coverage comparison. **Novelty:** neutral.

## 4. Multi-agent debate

**Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., Mordatch, I. (2024). Improving Factuality and
Reasoning in Language Models through Multiagent Debate.** *ICML 2024*, PMLR 235:11733–11763 ·
arXiv 2305.14325
- **Central result:** several instances answer, read each other, and revise over rounds;
  gains on math and strategic reasoning; fewer hallucinations.
- **Relation:** the vanilla debate audited as Baseline B.

**Liang, T., He, Z., et al. (2024). Encouraging Divergent Thinking in Large Language Models
through Multi-Agent Debate.** *EMNLP 2024*, pp. 17889–17904. DOI 10.18653/v1/2024.emnlp-main.992
· arXiv 2305.19118
- **Central result:** names *Degeneration-of-Thought* (a confident model stops generating
  new ideas under self-reflection); a tit-for-tat debate with a judge, adaptive stopping and
  moderate combativeness helps.
- **Relation:** DoT is close to our near-deterministic hedge (no new consideration enters).
  **Motivates:** Architecture E's diverse initial hypotheses.

## 5. Conformity, false consensus and error propagation

**Weng, Z., Chen, G., Wang, W. (2025). Do as We Do, Not as You Think: the Conformity of Large
Language Models.** *ICLR 2025* · arXiv 2501.13381
- **Central result:** **BenchForm** measures conformity and independence rates under five
  interaction protocols; examines majority size and interaction time; tests persona and
  reflection mitigations.
- **Relation:** the mechanism behind our skeptic-agent finding (a biased agent drags the
  analyst into hedging). **Motivates:** reporting conformity per round; Architecture F.
  **Novelty:** neutral.

**Wynn, A., Satija, H., Hadfield, G. (2025). Talk Isn't Always Cheap: Understanding Failure
Modes in Multi-Agent Debate.** arXiv 2509.05396 (ICML 2025 workshop on multi-agent systems;
the main-conference status is not confirmed)
- **Central result:** debate can *reduce* accuracy over rounds even when stronger models
  outnumber weaker ones; models flip from correct to incorrect, favouring agreement.
- **Relation:** consistent with our "debate buys stability, not correctness" and the
  observed 1-for-1 swaps. **Novelty:** **threatens** "debate can hurt" as a contribution;
  our contribution must be *which* failure (categorical hedging) and *why* (conflict).

**Kaesberg, L. B., Becker, J., Wahle, J. P., Ruas, T., Gipp, B. (2025). Voting or Consensus?
Decision-Making in Multi-Agent Debate.** *Findings of ACL 2025* · arXiv 2502.19130
- **Central result:** across seven decision protocols, voting helps reasoning tasks (+13.2%)
  and consensus helps knowledge tasks (+2.8%); more agents help; **more discussion rounds
  before voting hurt**.
- **Relation:** our agents reach *consensus* on a hedge. **Motivates:** comparing a
  voting rule against consensus in Architecture F.

**Choi, H. K., Zhu, X., Li, S. (2025). Debate or Vote: Which Yields Better Decisions in
Multi-Agent Large Language Models?** *NeurIPS 2025* · arXiv 2508.17536
- **Central result:** majority voting alone accounts for most of debate's gains across seven
  benchmarks; debate is modelled as inducing a **martingale** over agents' beliefs, so
  debate alone does not improve expected correctness; targeted interventions that bias
  updates toward correction help.
- **Relation:** a theoretical account of our "stability without correctness".
  **Motivates:** **a voting-only baseline is mandatory** in the mitigation study.
  **Novelty:** **threatens** any general "debate does not improve correctness" claim —
  cite it as the explanation, not as our discovery.

## 6. Diversity- and confidence-aware debate

**Hegazy, M. (2024). Diversity of Thought Elicits Stronger Reasoning Capabilities in
Multi-Agent Debate Frameworks.** arXiv 2410.12853
- **Central result:** debating *different* models (e.g. Gemini-Pro, Mixtral, PaLM 2-M)
  outperforms homogeneous debate; 91% on GSM-8K after four rounds.
- **Relation:** supports our agent-design result (role diversity helps a little; duplication
  does nothing). **Motivates:** heterogeneous-model panels in Architecture E.

**Lin, Z., Hooi, B. (2025). Enhancing Multi-Agent Debate System Performance via Confidence
Expression.** *Findings of EMNLP 2025* · arXiv 2509.14034
- **Central result:** **ConfMAD** — agents communicate explicit confidence throughout the
  debate.
- **Relation:** the template for Architecture E. Our caveat: in the hedge regime, verbal
  confidence may be confidently attached to a hedge, so confidence must be grounded in named
  evidence.

## 7. Anti-conformity and consensus-free decisions

**Cui, Y., Fu, H., Zhang, H., Wang, L., Zuo, C. (2025). Free-MAD: Consensus-Free Multi-Agent
Debate.** arXiv 2509.11035; *Findings of ACL 2026* (ACL Anthology 2026.findings-acl.1600)
- **Central result:** combines conformity and **anti-conformity** debate modes (agents look
  for flaws in peers' outputs) with a **score-based decision over the whole trajectory**
  instead of the last round; single-round, cheaper, more robust to attacks.
- **Relation:** Architecture F. Its trajectory scoring would preserve a round-0 committed
  answer that debate later talks into a hedge.

## 8. Conflicting evidence

**Xu, R., Qi, Z., Guo, Z., Wang, C., Wang, H., Zhang, Y., Xu, W. (2024). Knowledge Conflicts for
LLMs: A Survey.** *EMNLP 2024*, pp. 8541–8565. DOI 10.18653/v1/2024.emnlp-main.486 ·
arXiv 2403.08319
- **Central result:** taxonomy of context–memory, inter-context and intra-memory conflicts.
- **Relation:** our B condition is **inter-context** conflict (fundamental vs. market
  evidence). **Novelty:** neutral — no treatment of conflict vs. insufficiency in abstention.

**Wan, A., Wallace, E., Klein, D. (2024). What Evidence Do Language Models Find Convincing?**
*ACL 2024*, pp. 7468–7484 (2024.acl-long.403) · arXiv 2402.11782
- **Central result:** **ConflictingQA** pairs controversial questions with conflicting real
  evidence; models weight relevance and largely ignore style cues humans value.
- **Relation:** controls for evidence *order* in conflict studies. **Motivates:**
  counterbalancing block order in the B condition.

**Wang, H., Prasad, A., Stengel-Eskin, E., Bansal, M. (2025). Retrieval-Augmented Generation
with Conflicting Evidence.** *COLM 2025* · arXiv 2504.13079
- **Central result:** **RAMDocs** (ambiguity, misinformation, noise, with imbalanced support)
  and **MADAM-RAG** (one agent per document, multi-round debate, aggregator); gains on
  AmbigDocs and FaithEval, but a large gap remains as evidence imbalance grows.
- **Relation:** the closest **multi-agent + conflicting evidence** work. **Novelty:**
  **threatens** "debate over conflicting evidence" as new; we differ in the *abstention*
  outcome and in separating genuine conflict from missing evidence.

## 9. Conformal abstention

**Abbasi-Yadkori, Y., et al. (2024). Mitigating LLM Hallucinations via Conformal Abstention.**
arXiv 2405.01563 (NeurIPS 2024 workshop on statistical foundations of LLMs)
- **Central result:** self-consistency similarity plus conformal prediction bounds the
  hallucination rate with fewer abstentions than log-probability baselines on long answers.
- **Relation:** the principled way to **set the release threshold** in the sufficiency gate
  (Architecture C). It relies on sample disagreement, which is often absent here, so the
  conformal score must come from the verifier, not from entropy.

## 10. Financial decision-making benchmarks

**Li, H., Cao, Y., Yu, Y., Javaji, S. R., Deng, Z., He, Y., Jiang, Y., Zhu, Z., Subbalakshmi, K.,
Xiong, G., Huang, J., Qian, L., Peng, X., Xie, Q., Suchow, J. W. (2025). InvestorBench: A
Benchmark for Financial Decision-Making Tasks with LLM-based Agent.** *ACL 2025*,
pp. 2509–2525. DOI 10.18653/v1/2025.acl-long.126 · arXiv 2412.18174
- **Central result:** agent framework and tasks for stocks, crypto and ETFs; 13 backbone
  LLMs; scored by portfolio metrics.
- **Relation:** see `INVESTORBENCH_SCOPING.md`. Its `hold` action is *defined* as the
  option for when a buy/sell decision is "very hard" — a built-in hedge button.

**Kamble, K., Russak, M., Mozolevskyi, D., Ali, M., Russak, M., AlShikh, W. (2025). Expect the
Unexpected: FailSafe Long Context QA for Finance.** arXiv 2502.06329 (no peer-reviewed venue
listed)
- **Central result:** 10-K questions under query failures and context failures (degraded,
  irrelevant, **empty**); a trade-off between robust answering and refusing to hallucinate
  (the most robust model fabricated in 41% of tested cases).
- **Relation:** an external probe for the **insufficiency** (C) side only.

**Dai, Y., Lin, Y., Xie, Z., Wang, Y. (2026). RealFin: How Well Do LLMs Reason About Finance
When Users Leave Things Unsaid?** arXiv 2602.07096 (the arXiv record lists no venue; an ACL
Anthology ingest preview lists it as Findings of ACL 2026 — confirm before citing a venue)
- **Central result:** removes essential premises from exam-style questions; general models
  over-commit and guess; finance-specialised models rarely identify the missing premise.
- **Relation:** the closest financial work on **missing-premise abstention**. No conflict
  condition.

**FinTradeBench** itself is on arXiv as 2603.19225 (the authors' own benchmark paper).

---

## Where the novelty is, after this check

What is **not** new and must be cited rather than claimed:
- that debate can fail to improve correctness or can lower it (Choi et al.; Wynn et al.);
- that conformity drives debate failures (Weng et al.);
- that explicit abstention options change abstention (Machcha et al.);
- that manipulating context changes abstention (Wen et al. 2024);
- multi-agent debate over conflicting evidence (Wang et al. 2025);
- multi-LLM abstention (Feng et al. 2024).

What appears **new** in this combination, as far as this search reaches:
1. separating **conflicting-but-sufficient** from **insufficient** evidence on the
   *same question*, and measuring whether models confuse them;
2. **confident non-answers** — abstentions that are unanimous across samples and agents,
   which entropy-based monitors read as maximal confidence;
3. doing both on **financial judgment** questions requiring fundamental–market
   reconciliation, with an explicit reasoning-demand variable rather than topic lanes.

This was a targeted search, not a systematic review. Run a dedicated search for
"conflicting evidence" × "abstention" before submission; a direct precedent for point 1
would change the framing.
