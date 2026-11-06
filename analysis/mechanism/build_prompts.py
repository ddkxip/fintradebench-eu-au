"""Build the exact agent prompts for the activation-level study (FinTradeBench only).

Writes analysis/mechanism/prompts/prompts.jsonl, one record per prompt:

  set="ftb139"   the 139 headline-eligible FinTradeBench questions, both agents,
                 round 0 (the prompt the E-A' runs sent) and round 1 (with the
                 debate block each model actually saw, rebuilt from its raw
                 decodes). Observed label counts from the Ollama runs ride along.
  set="pilot10"  the pilot10 matched-evidence units (O / C / Cp), both agents,
                 round 0. Held out from any direction fitting.
  set="swap"     partner-message swap for round 1: the same agent and evidence,
                 with the partner's message replaced by a REAL decode (another
                 model's or this model's) that committed or that hedged. No
                 text is written by us; every partner message is a logged decode.

Prompts are byte-identical to src/runner.py (ROLE_PROMPTS, LANE_NOTES,
USER_TEMPLATE, DEBATE_TEMPLATE). Nothing here calls a model.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "analysis" / "selective_commitment" / "pilot10"))

import pandas as pd  # noqa: E402

from src.evidence import EvidencePack, build_pack  # noqa: E402
from src.runner import (DEBATE_TEMPLATE, LANE_NOTES, ROLE_PROMPTS,  # noqa: E402
                        USER_TEMPLATE, _label_semantics, modal_label_and_rationale)
from src.schema import load_schemas  # noqa: E402

RUNS = {"gemma4": "ea_full_gemma4", "qwen3_8b": "ea_full_qwen3"}
# The 17 questions repaired after the evidence-coverage bug (EVIDENCE_COVERAGE_BUG.md)
# were rerun; their decodes replace the ea_full ones, which saw empty packs.
EVFIX = {"gemma4": "evfix_gemma4", "qwen3_8b": "evfix_qwen3"}
# Extra logged decodes used only as partner messages in the swap set.
DONOR_RUNS = ["ea_full_gemma4", "ea_full_qwen3", "gemini_full139",
              "ea_full_hf_qwen36_27b_fp8"]
AGENTS = ("fundamental", "trading")
OPP = {"fundamental": "trading", "trading": "fundamental"}


def prompt(schema, pack, agent, debate_block=""):
    system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, schema.lane)])
    user = USER_TEMPLATE.format(
        trading=pack.trading_context, fundamental=pack.fundamental_context,
        question=schema.question, debate_block=debate_block,
        space=", ".join(schema.answer_space),
        label_semantics=_label_semantics(schema))
    return system, user


def oracle_pack(schema):
    cands = [y for y in schema.answer_space if y.isupper() and 2 <= len(y) <= 5]
    return build_pack(schema.question_id, schema.lane, schema.question,
                      schema.golden_indicators, candidate_tickers=cands)


def load_decodes(run, fix=None):
    by = defaultdict(list)
    p = REPO / "results" / "raw" / run / "decodes.jsonl"
    for line in p.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        by[(r["question_id"], r["agent"], r["round"])].append(r)
    if fix:
        fixed = load_decodes(fix)
        for qid in {k[0] for k in fixed}:
            for k in [k for k in by if k[0] == qid]:
                del by[k]
        by.update(fixed)
    return by


def rationale_of(rec):
    try:
        return json.loads(rec["raw_text"]).get("rationale", "")[:500]
    except Exception:
        return ""


def main():
    schemas = load_schemas()
    qids = sorted(set(pd.read_csv(REPO / "results" / RUNS["gemma4"] / "rows.csv")
                      ["question_id"]))
    assert len(qids) == 139, len(qids)
    decodes = {m: load_decodes(r, EVFIX[m]) for m, r in RUNS.items()}
    fixed_qids = {json.loads(l)["question_id"] for l in
                  (REPO / "results" / "raw" / EVFIX["gemma4"] / "decodes.jsonl")
                  .read_text(encoding="utf-8").splitlines()}
    # Donor decodes on repaired questions saw empty packs: unusable as partners.
    donors = {r: load_decodes(r) for r in DONOR_RUNS
              if (REPO / "results" / "raw" / r / "decodes.jsonl").exists()}
    donors.update({f"evfix_{m}": load_decodes(EVFIX[m]) for m in RUNS})
    dropped = []
    out = []

    def rec(**kw):
        s = kw.pop("schema")
        kw.update(qid=s.question_id, lane=s.lane, gold=s.gold_label,
                  answer_space=list(s.answer_space),
                  noncommit=sorted(s.noncommit_set))
        out.append(kw)

    for qid in qids:
        s = schemas[qid]
        pack = oracle_pack(s)
        if not (pack.trading_context or pack.fundamental_context):
            dropped.append(qid)  # still empty after the fix: abstaining is correct
            continue
        for agent in AGENTS:
            sys_, usr = prompt(s, pack, agent)
            obs = {m: dict(Counter(r["parsed_label"] for r in d[(qid, agent, 0)]
                                   if r["parsed_label"])) for m, d in decodes.items()}
            rec(set="ftb139", schema=s, agent=agent, round=0, cond="O",
                system=sys_, user=usr, observed=obs, for_model="all")
            # Round 1 differs per model: each saw its own partner's modal answer.
            for m, d in decodes.items():
                lab, rat = modal_label_and_rationale(d[(qid, OPP[agent], 0)], s)
                block = DEBATE_TEMPLATE.format(opp_role=OPP[agent], opp_label=lab,
                                               opp_rationale=rat)
                sys_, usr = prompt(s, pack, agent, block)
                obs1 = dict(Counter(r["parsed_label"] for r in d[(qid, agent, 1)]
                                    if r["parsed_label"]))
                rec(set="ftb139", schema=s, agent=agent, round=1, cond="O",
                    system=sys_, user=usr, observed={m: obs1}, for_model=m,
                    partner_label=lab)

            # Swap set: real partner decodes, one committed and one hedged,
            # taken from the OPPOSITE agent role so the debate framing is unchanged.
            pool = {"commit_gold": None, "commit_other": None, "hedge": None}
            for run, d in donors.items():
                if qid in fixed_qids and not run.startswith("evfix_"):
                    continue
                for r in d[(qid, OPP[agent], 0)]:
                    lab, rat = r["parsed_label"], rationale_of(r)
                    if not lab or not rat:
                        continue
                    if lab in s.noncommit_set:
                        kind = "hedge"
                    elif lab == s.gold_label:
                        kind = "commit_gold"
                    else:
                        kind = "commit_other"
                    if pool[kind] is None:
                        pool[kind] = (lab, rat, run, r["decode"])
            for kind, v in pool.items():
                if v is None:
                    continue
                lab, rat, run, dec = v
                block = DEBATE_TEMPLATE.format(opp_role=OPP[agent], opp_label=lab,
                                               opp_rationale=rat)
                sys_, usr = prompt(s, pack, agent, block)
                rec(set="swap", schema=s, agent=agent, round=1, cond=kind,
                    system=sys_, user=usr, observed={}, for_model="all",
                    partner_label=lab, partner_source=f"{run}#{dec}")

    from pilot10_spec import QIDS
    ev = REPO / "analysis" / "selective_commitment" / "pilot10" / "evidence"
    for qid in QIDS:
        s = schemas[qid]
        for cond in ("O", "C", "Cp"):
            p = ev / f"{qid}__{cond}.json"
            if not p.exists():
                continue
            pack = EvidencePack(**json.loads(p.read_text(encoding="utf-8"))["pack"])
            for agent in AGENTS:
                sys_, usr = prompt(s, pack, agent)
                rec(set="pilot10", schema=s, agent=agent, round=0, cond=cond,
                    system=sys_, user=usr, observed={}, for_model="all")

    od = HERE / "prompts"
    od.mkdir(exist_ok=True)
    with open(od / "prompts.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    c = Counter((r["set"], r["round"], r["cond"]) for r in out)
    for k in sorted(c):
        print(k, c[k])
    print("dropped (empty pack):", dropped)
    print("wrote", od / "prompts.jsonl", len(out))


if __name__ == "__main__":
    main()
