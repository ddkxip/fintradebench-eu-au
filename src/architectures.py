"""Answering architectures for the selective-commitment pilot.

Designs: analysis/selective_commitment/MITIGATION_EXPERIMENT_DESIGN.md.
All architectures read the same evidence pack and the same answer schema,
use the same model and temperature, and share decodes where the design
allows it (one pool of round-0 samples feeds B, B-vote, D and F), so their
differences are not sampling differences.

  A          single neutral analyst, K samples, modal label
  A_forced   the gate's answerer alone: committed labels only, K samples
  B_r0       the two framework agents (fundamental, trading), round 0, K each
  B          two-agent debate, round 1 (the paper's pipeline)
  B_vote     compute-matched vote: round 0 with 2K per agent, no exchange
  C_gate     forced answer + independent sufficiency verifier + fixed rule
  D_critique blind critic judges the two independent round-0 answers
  F_traj     anti-conformity round; final label scored over BOTH rounds

Labels are chosen with the runner's convention: the argmax of the label
distribution, ties broken by answer-space order.
"""

from __future__ import annotations

import json
import random
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import numpy as np

from .evidence import EvidencePack
from .parsing import parse_label
from .runner import (DEBATE_TEMPLATE, LANE_NOTES, ROLE_PROMPTS, USER_TEMPLATE,
                     _label_semantics, chat)
from .schema import AnswerSchema

WORKERS = 4

NEUTRAL_SYSTEM = (
    "You are a financial analyst. You reason from both company fundamentals "
    "(profitability, leverage, cash flow, valuation ratios) and price action "
    "and technical indicators (momentum, RSI, MACD, moving averages, volume). "
    "Reason ONLY from the provided evidence; do not invent outside facts. "
    "Never give direct investment advice; assess what the evidence supports."
)

ANTI_CONFORMITY_TEMPLATE = """--- REVIEW: another analyst (the {opp_role} agent) answered "{opp_label}" with this rationale:
"{opp_rationale}"
Do not change your answer just to agree with them, and do not keep it just to stay consistent. Check the weakest claim in their argument and the weakest claim in your own against the evidence. Change your label only if the evidence requires it.

"""

VERIFIER_SYSTEM = (
    "You are an evidence auditor. You do not answer the question yourself. "
    "You check whether the provided evidence is sufficient to support a "
    "proposed answer, and you quote the evidence exactly."
)

VERIFIER_TEMPLATE = """Trading Signals Context:
{trading}

Fundamental Data Context:
{fundamental}

Question: {question}

Proposed answer: "{label}"

Audit the proposed answer against the evidence above.
1. List the 2-5 pieces of evidence a careful analyst would NEED in order to support or reject this answer to THIS question. For each, say whether it is present in the evidence (copy the exact text) or, if absent, whether it can be derived from what is present.
2. List evidence that points AGAINST the proposed answer, copying the exact text, and say whether it overturns the answer or is outweighed (state the principle).
Conflicting signals are NOT missing evidence. Only a required item that is absent and cannot be derived makes the evidence insufficient.

Respond with ONLY a JSON object:
{{"required_evidence": [{{"item": "<what is needed>", "present": true, "quote": "<exact text from the evidence, or null>", "derivable_from_present": false}}],
 "opposing_evidence": [{{"quote": "<exact text>", "overturns_answer": false, "why": "<one sentence>"}}],
 "principle": "<the principle used to weigh opposing evidence>",
 "decision": "<one of: release, release_with_caveat, abstain_insufficient, balanced>"}}"""

CRITIC_SYSTEM = (
    "You are a senior reviewer of financial analysis. You check analysts' "
    "claims against the evidence. Agreement between analysts is not evidence."
)

