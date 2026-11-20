"""Scale-up step 1: correction layer, eligibility and C / C' candidates for the 135 questions.

Nothing here calls a model, edits a value or overwrites a benchmark file.

1. Correction layer (errata_v1.json). One entry per FinTradeBench question with evidence
   (the 135), each change carrying its source:
   - NA review (na_review/NA_DECISIONS.csv): gold relabels; golden-list fixes (E/P and
     forecast E/P dropped, empty in every source file); references that read NA as
     information.
   - Claude's annotation pass and the inventory audit: items not valid
     (reference_problem, ambiguous_question, evidence_problem) and FATAL auto flags.
   - pilot10 human review: the pilot questions are marked exploratory.
2. Eligibility (eligibility.csv). An item enters the confirmatory C / C' set if it is
   valid, not FATAL, not a pilot question, has a committed (corrected) gold, and at least
   one golden concept is present with real values.
3. Candidates (evidence/<qid>__{O,C,Cp}.json + MANIFEST.json), same rules as pilot10
   (pilot10/variants.py functions are reused unchanged):
   - C removes every concept group holding a present golden indicator: profitability,
     valuation, leverage, income, or the whole trading block. Removal is of whole lines /
     COL=value tokens; the identity check must pass (no removed value recoverable).
   - C' removes non-golden columns from untouched groups, matched in size to C as
     closely as the pack allows; the size ratio is recorded.
   Every C and C' is PROVISIONAL until the agents and, where they disagree, the human
   confirm it (same review as pilot10).

  python analysis/selective_commitment/scale135/build_candidates.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
REPO = SC.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SC / "pilot10"))

from src.evidence import golden_to_columns  # noqa: E402
from src.schema import load_schemas  # noqa: E402

from pilot10_spec import QIDS as PILOT  # noqa: E402
from variants import (ALL_TRADING, identity_leaks, pack_for,  # noqa: E402
                      present_values, remove)

EMPTY_COLS = {"F_Earnings/Price", "F_Forecast Earnings/Price"}  # 0 of 100 source files
GROUPS = {
    "profitability": ["F_Return on Assets", "F_Return on Equity", "F_Cash Flow/Assets",
                      "F_Sales/Assets"],
    "valuation": ["F_Book/Price", "F_Earnings/Price", "F_Forecast Earnings/Price"],
    "leverage": ["F_Debt/Assets", "F_Debt/Equity"],
    "income": ["F_Dividend Yield"],
}
TRADING = ["Adj. Close", "MA_20", "MACD", "MACD_Signal", "RSI", "EMA_20", "OBV",
           "One_Day_Reversal", "Max_Return_20D", "Momentum_5D", "Momentum_20D",
           "Mean_Reversal_60D", "Short_Term_Reversal_1month",
           "Medium_Term_Momentum_2month_to_12month",
           "Long_Term_Reversal_13month_to_60month"]
# placebo order: least question-related first (reversal factors, then the rest)
PLACEBO_TRADING = ["One_Day_Reversal", "Max_Return_20D", "Mean_Reversal_60D",
                   "Long_Term_Reversal_13month_to_60month", "Short_Term_Reversal_1month",
                   "OBV", "Momentum_5D"]
PLACEBO_FUND = ["F_Dividend Yield", "F_Sales/Assets", "F_Debt/Equity", "F_Debt/Assets",
                "F_Cash Flow/Assets", "F_Book/Price", "F_Return on Assets",
                "F_Return on Equity"]


GUTTED = 0.75  # C may remove at most this share of the pack's real values


def units(pack):
    """Real (non-NA) data values in a pack, as (ticker, column) pairs: each AdjClose
    line, each COL=value indicator token and each fundamental line is one value. This
    is the common unit for C and C' sizes (a whole-trading removal is many values)."""
    out, tkr = set(), None
    for ln in (pack.trading_context + "\n" + pack.fundamental_context).splitlines():
        s = ln.strip()
        if s.startswith("["):
            tkr = s[1:].split("]", 1)[0]
        elif s.startswith("- AdjClose:"):
            out.add((tkr, "Adj. Close"))
        elif s.startswith("- Indicators:"):
            for t in s.split(":", 1)[1].split(","):
                k, _, v = t.strip().partition("=")
                if v and v != "NA":
                    out.add((tkr, k))
        elif s.startswith("* "):
            k, _, v = s[2:].rpartition(": ")
            if v and v != "NA":
                out.add((tkr, k))
    return out


def group_of(col):
    if col in TRADING:
        return "trading"
    return next((g for g, cs in GROUPS.items() if col in cs), None)


def real(vals, c):
    return c in vals and vals[c] not in ("", "NA")


