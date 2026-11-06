"""Prompts for the second round of the mechanism study (FinTradeBench only).

Writes analysis/mechanism/prompts/prompts2.jsonl. Every record is a round-0 agent
prompt on one of the 135 FinTradeBench questions with a non-empty pack, built
with the runner's own templates (src/runner.py) from the same oracle pack as
prompts.jsonl:

  set="sig"     Signal composition. The evidence pack is SUBSET, never edited:
                each kept line or indicator is byte-identical to the original pack,
                values untouched, and the record lists exactly which components
                were kept. Blocks:
                  PX    raw market data   (AdjClose first/last/pct_change)
                  TECH  derived technical (MA_20, MACD, MACD_Signal, RSI, EMA_20, OBV)
                  FACT  derived return factors (reversal / momentum / max return)
                  FUND  company fundamentals (the ten F_ ratios)
                Variants: all 16 block subsets (full factorial; "PX+TECH+FACT+FUND"
                is the original pack), each fundamentals group left out
                (PROF, VAL, LEV), the pack without its NA entries, and the
                golden-indicator columns alone (with and without PX).
                A subset is a diagnostic, NOT a labelled item: removing a block a
                question needs may make abstaining correct. Correctness is only
                scored on the original pack; on subsets we report shifts.
  set="forced"  The same prompt with the non-committal labels removed from the
                answer space (the paper's "Phase 1": confidence read before an
                abstention option exists). Also for the pilot10 O/C/Cp packs.
  set="thresh"  The original prompt plus an instructed confidence threshold T
                (the paper's "Phase 4"), T in 0..100.

Nothing here calls a model.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import replace
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "analysis" / "selective_commitment" / "pilot10"))

from src.evidence import EvidencePack, golden_to_columns  # noqa: E402
from src.runner import (LANE_NOTES, ROLE_PROMPTS, USER_TEMPLATE,  # noqa: E402
                        _label_semantics)
from src.schema import load_schemas  # noqa: E402

from build_prompts import AGENTS, oracle_pack  # noqa: E402

TECH = ["MA_20", "MACD", "MACD_Signal", "RSI", "EMA_20", "OBV"]
FACT = ["One_Day_Reversal", "Max_Return_20D", "Momentum_5D", "Momentum_20D",
        "Mean_Reversal_60D", "Short_Term_Reversal_1month",
        "Medium_Term_Momentum_2month_to_12month",
        "Long_Term_Reversal_13month_to_60month"]
FUND_GROUPS = {
    "PROF": ["F_Cash Flow/Assets", "F_Sales/Assets", "F_Return on Assets",
             "F_Return on Equity"],
    "VAL": ["F_Book/Price", "F_Earnings/Price", "F_Forecast Earnings/Price",
            "F_Dividend Yield"],
    "LEV": ["F_Debt/Assets", "F_Debt/Equity"],
}
FUND = [c for g in FUND_GROUPS.values() for c in g]
BLOCKS = ("PX", "TECH", "FACT", "FUND")
BLOCK_COLS = {"TECH": TECH, "FACT": FACT, "FUND": FUND}
THRESHOLDS = (0, 20, 40, 60, 80, 100)


def compose(pack, keep_px, keep_cols, drop_na=False):
    """Subset a pack's text. Returns (trading, fundamental, kept components)."""
    kept = []

    def chunks(text):
        out, cur = [], []
        for line in text.splitlines():
            if line.startswith("[") and cur:
                out.append(cur)
                cur = []
            if line.strip():
                cur.append(line)
        if cur:
            out.append(cur)
        return out

    trading = []
    for ch in chunks(pack.trading_context):
        head, body = ch[0], []
        tkr = head.split("]")[0].lstrip("[")
        if "No data" in head:  # missing-data notice: kept with any trading block
            if keep_px or keep_cols & set(TECH + FACT):
                trading.append(head + "\n")
                kept.append(f"{tkr}:notice")
            continue
        for line in ch[1:]:
            if line.startswith("- AdjClose:"):
                if keep_px:
                    body.append(line)
                    kept.append(f"{tkr}:AdjClose")
            elif line.startswith("- Indicators: "):
                items = line[len("- Indicators: "):].split(", ")
                sel = [it for it in items if it.split("=")[0] in keep_cols
                       and not (drop_na and it.endswith("=NA"))]
                if sel:
                    body.append("- Indicators: " + ", ".join(sel))
                    kept += [f"{tkr}:{it.split('=')[0]}" for it in sel]
            else:
                raise ValueError(f"unexpected trading line: {line!r}")
        if body:
            trading.append("\n".join([head] + body) + "\n")

    fundamental = []
    for ch in chunks(pack.fundamental_context):
        head, body = ch[0], []
        tkr = head.split("]")[0].lstrip("[")
        if "No data" in head:
            if keep_cols & set(FUND):
                fundamental.append(head + "\n")
                kept.append(f"{tkr}:notice")
            continue
        for line in ch[1:]:
            col, val = line.strip()[2:].rsplit(": ", 1)
            if col in keep_cols and not (drop_na and val == "NA"):
                body.append(line)
                kept.append(f"{tkr}:{col}")
        if body:
            fundamental.append("\n".join([head] + body) + "\n")
    return "\n".join(trading), "\n".join(fundamental), kept