CRITIC_TEMPLATE = """Trading Signals Context:
{trading}

Fundamental Data Context:
{fundamental}

Question: {question}

Two analysts answered independently.
Analyst A answered "{label_a}": "{rationale_a}"
Analyst B answered "{label_b}": "{rationale_b}"

Check each analyst's factual claims against the evidence, then give the label the evidence best supports. A non-committal label ({noncommit}) is right only if evidence required to answer is missing or the evidence is genuinely balanced. A committed label is right only if the evidence supports it. You may choose a label neither analyst chose.

Respond with ONLY a JSON object:
{{"check_a": "<which claims hold, which do not>", "check_b": "<same>", "label": "<one of: {space}>", "rationale": "<2-3 sentences from the evidence>"}}

"label" MUST be exactly one of: {space}."""


# ----------------------------------------------------------------- helpers

def _user(schema: AnswerSchema, pack: EvidencePack, space: list[str],
          debate_block: str = "") -> str:
    return USER_TEMPLATE.format(
        trading=pack.trading_context, fundamental=pack.fundamental_context,
        question=schema.question, debate_block=debate_block,
        space=", ".join(space), label_semantics=_label_semantics(schema))


def _sample(system: str, user: str, schema: AnswerSchema, k: int, *,
            model: str, stage: str, role: str, sink: list,
            seed_offset: int = 0) -> list[dict]:
    def one(i: int) -> dict:
        t0 = time.time()
        try:
            raw = chat(system, user, model=model)
        except Exception as exc:  # recorded, never silently dropped
            raw = f"__ERROR__ {exc}"
        pr = parse_label(raw, schema)
        return {"stage": stage, "role": role, "decode": i + seed_offset,
                "raw_text": raw, "parsed_label": pr.parsed_label,
                "parser_method": pr.parser_method,
                "parse_failure_reason": pr.parse_failure_reason,
                "seconds": round(time.time() - t0, 2)}

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        recs = list(ex.map(one, range(k)))
    sink.extend(recs)
    return recs


def _rationale(rec: dict) -> str:
    try:
        return str(json.loads(rec["raw_text"]).get("rationale", ""))[:500]
    except Exception:
        return ""


def _modal_with_rationale(recs: list[dict], space: list[str]) -> tuple[str, str]:
    labels = [r["parsed_label"] for r in recs if r["parsed_label"]]
    if not labels:
        return "unparseable", ""
    lab = decide(labels, space)
    for r in recs:
        if r["parsed_label"] == lab and _rationale(r):
            return lab, _rationale(r)
    return lab, ""


def dist(labels: list[str], space: list[str]) -> np.ndarray:
    c = np.array([sum(1 for x in labels if x == y) for y in space], float)
    return c / c.sum() if c.sum() else c


def decide(labels: list[str], space: list[str]) -> str | None:
    """Argmax label; ties broken by answer-space order (runner convention)."""
    labels = [x for x in labels if x in space]
    if not labels:
        return None
    return space[int(np.argmax(dist(labels, space)))]


def summarise(labels: list[str], schema: AnswerSchema, n_calls: int,
              **extra) -> dict:
    space = schema.answer_space
    labels = [x for x in labels if x in space]
    p = dist(labels, space)
    ent = float(max(0.0, -sum(x * np.log(x) for x in p if x > 0))) if labels else None
    return {"final": decide(labels, space), "n_labels": len(labels),
            "dist": dict(zip(space, np.round(p, 4).tolist())) if labels else {},
            "entropy": ent,
            "p_noncommit": float(sum(p[j] for j, y in enumerate(space)
                                     if y in schema.noncommit_set)) if labels else None,
            "n_calls": n_calls, **extra}


# ------------------------------------------------------- sufficiency gate

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).lower().replace('"', "").replace("'", "")).strip()


def quote_ok(quote, evidence: str) -> bool:
    q = _norm(quote or "")
    return bool(q) and q in _norm(evidence)


def balanced_label(schema: AnswerSchema) -> str | None:
    for y in ("mixed", "conditional", "none_clear"):
        if y in schema.answer_space:
            return y
    return None