def errata():
    schemas = load_schemas()
    prompts = [json.loads(l) for l in (REPO / "analysis" / "mechanism" / "prompts" /
                                       "prompts.jsonl").read_text(encoding="utf-8").splitlines()]
    q135 = sorted({r["qid"] for r in prompts if r["set"] == "ftb139" and r["round"] == 0},
                  key=lambda q: (q[:2] if q.startswith("FT") else q[:1], int(q.lstrip("FT"))))
    inv = pd.read_csv(SC / "data" / "core400_inventory.csv")
    ann = pd.read_csv(SC / "annotation" / "responses" / "annotations_claude.csv")
    inv = inv.merge(ann, left_on="row_uid", right_on="item_uid", how="left") \
        .set_index("question_id")
    na = pd.read_csv(SC / "na_review" / "NA_DECISIONS.csv", dtype=str).set_index("qid")
    out = {}
    for q in q135:
        s = schemas[q]
        e = {"qid": q, "uid": inv.at[q, "row_uid"] if q in inv.index else "",
             "lane": s.lane, "answer_type": s.answer_type, "gold_schema": s.gold_label,
             "gold": s.gold_label, "golden_schema": golden_to_columns(s.golden_indicators),
             "changes": [], "flags": []}
        e["golden"] = list(e["golden_schema"])
        if q in na.index:
            d = na.loc[q]
            if d.action == "relabel_gold":
                e["gold"] = d.proposed_gold
                e["changes"].append(f"gold {s.gold_label} -> {d.proposed_gold} "
                                    f"(NA review, decided by {d.decided_by})")
            if d.action in ("fix_golden_list", "relabel_gold"):
                drop = [c for c in e["golden"] if c in EMPTY_COLS]
                if drop:
                    e["golden"] = [c for c in e["golden"] if c not in EMPTY_COLS]
                    e["changes"].append(f"golden list drops {drop} (column empty in every "
                                        f"source file; NA review)")
            if d.reference_treats_na == "infers_from_NA":
                e["flags"].append("reference_text_reads_NA_as_information (NA review)")
        if q in inv.index:
            v = inv.at[q, "item_validity"]
            if isinstance(v, str) and v != "valid":
                e["flags"].append(f"{v} (Claude annotation pass: {inv.at[q, 'notes']})")
            if bool(inv.at[q, "fatal_issue_auto"]):
                e["flags"].append("FATAL auto flag (inventory audit: "
                                  f"{inv.at[q, 'issue_tags']})")
        if q in PILOT:
            e["flags"].append("pilot10 question (exploratory; human-verified variants exist)")
        e["committed"] = e["gold"] not in s.noncommit_set
        out[q] = e
    return out


FALLBACK_ORDER = ["trading", "profitability", "valuation", "leverage", "income"]


def candidate(qid, golden):
    """All golden groups removed; if that guts the pack, the single golden group that
    comes first in FALLBACK_ORDER and passes (the pilot's FT7/FT12/FT14 rule: remove the
    question's main concept). The rule used is recorded."""
    base = pack_for(qid)
    vals = present_values(base)
    present = [c for c in golden if real(vals, c)]
    groups = sorted({group_of(c) for c in present} - {None})
    if not groups:
        return base, None, None, "no golden indicator present with a real value"
    tries = [("all_golden_groups", groups)] + [
        ("main_group_fallback", [g]) for g in FALLBACK_ORDER if g in groups and len(groups) > 1]
    last = None
    for rule, gs in tries:
        out = _build(base, vals, gs)
        if not out[3]:
            out[1][1]["rule"] = rule
            return out
        last = out
    return last


def _build(base, vals, groups):
    rm_c = ([ALL_TRADING] if "trading" in groups else []) + \
        [c for g in groups if g != "trading" for c in GROUPS[g]]
    rm_c = [c for c in rm_c if c == ALL_TRADING or c in vals]
    c_pack, c_removed = remove(base, rm_c)
    leaks = identity_leaks(vals, present_values(c_pack))
    if leaks:
        return base, None, None, f"identity leak: {leaks}"
    u0 = units(base)
    n_c = len(u0 - units(c_pack))
    share = n_c / max(len(u0), 1)
    c_info = {"groups": groups, "remove": rm_c, "removed_verbatim": c_removed,
              "n_removed": n_c, "share_of_values": round(share, 2), "identity_leaks": leaks}
    if share > GUTTED:
        return base, (c_pack, c_info), None, f"C would remove {share:.0%} of the pack (gutted)"
    # placebo: real-valued columns outside every touched group, added in a fixed order
    # until its size (in values) reaches C's
    # least question-related first: dividend yield and reversal factors, then the rest
    fund = [c for c in PLACEBO_FUND if group_of(c) not in groups and real(vals, c)]
    trad = [c for c in PLACEBO_TRADING if real(vals, c)] if "trading" not in groups else []
    pool = fund[:1] + trad + fund[1:] if fund[:1] == ["F_Dividend Yield"] else trad + fund
    rm_p, n_p = [], 0
    for c in pool:
        if n_p >= n_c:
            break
        rm_p.append(c)
        n_p = len(u0 - units(remove(base, rm_p)[0]))
    if not rm_p:
        return base, (c_pack, c_info), None, ""
    p_pack, p_removed = remove(base, rm_p)
    p_info = {"remove": rm_p, "removed_verbatim": p_removed, "n_removed": n_p,
              "size_ratio": round(n_p / max(n_c, 1), 2)}
    return base, (c_pack, c_info), (p_pack, p_info), ""