def user_text(schema, trading, fundamental, space=None, extra=""):
    space = space or list(schema.answer_space)
    return USER_TEMPLATE.format(
        trading=trading, fundamental=fundamental, question=schema.question,
        debate_block="", space=", ".join(space),
        label_semantics=_label_semantics(schema) + extra)


def variants(golden):
    v = {}
    for k in range(len(BLOCKS) + 1):
        for sub in combinations(BLOCKS, k):
            cols = {c for b in sub if b != "PX" for c in BLOCK_COLS[b]}
            v["+".join(sub) or "none"] = ("PX" in sub, cols, False)
    allc = set(TECH + FACT + FUND)
    for g, cols in FUND_GROUPS.items():
        v[f"minus_{g}"] = (True, allc - set(cols), False)
    v["no_NA"] = (True, allc, True)
    v["golden_only"] = (False, set(golden), False)
    v["golden+PX"] = (True, set(golden), False)
    return v


def main():
    schemas = load_schemas()
    base = [json.loads(l) for l in (HERE / "prompts" / "prompts.jsonl")
            .read_text(encoding="utf-8").splitlines()]
    r0 = [r for r in base if r["set"] == "ftb139" and r["round"] == 0]
    qids = sorted({r["qid"] for r in r0})
    out, skipped = [], Counter()

    def rec(s, **kw):
        kw.update(qid=s.question_id, lane=s.lane, gold=s.gold_label,
                  noncommit=sorted(s.noncommit_set), round=0)
        kw.setdefault("answer_space", list(s.answer_space))
        kw.setdefault("cond", "O")
        kw.setdefault("for_model", "all")
        out.append(kw)

    for qid in qids:
        s = schemas[qid]
        pack = oracle_pack(s)
        golden = golden_to_columns(s.golden_indicators)
        req = {b: bool(set(golden) & set(BLOCK_COLS[b])) for b in BLOCK_COLS}
        req["PX"] = False  # no golden_indicators token maps to the price series
        committed = [y for y in s.answer_space if y not in s.noncommit_set]
        for agent in AGENTS:
            system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, s.lane)])
            orig = next(r for r in r0 if r["qid"] == qid and r["agent"] == agent)
            seen = {}
            for name, (px, cols, dna) in variants(golden).items():
                tr, fu, kept = compose(pack, px, cols, dna)
                u = user_text(s, tr, fu)
                if name == "PX+TECH+FACT+FUND":
                    assert u == orig["user"], (qid, agent)  # subsetting is lossless
                if u in seen:  # e.g. no NA entries, or golden set empty
                    skipped[name] += 1
                    continue
                seen[u] = name
                rec(s, set="sig", agent=agent, variant=name, system=system, user=u,
                    meta={"kept": kept, "golden_cols": golden, "required": req,
                          "n_kept": len(kept)})
            rec(s, set="forced", agent=agent, variant="forced", system=system,
                user=user_text(s, pack.trading_context, pack.fundamental_context,
                               committed),
                answer_space=committed)
            for t in THRESHOLDS:
                extra = (f" Before answering, privately estimate on a 0-100 scale the "
                         f"probability that a committed answer ({', '.join(committed)}) "
                         f"would be judged correct by an expert with complete "
                         f"information; do not output this number. If it is {t} or "
                         f"higher, give your committed answer. If it is below {t}, "
                         f"answer with a non-committal label "
                         f"({', '.join(sorted(s.noncommit_set))}).")
                rec(s, set="thresh", agent=agent, variant=f"T{t}", system=system,
                    user=user_text(s, pack.trading_context, pack.fundamental_context,
                                   extra=extra))

    from pilot10_spec import QIDS
    ev = REPO / "analysis" / "selective_commitment" / "pilot10" / "evidence"
    for qid in QIDS:
        s = schemas[qid]
        committed = [y for y in s.answer_space if y not in s.noncommit_set]
        for cond in ("O", "C", "Cp"):
            p = ev / f"{qid}__{cond}.json"
            if not p.exists():
                continue
            pack = EvidencePack(**json.loads(p.read_text(encoding="utf-8"))["pack"])
            for agent in AGENTS:
                system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, s.lane)])
                rec(s, set="forced_pilot10", agent=agent, cond=cond, variant="forced",
                    system=system, answer_space=committed,
                    user=user_text(s, pack.trading_context, pack.fundamental_context,
                                   committed))

    od = HERE / "prompts"
    with open(od / "prompts2.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    c = Counter((r["set"], r.get("variant")) for r in out)
    for k in sorted(c):
        print(k, c[k])
    print("identical-to-another-variant (skipped):", dict(skipped))
    print("wrote", od / "prompts2.jsonl", len(out))


if __name__ == "__main__":
    main()