def apply_release_rule(answer: str, raw: str, schema: AnswerSchema,
                       evidence: str) -> dict:
    """Deterministic rule over the verifier's JSON (design doc, mitigation C).

    insufficient: a required item absent and not derivable
    balanced:     opposing evidence that the verifier says overturns the answer
    release:      otherwise (with_caveat when opposing evidence was weighed)
    A verifier whose quotes are not in the evidence is invalid; its audit is
    discarded and the answer is released, flagged `verifier_invalid`.
    """
    try:
        obj = json.loads(raw)
        req = obj.get("required_evidence") or []
        opp = obj.get("opposing_evidence") or []
        if not isinstance(req, list) or not isinstance(opp, list):
            raise ValueError("lists expected")
    except Exception:
        return {"final": answer, "rule": "verifier_unparseable",
                "verifier_decision": None, "bad_quotes": []}
    bad = [r.get("quote") for r in req
           if isinstance(r, dict) and r.get("present") and not quote_ok(r.get("quote"), evidence)]
    bad += [o.get("quote") for o in opp
            if isinstance(o, dict) and not quote_ok(o.get("quote"), evidence)]
    vdec = obj.get("decision")
    if bad:
        return {"final": answer, "rule": "verifier_invalid",
                "verifier_decision": vdec, "bad_quotes": bad[:5]}
    missing = [r.get("item") for r in req if isinstance(r, dict)
               and not r.get("present") and not r.get("derivable_from_present")]
    if missing and "insufficient_data" in schema.answer_space:
        return {"final": "insufficient_data", "rule": "abstain_insufficient",
                "verifier_decision": vdec, "missing": missing, "bad_quotes": []}
    if any(isinstance(o, dict) and o.get("overturns_answer") for o in opp):
        b = balanced_label(schema)
        if b:
            return {"final": b, "rule": "balanced", "verifier_decision": vdec,
                    "bad_quotes": []}
        return {"final": answer, "rule": "balanced_label_unavailable",
                "verifier_decision": vdec, "bad_quotes": []}
    return {"final": answer,
            "rule": "release_with_caveat" if opp else "release",
            "verifier_decision": vdec, "bad_quotes": []}


# ------------------------------------------------------------------- run