def main():
    E = errata()
    (HERE / "errata_v1.json").write_text(json.dumps(
        {"version": "errata_v1", "date": "2026-11-19",
         "note": "Proposed corrections layered over FinTradeBench; the benchmark files are "
                 "unchanged. Each change names its source.",
         "items": list(E.values())}, indent=1), encoding="utf-8")
    ev = HERE / "evidence"
    ev.mkdir(exist_ok=True)
    rows, manifest = [], []
    for q, e in E.items():
        reason = []
        if any(f.startswith(("reference_problem", "ambiguous_question", "evidence_problem"))
               for f in e["flags"]):
            reason.append("not valid (annotation pass)")
        if any(f.startswith("FATAL") for f in e["flags"]):
            reason.append("FATAL flag")
        if q in PILOT:
            reason.append("pilot10 (exploratory)")
        if not e["committed"]:
            reason.append("non-committal gold (O-only, balanced/insufficient set)")
        c = p = None
        note = ""
        if not reason:
            base, c, p, note = candidate(q, e["golden"])
            if note:
                reason.append(note)
            elif p is None:
                reason.append("no placebo possible (every real column is in a golden group)")
        row = {"qid": q, "lane": e["lane"], "answer_type": e["answer_type"], "gold": e["gold"],
               "committed": e["committed"], "eligible": not reason,
               "excluded_because": "; ".join(reason)}
        if c and not reason:
            row.update({"c_rule": c[1]["rule"],
                        "c_groups": "+".join(c[1]["groups"]), "c_n_removed": c[1]["n_removed"],
                        "c_share_of_values": c[1]["share_of_values"],
                        "cp_n_removed": p[1]["n_removed"], "cp_size_ratio": p[1]["size_ratio"]})
            for cond, (pk, info) in (("O", (base, None)), ("C", c), ("Cp", p)):
                rec = {"qid": q, "condition": cond, "gold": e["gold"],
                       "status": "original" if cond == "O"
                       else "PROVISIONAL_needs_review", "pack": asdict(pk)}
                if info:
                    rec.update({k: v for k, v in info.items()})
                    rec["rationale"] = (
                        f"All golden concept groups removed ({'+'.join(c[1]['groups'])})."
                        if cond == "C" and c[1]["rule"] == "all_golden_groups" else
                        f"The question's main golden concept removed ({c[1]['groups'][0]}); "
                        f"removing every golden group would have gutted the pack."
                        if cond == "C" else
                        f"Placebo: {len(info['remove'])} non-golden columns outside the "
                        f"golden groups, size ratio {info['size_ratio']} vs C.")
                (ev / f"{q}__{cond}.json").write_text(json.dumps(rec, indent=1, default=str),
                                                      encoding="utf-8")
                manifest.append({k: rec.get(k) for k in ("qid", "condition", "n_removed",
                                                          "status")})
        rows.append(row)
    D = pd.DataFrame(rows)
    D.to_csv(HERE / "eligibility.csv", index=False)
    (ev / "MANIFEST.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    el = D[D.eligible]
    print(f"{len(D)} questions; eligible for C/C': {len(el)}")
    print("by lane:", dict(Counter(el.lane)), "| rule:", dict(Counter(el.c_rule)),
          "| C groups:", dict(Counter(el.c_groups)))
    print("excluded:", dict(Counter(r for s in D.excluded_because for r in s.split("; ") if r)))
    print("placebo size ratio: median", el.cp_size_ratio.median(), "min", el.cp_size_ratio.min())
    print("C share of the pack's values: median", el.c_share_of_values.median(),
          "max", el.c_share_of_values.max())
    print("placebo size ratio >= 0.5:", int((el.cp_size_ratio >= .5).sum()), "of", len(el))


if __name__ == "__main__":
    main()
