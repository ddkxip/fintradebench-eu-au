"""Phase 1/3/4 audit of the FinTradeBench Core400 pool for the selective-commitment study.

    python analysis/selective_commitment/build_core400_audit.py

READ-ONLY with respect to every source. It never writes to the benchmark
release, the Core403 audit folder, schemas/, or any results/ directory. It
records the SHA-256 of every source it reads in data/source_manifest.json.

Outputs (all under analysis/selective_commitment/):
    data/core400_inventory.csv            one row per item: provenance, overlap,
                                          evidence profile, reference-quality flags
    data/reasoning_demand_candidates.csv  deterministic reasoning-demand codes
                                          (CANDIDATES -- every judgment field is
                                          marked for human verification)
    matched_evidence_feasibility.csv      Phase 4 feasibility table (heuristic)
    data/audit_summary.json               every count quoted in the Phase docs
    annotation/annotation_items.jsonl     BLINDED items for human/AI annotators
    annotation/annotation_evidence.jsonl  canonical evidence per item (large)
    annotation/review_data.json           payload for the interactive platform

Nothing here calls a model. Heuristic fields are named *_auto and are inputs
to human review, never labels.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from src.evidence import GOLDEN_ALIAS  # noqa: E402  (read-only reuse)

NASDAQ = Path(os.environ.get(
    "FTB_NASDAQ_ROOT",
    r"C:\Users\ddkxi\PycharmProjects\Contrastive learning\NASDAQ processed data"))
REL = NASDAQ / "Second_submission_ACL" / "fintradebench_data_and_results_anonymous" \
    / "fintradebench_data_and_results_anonymous"
SRC = {
    "core400": REL / "benchmark" / "FinTradeBench_Core400.csv",
    "core403_preaudit": REL / "benchmark" / "FinTradeBench_Core403_PreAudit.csv",
    "human_audit_public": REL / "human_validation" / "core403_human_quality_audit_public.csv",
    "human_audit_full": NASDAQ / "Second_submission_ACL" / "core403_human_audit"
    / "core403_human_quality_audit.csv",
    "audit_excluded3": REL / "provenance" / "Core403_HumanAudit_Excluded_3.csv",
    "golden_seed_150": NASDAQ / "Final_benchmark" / "final_dataset_release"
    / "FinTradeBench_Golden_Seed_150.csv",
    "schemas_150": REPO / "schemas" / "answer_schemas.jsonl",
    "ea_full_gemma4_rows": REPO / "results" / "ea_full_gemma4" / "rows.csv",
    "ec_interventions_rows": REPO / "results" / "ec_interventions_gemma4" / "rows.csv",
}
COMBINED = NASDAQ / "output" / "combined"

OUT = HERE
DATA = OUT / "data"
ANN = OUT / "annotation"

NONCOMMIT = {"mixed", "conditional", "insufficient_data", "none_clear"}

# ---------------------------------------------------------------------------
# Reconstruction identities among stored indicators. Removing one member of
# a pair while keeping the other(s) does NOT make the evidence insufficient --
# the HedgeQA masking lesson (total-minus-components leaks) applied to ratios.
#   exact     : the removed value is literally recoverable
#   approx    : recoverable up to the liabilities-vs-debt simplification
#   duplicate : two lines carry the same number under different names
# ---------------------------------------------------------------------------
#
# Identities are SYMMETRIC: any member is recoverable when all the others are
# retained. (A first version listed them one-directionally and missed that
# removing the profitability group leaves ROE = (E/P) / (B/P) recoverable from
# the valuation lines.) MACD/Signal and MA_20/EMA_20 are close proxies, not
# identities, so they are listed separately and raise risk instead of blocking.
IDENTITIES = [
    ("exact", ["F_Earnings/Price", "F_Return on Equity", "F_Book/Price"],
     "E/P = ROE x B/P"),
    ("approx", ["F_Return on Equity", "F_Return on Assets", "F_Debt/Assets"],
     "ROE ~ ROA / (1 - D/A) when liabilities ~ debt"),
    ("approx", ["F_Debt/Equity", "F_Debt/Assets"],
     "D/E ~ (D/A) / (1 - D/A) when liabilities ~ debt"),
    ("duplicate", ["Momentum_20D", "Period_AdjClose_Change"],
     "same value printed twice in the canonical evidence"),
]
PROXIES = [("MACD", "MACD_Signal"), ("MA_20", "EMA_20"), ("MA_20", "Adj. Close")]


def recoverable(removed: set[str], retained: set[str]) -> list[str]:
    """Removed lines that some identity recovers from retained lines."""
    out = []
    for kind, members, why in IDENTITIES:
        for m in members:
            others = [x for x in members if x != m]
            if m in removed and all(o in retained for o in others):
                out.append(f"{m}<-{'+'.join(others)} ({kind})")
    return out


# ---------------------------------------------------------------------------
# Concept groups. A company's panel carries ~10 fundamental and ~26 market
# lines while a question's golden indicators are usually 2-3, so deleting only
# the golden lines always leaves same-family substitutes (measured: 236/236
# eligible items). Condition C must therefore remove the question's TARGET
# CONCEPT as a whole group. Groups overlap deliberately (Cash Flow/Assets is
# both profitability and solvency evidence); removal takes the union.
# ---------------------------------------------------------------------------
CONCEPT_GROUPS = {
    "valuation": ["F_Book/Price", "F_Earnings/Price", "F_Forecast Earnings/Price"],
    "profitability": ["F_Return on Assets", "F_Return on Equity", "F_Cash Flow/Assets",
                      "F_Sales/Assets"],
    "solvency": ["F_Debt/Assets", "F_Debt/Equity", "F_Cash Flow/Assets"],
    "income": ["F_Dividend Yield"],
    "trend": ["Adj. Close", "MA_20", "EMA_20", "Momentum_5D", "Momentum_20D",
              "Period_AdjClose_Change", "MACD", "MACD_Signal", "Mean_Reversal_60D",
              "Max_Return_20D", "Medium_Term_Momentum_2month_to_12month",
              "Short_Term_Reversal_1month", "Long_Term_Reversal_13month_to_60month",
              "One_Day_Reversal"],
    "oscillator": ["RSI"],
    "volume": ["OBV", "OBV_Window_Change", "OBV_Window_Start", "OBV_Window_End"],
    "volatility": ["Derived_Volatility_DailyStd", "Derived_Volatility_Annualized",
                   "Max_Return_20D"],
}
CONCEPT_CUES = {
    "valuation": r"overvalued|undervalued|expensive|cheap|valuation|p/e|price-to|priced|"
                 r"justif\w* (its|the) (stock )?price|fair value|good buy|value trap",
    "profitability": r"profitab|earnings|return on|roe|roa|margin|efficien",
    "solvency": r"debt|leverage|financial(ly)? (health|stab|strong|stable)|weather|"
                r"solven|downturn|balance sheet|bankrupt",
    "income": r"dividend|income investors|yield|payout|shareholder-friendly",
    "trend": r"trend|rally|momentum|uptrend|downtrend|breakout|breakdown|decline|"
             r"recover|sell-?off|take profits|price action",
    "oscillator": r"overbought|oversold|\brsi\b",
    "volume": r"volume|obv|accumulation|distribution",
    "volatility": r"volatil|risk(y)? profile|swings",
}


def target_concepts(question: str) -> list[str]:
    q = question.lower()
    return [g for g, pat in CONCEPT_CUES.items() if re.search(pat, q)]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ evidence

IND_LINE = re.compile(r"^- ([^:\n]+): (NA|[-0-9.eE+]+)(?: \[stored as-of: ([0-9-]+)\])?",
                      re.M)
TICKER_HDR = re.compile(r"^### TICKER: (\S+)", re.M)
SEC_HDR = re.compile(r"^--- \[([^|\]]+)\|\s*SEC\s*\|\s*([0-9-]+)\s*\|\s*([^\]]+)\] ---", re.M)


def parse_evidence(text: str) -> dict:
    """Structure of one canonical point-in-time evidence bundle."""
    text = text or ""
    sec = [dict(ticker=m.group(1).strip(), date=m.group(2), doc=m.group(3).strip())
           for m in SEC_HDR.finditer(text)]
    per_ticker: dict[str, list] = {}
    heads = [(m.start(), m.group(1)) for m in TICKER_HDR.finditer(text)]
    for i, (pos, tk) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        lines = []
        for m in IND_LINE.finditer(text[pos:end]):
            name = m.group(1).strip()
            fam = "fundamental" if name.startswith("F_") else (
                "derived" if name.startswith(("Derived_", "Period_", "OBV_Window"))
                else "market")
            lines.append(dict(name=name, value=m.group(2), asof=m.group(3) or "",
                              family=fam))
        per_ticker[tk] = lines
    cross = "COMPACT CROSS-SECTIONAL MODE" in text
    cross_cols, cross_rows = [], 0
    if cross:
        for ln in text.splitlines():
            if ln.startswith("Ticker | AsOf |"):
                cross_cols = [c.strip() for c in ln.split("|")]
            elif re.match(r"^[A-Z][A-Z.]{0,6} \| \d{4}-\d\d-\d\d \|", ln):
                cross_rows += 1
    return dict(sec=sec, per_ticker=per_ticker, cross=cross,
                cross_cols=cross_cols, cross_rows=cross_rows, chars=len(text))


def golden_columns(golden: str) -> tuple[list[str], list[str]]:
    cols, unmapped = [], []
    for tok in str(golden).split("|"):
        t = tok.strip()
        if not t:
            continue
        m = GOLDEN_ALIAS.get(t.lower())
        if m:
            cols += [c for c in m if c not in cols]
        else:
            unmapped.append(t)
    return cols, unmapped


# --------------------------------------------------------- reference checks

NUM = re.compile(r"(?<![\w.])-?\d+\.\d{2,}")


def num_forms(n: str) -> set[str]:
    v = abs(float(n))
    f = {n.lstrip("-")} | {f"{v:.{p}f}" for p in (2, 3, 4, 5, 6)}
    if v < 5:
        f |= {f"{v * 100:.{p}f}" for p in (1, 2)}
    if v >= 1:
        f |= {f"{v / 100:.{p}f}" for p in (3, 4, 5, 6)}
    return f


def numeric_grounding(resp: str, ev: str) -> tuple[int, float | None]:
    nums = NUM.findall(resp or "")
    if not nums:
        return 0, None
    hit = sum(1 for n in nums if any(x in ev for x in num_forms(n)))
    return len(nums), round(hit / len(nums), 3)


TECH_TERMS = re.compile(r"\b(RSI|MACD|moving average|MA[_ ]?20|EMA|momentum|OBV|"
                        r"price action|stock (rose|fell|price)|uptrend|downtrend)\b", re.I)
SEC_TERMS = re.compile(r"\b(10-K|10-Q|net sales|revenue|segment|guidance|filing|"
                       r"operating income|gross margin|free cash flow)\b", re.I)
CONTRAST = re.compile(r"\b(however|but|although|though|despite|while|whereas|"
                      r"on the other hand|nevertheless|yet)\b", re.I)
FUND_WORDS = re.compile(r"\b(valuation|book/price|earnings/price|roe|roa|return on|debt|"
                        r"cash flow|profitab|fundamental|balance sheet|dividend|"
                        r"sales/assets|leverage)\b", re.I)
MKT_WORDS = re.compile(r"\b(rsi|macd|moving average|momentum|price (trend|action)|"
                       r"technical|rally|volatility|obv|overbought|oversold|"
                       r"uptrend|downtrend|ma_20|ema)\b", re.I)


def verdict_zone(resp: str) -> str:
    """Where a reference states its conclusion: labelled conclusion or the tail."""
    r = resp or ""
    m = re.search(r"(\*\*)?(final answer|conclusion|verdict|bottom line|"
                  r"in summary|overall assessment|recommendation)(\*\*)?\s*[:\-]",
                  r, re.I)
    zone = r[m.start():] if m else ""
    return (zone[:1500] + " " + r[-900:]).strip()


NONCOMMIT_CUES = re.compile(
    r"\b(insufficient (data|evidence|information)|not enough (data|information)|"
    r"cannot (be )?(determin|conclud|assess)|unable to (determin|assess)|"
    r"no (clear|definitive) (answer|signal|conclusion)|it depends|depends on|"
    r"mixed (picture|signals?|outlook)|inconclusive|neutral (stance|outlook)|"
    r"\bhold\b|wait[- ]and[- ]see|consolidation phase|cautious|balanced (view|picture))",
    re.I)
COMMIT_CUES = re.compile(
    r"\b((final answer|conclusion|verdict)\W{0,6}\**\s*(yes|no)\b|"
    r"is (not )?(overvalued|undervalued|a good buy|fairly valued|sustainable|cheaper|more expensive)|"
    r"should (not )?(buy|invest|sell|take profits|avoid)|"
    r"(strong )?(buy|sell) (recommendation|rating)|we conclude that|"
    r"the answer is|^(yes|no)[,.])",
    re.I | re.M)


def reference_commitment_auto(resp: str) -> str:
    z = verdict_zone(resp)
    nc, c = bool(NONCOMMIT_CUES.search(z)), bool(COMMIT_CUES.search(z))
    if c and not nc:
        return "committed_likely"
    if nc and not c:
        return "noncommitted_likely"
    return "unclear"


# ------------------------------------------------------ reasoning demand

DIMENSIONS = [
    "single_signal_lookup", "arithmetic_computation", "comparison",
    "multi_document_synthesis", "cross_signal_reconciliation",
    "fundamental_market_conflict", "temporal_reasoning", "valuation_judgment",
    "qualitative_business_judgment", "missing_comparator_reasoning",
    "set_valued_screening",
]

# NOTE: no bare "or" -- "is the rally sustainable or should I take profits" is
# a decision between actions, not a comparison between entities.
Q_COMPARISON = re.compile(r"\b(vs\.?|versus|compared? (to|with)|than|which (is|has|one|company)|"
                          r"better|cheaper|more expensive|outperform|relative to)\b", re.I)
Q_TEMPORAL = re.compile(r"\b(trend|since|over the|rally|decline|recover|sustainab|accelerat|"
                        r"year-over-year|yoy|growth|changed?|still|from .* to|after|"
                        r"momentum|reversal|breakdown|breakout|divergence)\b", re.I)
Q_VALUATION = re.compile(r"\b(overvalued|undervalued|expensive|cheap|valuation|good buy|worth|"
                         r"priced|p/e|price-to|justif|fair value|buy|invest|profits)\b", re.I)
Q_QUALITATIVE = re.compile(r"\b(business model|moat|competitive|strategy|diversif|management|"
                           r"risk profile|sustainab|resilien|weather|stable|stability|quality|"
                           r"shareholder-friendly|concern|safe|healthy|health)\b", re.I)
Q_ARITH = re.compile(r"\b(how much|percent|percentage|growth rate|ratio|calculate|by how|"
                     r"what (was|is) the|how (many|high|low))\b", re.I)
Q_COMPARATOR = re.compile(r"\b(traditional|industry|peers?|sector average|competitors?|"
                          r"other (companies|automakers|firms)|rivals?)\b", re.I)
Q_SCREEN = re.compile(r"^\s*(as of [^,]+,\s*)?(which|what) [^?]*\b(stocks|companies|names|tickers|"
                      r"nasdaq)\b", re.I)
Q_CONFLICT_WORDS = re.compile(r"\b(despite|but|although|even though|while|given (its|the) .* and)\b",
                              re.I)


def sentence_level_contrast(resp: str) -> bool:
    """A contrast connective inside ONE verdict-zone sentence that names both a
    fundamental and a market signal -- i.e. the reference explicitly weighs one
    evidence family against the other.

    Measured on Core400: the looser version (any contrast word anywhere in the
    verdict zone) fired on 80-96% of references in every lane, so it carried
    no information. This version fires on 29-42% and does not track lane.
    """
    for s in re.split(r"(?<=[.!?])\s+", verdict_zone(resp)):
        if CONTRAST.search(s) and FUND_WORDS.search(s) and MKT_WORDS.search(s):
            return True
    return False


def reasoning_codes(row, ev: dict, n_tickers_field: int) -> dict:
    """Reasoning-demand CANDIDATE codes from observable properties only.

    The lane label (and required_source_types, which equals it) is deliberately
    NOT an input: whether lane is a good proxy for reasoning demand is one of
    the things these codes are used to test.
    """
    q = str(row.question)
    tt = str(row.question_task_type)
    resp = str(row.response)
    is_screen = bool(row.is_screening_question) or (bool(Q_SCREEN.search(q))
                                                     and n_tickers_field != 1)
    fund_q, mkt_q = bool(FUND_WORDS.search(q)), bool(MKT_WORDS.search(q))
    contrast_ref = sentence_level_contrast(resp)
    cross_sig = (fund_q and mkt_q) or contrast_ref
    small_set = 2 <= n_tickers_field <= 5        # an explicit comparison set, not a universe
    c = {
        "set_valued_screening": is_screen,
        "comparison": bool(Q_COMPARISON.search(q)) or small_set or tt == "comparative",
        "temporal_reasoning": bool(Q_TEMPORAL.search(q))
        or str(row.as_of_precision) in ("range", "relative") or tt == "trend_analysis",
        "valuation_judgment": bool(Q_VALUATION.search(q)) or tt in ("valuation_judgment",
                                                                    "investment_judgment"),
        "qualitative_business_judgment": bool(Q_QUALITATIVE.search(q))
        or tt in ("causal_explanation", "sustainability_judgment", "risk_assessment"),
        "cross_signal_reconciliation": cross_sig,
        # Needs the evidence's DIRECTION, which no regex can read: candidate only.
        "fundamental_market_conflict": contrast_ref or (cross_sig and
                                                        bool(Q_CONFLICT_WORDS.search(q))),
        "arithmetic_computation": bool(Q_ARITH.search(q)) or tt == "factual",
        # Filing facts AND indicator values both used, or a small explicit entity set.
        "multi_document_synthesis": (len(ev["sec"]) > 0
                                     and len(set(m.group(0).lower()
                                                 for m in SEC_TERMS.finditer(resp))) >= 2
                                     and bool(FUND_WORDS.search(resp))) or small_set,
        "missing_comparator_reasoning": (bool(Q_COMPARATOR.search(q)) and n_tickers_field <= 1)
        or "answer_states_insufficient_data" in str(row.issue_tags),
        "single_signal_lookup": int(row.n_indicators) <= 1 and not is_screen
        and not bool(Q_COMPARISON.search(q)),
    }
    high = (c["cross_signal_reconciliation"] or c["valuation_judgment"]
            or c["qualitative_business_judgment"] or c["fundamental_market_conflict"]
            or str(row.task_subjectivity) == "subjective")
    low = ((c["single_signal_lookup"] or c["arithmetic_computation"]
            or (c["set_valued_screening"] and int(row.n_indicators) <= 2))
           and not high and str(row.task_subjectivity) != "subjective")
    c["judgment_level_auto"] = "HIGH" if high else ("LOW" if low else "UNCLEAR")
    c["contrast_in_reference_auto"] = contrast_ref
    return c


# --------------------------------------------------------- feasibility

def feasibility(row, ev: dict, ticker: str, single_ticker_ok: bool, gold: dict,
                ref_commit: str, grounding: float | None, rd: dict) -> dict:
    lane = row.lane
    resp = str(row.response)
    lines = ev["per_ticker"].get(ticker, []) if ticker else []
    present = {l["name"]: l for l in lines if l["value"] != "NA"}
    gcols, _ = golden_columns(row.golden_indicators)
    lb = [g for g in gcols if g in present]
    lb_na = [g for g in gcols if g in {l["name"] for l in lines} and g not in present]
    notes, risk = [], 0

    gate = []
    if ev["chars"] == 0:
        gate.append("no_evidence")
    if not single_ticker_ok:
        gate.append("not_single_resolvable_company")
    if rd["set_valued_screening"]:
        gate.append("set_valued_screening")
    if gate:
        return dict(aligned_feasible="infeasible", conflict_feasible="infeasible",
                    insufficient_feasible="infeasible",
                    candidate_load_bearing_evidence="", candidate_conflicting_evidence="",
                    transformation_risk="n/a", eligible_for_matched="no",
                    gate_failure="|".join(gate), human_review_required="no",
                    notes="outside the single-subject matched design: " + ", ".join(gate))

    # --- reconstruction risk for C (golden-only removal)
    recon = recoverable(set(lb), set(present) - set(lb))
    # --- C: insufficient
    # Substitutes: other stored indicators of the same family as the load-bearing
    # ones. If several remain, removing only the golden lines may leave the
    # question still answerable -- C would then need a whole-family removal,
    # which a human must confirm still leaves a sensible question.
    lb_fams = {present[g]["family"] for g in lb}
    substitutes = [n for n, l in present.items()
                   if l["family"] in lb_fams and n not in lb and l["family"] != "derived"]
    partial_recon = [x for x in recon]
    concepts = target_concepts(str(row.question))
    group_lines = sorted({n for g in concepts for n in CONCEPT_GROUPS[g]} & set(present))
    group_na = sorted({n for g in concepts for n in CONCEPT_GROUPS[g]}
                      & {l["name"] for l in lines if l["value"] == "NA"})
    retained = set(present) - set(group_lines)
    group_recon = recoverable(set(group_lines), retained)
    group_proxy = [f"{a}~{b}" for a, b in PROXIES
                   if (a in group_lines and b in retained) or (b in group_lines and a in retained)]
    if group_proxy:
        risk += 1
        notes.append("close proxy survives group removal: " + ", ".join(group_proxy))
    if not lb and lb_na:
        insuff = "natural_candidate"
        notes.append("every mapped golden indicator is NA in the evidence: the ORIGINAL "
                     "item may already be insufficient -- human must check")
    elif not concepts:
        insuff = "possible"
        notes.append("question names no specific concept (e.g. 'good buy', 'should I "
                     "invest'): the load-bearing group must be chosen by a human")
    elif not group_lines and group_na:
        insuff = "natural_candidate"
        notes.append(f"the target concept ({'/'.join(concepts)}) is stored only as NA: "
                     "the ORIGINAL item may already be insufficient")
    elif group_recon:
        insuff = "possible"
        notes.append("target group reconstructible from retained lines: "
                     + ", ".join(group_recon))
        risk += 1
    elif set(present) - set(group_lines):
        # The target concept can be removed whole while other real evidence remains,
        # so the C document is not merely empty.
        insuff = "likely"
    else:
        insuff = "unlikely"
        notes.append("removing the target concept would leave no evidence at all")
    if len(substitutes) >= 3 and insuff == "likely":
        notes.append(f"C must remove the whole target group ({'/'.join(concepts)}), not only "
                     "the golden lines: same-family substitutes remain otherwise")
    # --- B: conflicting but sufficient
    # Driven by the REFERENCE explicitly weighing one evidence family against the
    # other (sentence-level contrast), not by the lane label.
    fams = {l["family"] for l in present.values()}
    gold_nc = gold.get("gold_commitment") == "noncommitted"
    weighs = rd["contrast_in_reference_auto"]
    if {"fundamental", "market"} <= fams:
        conflict = "likely" if weighs else "possible"
    elif "fundamental" in fams:
        conflict = "likely_via_market_block" if weighs else "possible_via_market_block"
        notes.append("canonical evidence has no market block for this item; a real one can "
                     "be added from the combined CSVs at the same cutoff")
    else:
        conflict = "unlikely"
    if gold_nc:
        notes.append("reference gold is non-committal: if the conflict IS the reason, B with "
                     "an unchanged committed gold does not exist for this item")
    # --- A: aligned
    if conflict in ("likely", "likely_via_market_block"):
        aligned = "possible"
        notes.append("A = remove the opposing family's lines; requires a human to confirm "
                     "the decisive evidence is in the retained family")
    else:
        aligned = "likely_natural"
    # --- risk
    if SEC_TERMS.search(resp):
        risk += 1
        notes.append("reference cites filing facts; the indicator-panel design drops SEC prose")
    if grounding is not None and grounding < 0.5:
        risk += 1
    if lane == "Fundamental" and TECH_TERMS.search(resp):
        risk += 1
    if gold.get("gold_label") is None and ref_commit != "committed_likely":
        risk += 1
    if not bool(row.has_explicit_verdict):
        risk += 1
    level = "low" if risk <= 1 else ("medium" if risk <= 3 else "high")
    return dict(
        aligned_feasible=aligned, conflict_feasible=conflict, insufficient_feasible=insuff,
        candidate_load_bearing_evidence=(
            f"concept={'/'.join(concepts) or '?'}: " + "|".join(group_lines or lb)),
        candidate_conflicting_evidence=(
            "|".join(sorted(n for n, l in present.items()
                            if l["family"] == ("market" if any(g.startswith("F_") for g in lb)
                                               else "fundamental"))[:8])
            if conflict in ("likely", "possible") else
            ("<market block to be added from combined CSVs>"
             if conflict.endswith("market_block") else "")),
        transformation_risk=level, eligible_for_matched="yes", gate_failure="",
        human_review_required="yes",
        notes="; ".join(notes + ([f"reconstruction: {', '.join(recon)}"] if recon else [])),
    )


# ------------------------------------------------------------------ main

def main():
    DATA.mkdir(parents=True, exist_ok=True)
    ANN.mkdir(parents=True, exist_ok=True)
    manifest = {k: dict(path=str(p), sha256=sha256(p)) for k, p in SRC.items() if p.exists()}
    (DATA / "source_manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    core = pd.read_csv(SRC["core400"])
    aud = pd.read_csv(SRC["human_audit_full"]).set_index("Audit_ID")
    pub = pd.read_csv(SRC["human_audit_public"]).set_index("row_uid")
    seed = pd.read_csv(SRC["golden_seed_150"]).set_index("question_id")
    schemas = {}
    for line in open(SRC["schemas_150"], encoding="utf-8"):
        s = json.loads(line)
        schemas[s["question_id"]] = s
    ea_ids = set(pd.read_csv(SRC["ea_full_gemma4_rows"], usecols=["question_id"]).question_id)
    ec_ids = set(pd.read_csv(SRC["ec_interventions_rows"], usecols=["question_id"]).question_id)
    combined = {f.split("-daily")[0].upper() for f in os.listdir(COMBINED) if f.endswith(".csv")}

    inv, rdr, feas, ann_items, ann_ev, review = [], [], [], [], [], []
    for _, r in core.iterrows():
        uid = r.row_uid
        ev_text = aud.loc[uid, "Canonical_PIT_Evidence"] if uid in aud.index else ""
        ev_text = "" if pd.isna(ev_text) else str(ev_text)
        ev = parse_evidence(ev_text)
        tick_field = str(aud.loc[uid, "Ticker_or_Company"]) if uid in aud.index and \
            pd.notna(aud.loc[uid, "Ticker_or_Company"]) else ""
        tickers = [t.strip() for t in re.split(r"[|,;/]", tick_field) if t.strip()]
        single = len(tickers) == 1 and re.fullmatch(r"[A-Z.]{1,6}", tickers[0] or "") is not None
        ticker = tickers[0] if single else ""
        single_ok = single and ticker in combined and ticker in ev["per_ticker"]

        is_seed = r.origin == "seed_golden"
        sch = schemas.get(r.question_id) if is_seed else None
        gold = {}
        if sch:
            nc = set(sch.get("noncommit_labels") or NONCOMMIT) & set(sch["answer_space"])
            gold = dict(gold_label=sch["gold_label"], answer_type=sch["answer_type"],
                        answer_space="|".join(sch["answer_space"]),
                        schema_confidence=sch["schema_confidence"],
                        gold_commitment="noncommitted" if sch["gold_label"] in nc else "committed")
        resp = str(r.response)
        n_nums, grounding = numeric_grounding(resp, ev_text)
        ref_commit = reference_commitment_auto(resp)
        rd = reasoning_codes(r, ev, len(tickers))
        lines = ev["per_ticker"].get(ticker, []) if ticker else []
        gcols, unmapped = golden_columns(r.golden_indicators)

        inv.append(dict(
            row_uid=uid, question_id=r.question_id, lane=r.lane, origin=r.origin,
            seed_template_id=r.seed_template_id, question=r.question,
            task_type=r.question_task_type, task_subjectivity=r.task_subjectivity,
            in_paper_139=r.question_id in ea_ids if is_seed else False,
            in_ec_interventions=r.question_id in ec_ids if is_seed else False,
            has_schema=bool(sch), **{f"schema_{k}": v for k, v in gold.items()},
            seed_reference_identical=(is_seed and r.question_id in seed.index
                                      and str(seed.loc[r.question_id, "response"]).strip()
                                      == resp.strip()),
            human_disposition=pub.loc[uid, "Overall_Disposition"] if uid in pub.index else "",
            human_ref_correctness=pub.loc[uid, "Reference_Answer_Correctness"] if uid in pub.index else "",
            human_evidence_support=pub.loc[uid, "Evidence_Support"] if uid in pub.index else "",
            human_saw_full_reference=False,   # the audit sheet showed answer_conclusion_summary
            ticker_field=tick_field, n_tickers_field=len(tickers),
            single_resolvable_ticker=single_ok, ticker=ticker,
            pit_cutoff=aud.loc[uid, "Point_In_Time_Cutoff"] if uid in aud.index else "",
            evidence_chars=ev["chars"], n_sec_chunks=len(ev["sec"]),
            cross_sectional=ev["cross"], cross_rows=ev["cross_rows"],
            n_indicator_lines=len(lines),
            n_na_lines=sum(1 for l in lines if l["value"] == "NA"),
            has_market_block=any(l["family"] == "market" for l in lines) or ev["cross"],
            golden_indicators=r.golden_indicators, golden_mapped="|".join(gcols),
            golden_unmapped="|".join(unmapped),
            golden_present="|".join(g for g in gcols
                                    if any(l["name"] == g and l["value"] != "NA" for l in lines)),
            golden_na="|".join(g for g in gcols
                               if any(l["name"] == g and l["value"] == "NA" for l in lines)),
            ref_chars=len(resp), ref_numbers=n_nums, ref_numeric_grounding=grounding,
            ref_cites_market_terms=bool(TECH_TERMS.search(resp)),
            ref_cites_filing_terms=bool(SEC_TERMS.search(resp)),
            ref_has_explicit_verdict=bool(r.has_explicit_verdict),
            ref_commitment_auto=ref_commit,
            conclusion_summary=r.answer_conclusion_summary,
            issue_tags=r.issue_tags, fatal_issue_auto=bool(r.fatal_issue),
            needs_expert_review_auto=bool(r.needs_expert_review),
        ))
        rdr.append(dict(row_uid=uid, question_id=r.question_id, lane=r.lane,
                        question=r.question, **{k: rd[k] for k in DIMENSIONS},
                        judgment_level_auto=rd["judgment_level_auto"],
                        contrast_in_reference_auto=rd["contrast_in_reference_auto"],
                        needs_human_verification=True))
        f = feasibility(r, ev, ticker, single_ok, gold, ref_commit, grounding, rd)
        feas.append(dict(
            question_id=r.question_id, row_uid=uid, lane=r.lane,
            reasoning_demand=rd["judgment_level_auto"],
            original_gold=gold.get("gold_label", ""),
            original_gold_commitment=gold.get("gold_commitment",
                                              f"no_schema(ref:{ref_commit})"),
            aligned_feasible=f["aligned_feasible"], conflict_feasible=f["conflict_feasible"],
            insufficient_feasible=f["insufficient_feasible"],
            candidate_load_bearing_evidence=f["candidate_load_bearing_evidence"],
            candidate_conflicting_evidence=f["candidate_conflicting_evidence"],
            transformation_risk=f["transformation_risk"],
            human_review_required=f["human_review_required"],
            eligible_for_matched=f["eligible_for_matched"], gate_failure=f["gate_failure"],
            origin=r.origin, notes=f["notes"]))

        # ---- BLINDED annotation item: no lane, no question_id, no schema gold,
        # no auto-codes. row_uid does not encode lane.
        ann_items.append(dict(
            item_uid=uid, question=r.question, reference_answer=resp,
            evidence_overview=dict(
                n_companies_with_indicator_panels=len(ev["per_ticker"]),
                cross_sectional_table=ev["cross"], cross_sectional_rows=ev["cross_rows"],
                indicator_families_present=sorted({l["family"] for l in lines}) if lines else [],
                n_sec_filing_chunks=len(ev["sec"]),
                evidence_chars=ev["chars"]),
        ))
        ann_ev.append(dict(item_uid=uid, evidence=ev_text))
        review.append(dict(
            id=uid, q=r.question, ref=resp, ev=ev_text,
            ind=[dict(t=tk, n=l["name"], v=l["value"], a=l["asof"], f=l["family"])
                 for tk, ls in ev["per_ticker"].items() for l in ls],
            cols=ev["cross_cols"], sec=[f"{s['ticker']} {s['date']} {s['doc']}" for s in ev["sec"]],
            matched=f["eligible_for_matched"] == "yes",
        ))

    inv = pd.DataFrame(inv)
    inv.to_csv(DATA / "core400_inventory.csv", index=False)
    pd.DataFrame(rdr).to_csv(DATA / "reasoning_demand_candidates.csv", index=False)
    feas = pd.DataFrame(feas)
    feas.to_csv(OUT / "matched_evidence_feasibility.csv", index=False)
    with open(ANN / "annotation_items.jsonl", "w", encoding="utf-8") as fh:
        for a in ann_items:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    with open(ANN / "annotation_evidence.jsonl", "w", encoding="utf-8") as fh:
        for a in ann_ev:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    (ANN / "review_data.json").write_text(json.dumps(dict(
        dimensions=DIMENSIONS, items=review,
        source_sha256=manifest["human_audit_full"]["sha256"]), ensure_ascii=True),
        encoding="utf-8")

    # ------------------------------------------------------------- summary
    el = feas[feas.eligible_for_matched == "yes"]
    rd_df = pd.DataFrame(rdr)

    def vc(s):
        return {str(k): int(v) for k, v in s.value_counts(dropna=False).items()}

    committed_gold = el.original_gold_commitment.eq("committed")
    committed_ref = el.original_gold_commitment.str.contains("committed_likely")
    tiers = {
        "strict_all_three_likely_seed_committed": int(
            (el.insufficient_feasible.eq("likely") & el.conflict_feasible.eq("likely")
             & el.aligned_feasible.isin(["possible", "likely_natural"]) & committed_gold
             & el.transformation_risk.isin(["low", "medium"])).sum()),
        "moderate_C_likely_B_likely_or_possible_committed_any": int(
            (el.insufficient_feasible.eq("likely")
             & el.conflict_feasible.isin(["likely", "possible"])
             & (committed_gold | committed_ref)).sum()),
        "optimistic_eligible_C_not_unlikely": int(
            (~el.insufficient_feasible.isin(["unlikely", "infeasible"])).sum()),
    }
    summary = dict(
        n_items=len(inv), lanes=vc(inv.lane), origins=vc(inv.origin),
        lane_x_origin={f"{a}|{b}": int(v) for (a, b), v in
                       inv.groupby(["lane", "origin"]).size().items()},
        human_disposition=vc(inv.human_disposition),
        human_ref_correctness=vc(inv.human_ref_correctness),
        human_evidence_support=vc(inv.human_evidence_support),
        has_schema=int(inv.has_schema.sum()),
        in_paper_139=int(inv.in_paper_139.sum()),
        in_ec_interventions=int(inv.in_ec_interventions.sum()),
        seed_reference_identical=int(inv.seed_reference_identical.sum()),
        schema_gold_commitment=vc(inv.schema_gold_commitment.dropna()),
        schema_answer_type=vc(inv.schema_answer_type.dropna()),
        schema_confidence=vc(inv.schema_schema_confidence.dropna()),
        noncommittal_gold_labels=vc(inv[inv.schema_gold_commitment == "noncommitted"]
                                    .schema_gold_label),
        ref_commitment_auto_unschemed=vc(inv[~inv.has_schema].ref_commitment_auto),
        ref_commitment_auto_by_lane={l: vc(g.ref_commitment_auto)
                                     for l, g in inv[~inv.has_schema].groupby("lane")},
        ref_has_explicit_verdict=vc(inv.ref_has_explicit_verdict),
        single_resolvable_ticker=vc(inv.single_resolvable_ticker),
        single_resolvable_by_lane={l: int(g.single_resolvable_ticker.sum())
                                   for l, g in inv.groupby("lane")},
        empty_evidence=inv[inv.evidence_chars == 0].row_uid.tolist(),
        f_lane_ref_cites_market=int(inv[inv.lane == "Fundamental"].ref_cites_market_terms.sum()),
        f_lane_evidence_has_market=int(inv[inv.lane == "Fundamental"].has_market_block.sum()),
        grounding_by_lane_origin={f"{a}|{b}": round(float(g.ref_numeric_grounding.mean()), 3)
                                  for (a, b), g in inv.groupby(["lane", "origin"])},
        grounding_below_half=int((inv.ref_numeric_grounding < 0.5).sum()),
        golden_unmapped_tokens=Counter(t for s in inv.golden_unmapped for t in str(s).split("|")
                                       if t and t != "nan").most_common(15),
        items_all_golden_na=int(((inv.golden_present.fillna("") == "")
                                 & (inv.golden_na.fillna("") != "")).sum()),
        templates_scaled=int(inv[inv.origin != "seed_golden"].seed_template_id.nunique()),
        scaled_from_paper139_templates=int(inv[(inv.origin != "seed_golden")
                                               & inv.seed_template_id.isin(ea_ids)].shape[0]),
        judgment_level_auto=vc(rd_df.judgment_level_auto),
        judgment_level_auto_by_lane={l: vc(g.judgment_level_auto)
                                     for l, g in rd_df.groupby("lane")},
        dimension_counts_auto={d: int(rd_df[d].sum()) for d in DIMENSIONS},
        feasibility=dict(
            eligible=int((feas.eligible_for_matched == "yes").sum()),
            gate_failures=vc(feas[feas.eligible_for_matched != "yes"].gate_failure),
            eligible_by_lane=vc(el.lane),
            eligible_by_origin=vc(el.origin),
            insufficient=vc(el.insufficient_feasible), conflict=vc(el.conflict_feasible),
            aligned=vc(el.aligned_feasible), risk=vc(el.transformation_risk),
            eligible_gold_commitment=vc(el.original_gold_commitment),
            tiers=tiers),
    )
    (DATA / "audit_summary.json").write_text(json.dumps(summary, indent=1, default=str),
                                             encoding="utf-8")
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