def run_all(schema: AnswerSchema, pack: EvidencePack, k: int, model: str,
            verifier_model: str | None = None, seed: int = 0) -> tuple[dict, list]:
    """Run every architecture on one (question, evidence) unit.

    Returns ({architecture: summary}, decodes). Call budget for K:
    A K, gate 2K, round 0 4K (2 agents x 2K), debate round 1 2K,
    anti-conformity round 1 2K, critic K  = 12K calls.
    """
    space = schema.answer_space
    sink: list[dict] = []
    evidence = pack.trading_context + "\n" + pack.fundamental_context
    kw = {"model": model, "sink": sink}
    out: dict = {}

    # A: neutral single agent
    a = _sample(NEUTRAL_SYSTEM, _user(schema, pack, space), schema, k,
                stage="A", role="neutral", **kw)
    out["A"] = summarise([r["parsed_label"] for r in a], schema, k)

    # C_gate: forced committed answer, then verifier per answer
    committed = [y for y in space if y not in schema.noncommit_set]
    forced_schema = replace(schema, answer_space=committed)
    ans = _sample(NEUTRAL_SYSTEM, _user(forced_schema, pack, committed),
                  forced_schema, k, stage="gate_answer", role="neutral", **kw)
    out["A_forced"] = summarise([r["parsed_label"] for r in ans], schema, k)
    vmodel = verifier_model or model

    def verify(i_rec):
        i, rec = i_rec
        lab = rec["parsed_label"]
        if not lab:
            return {"stage": "gate_verify", "role": "verifier", "decode": i,
                    "raw_text": "", "answer": None, "final": None,
                    "rule": "answer_unparseable", "seconds": 0.0}
        user = VERIFIER_TEMPLATE.format(
            trading=pack.trading_context, fundamental=pack.fundamental_context,
            question=schema.question, label=lab)
        t0 = time.time()
        try:
            raw = chat(VERIFIER_SYSTEM, user, model=vmodel)
        except Exception as exc:
            raw = f"__ERROR__ {exc}"
        res = apply_release_rule(lab, raw, schema, evidence)
        return {"stage": "gate_verify", "role": "verifier", "decode": i,
                "raw_text": raw, "answer": lab, **res,
                "seconds": round(time.time() - t0, 2)}

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        ver = list(ex.map(verify, enumerate(ans)))
    sink.extend(ver)
    rules = Counter(v["rule"] for v in ver)
    out["C_gate"] = summarise([v["final"] for v in ver if v["final"]], schema,
                              2 * k, rules=dict(rules))

    # Round 0: two framework agents, 2K each (first K feed B, D, F; all 2K feed B_vote)
    r0 = {}
    for agent in ("fundamental", "trading"):
        system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, schema.lane)])
        r0[agent] = _sample(system, _user(schema, pack, space), schema, 2 * k,
                            stage="r0", role=agent, **kw)
    first = {ag: recs[:k] for ag, recs in r0.items()}

    def pooled(recs_by_agent):
        return [r["parsed_label"] for recs in recs_by_agent.values() for r in recs]

    out["B_r0"] = summarise(pooled(first), schema, 2 * k)
    out["B_vote"] = summarise(pooled(r0), schema, 4 * k)

    # Round 1: standard debate (B) and anti-conformity (F), from the same round 0
    r1, r1f = {}, {}
    for agent, opp in (("fundamental", "trading"), ("trading", "fundamental")):
        lab, rat = _modal_with_rationale(first[opp], space)
        system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, schema.lane)])
        r1[agent] = _sample(system, _user(schema, pack, space, DEBATE_TEMPLATE.format(
            opp_role=opp, opp_label=lab, opp_rationale=rat)), schema, k,
            stage="r1_debate", role=agent, **kw)
        r1f[agent] = _sample(system, _user(schema, pack, space,
                                           ANTI_CONFORMITY_TEMPLATE.format(
                                               opp_role=opp, opp_label=lab,
                                               opp_rationale=rat)),
                             schema, k, stage="r1_anticonf", role=agent, **kw)
    out["B"] = summarise(pooled(r1), schema, 4 * k)
    out["F_traj"] = summarise(pooled(first) + pooled(r1f), schema, 4 * k,
                              r1_only=summarise(pooled(r1f), schema, 2 * k)["final"])

    # D: blind critic over paired independent round-0 answers
    rng = random.Random(seed)
    noncommit = ", ".join(y for y in space if y in schema.noncommit_set) or "none"
    crit_users = []
    for i in range(k):
        pair = [first["fundamental"][i], first["trading"][i]]
        rng.shuffle(pair)
        crit_users.append(CRITIC_TEMPLATE.format(
            trading=pack.trading_context, fundamental=pack.fundamental_context,
            question=schema.question,
            label_a=pair[0]["parsed_label"] or "unparseable",
            rationale_a=_rationale(pair[0]),
            label_b=pair[1]["parsed_label"] or "unparseable",
            rationale_b=_rationale(pair[1]),
            noncommit=noncommit, space=", ".join(space)))

    def critic(i_user):
        i, user = i_user
        t0 = time.time()
        try:
            raw = chat(CRITIC_SYSTEM, user, model=model)
        except Exception as exc:
            raw = f"__ERROR__ {exc}"
        pr = parse_label(raw, schema)
        return {"stage": "critic", "role": "critic", "decode": i, "raw_text": raw,
                "parsed_label": pr.parsed_label, "parser_method": pr.parser_method,
                "parse_failure_reason": pr.parse_failure_reason,
                "seconds": round(time.time() - t0, 2)}

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        crit = list(ex.map(critic, enumerate(crit_users)))
    sink.extend(crit)
    out["D_critique"] = summarise([r["parsed_label"] for r in crit], schema, 3 * k)
    return out, sink
