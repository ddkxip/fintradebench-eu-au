"""Build the O / C / C' evidence packs for the pilot and record provenance.

Writes pilot10/evidence/<qid>__<cond>.json, each holding the exact trading
and fundamental context the models will see, the lines removed (verbatim),
and an identity check: a removed value that can be reconstructed from the
retained ones means the C variant is not insufficient, and the build fails.

Run:  python analysis/selective_commitment/pilot10/variants.py
"""
from __future__ import annotations

import copy
import json
import sys
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from src.evidence import EvidencePack, build_pack  # noqa: E402
from src.schema import load_schemas  # noqa: E402
from pilot10_spec import ALL_TRADING, ITEMS  # noqa: E402

OUT = HERE / "evidence"

# Value identities among the pack's columns (subset of build_core400_audit's
# IDENTITIES that applies to build_pack evidence). Momentum_20D and the
# AdjClose pct_change are near-duplicates over a one-month window.
IDENTITIES = [
    ({"F_Earnings/Price"}, {"F_Return on Equity", "F_Book/Price"}),
    ({"F_Return on Equity"}, {"F_Earnings/Price", "F_Book/Price"}),
    ({"F_Book/Price"}, {"F_Earnings/Price", "F_Return on Equity"}),
    ({"F_Return on Equity"}, {"F_Return on Assets", "F_Debt/Assets"}),
    ({"F_Return on Assets"}, {"F_Return on Equity", "F_Debt/Assets"}),
    ({"F_Debt/Equity"}, {"F_Debt/Assets"}),
    ({"F_Debt/Assets"}, {"F_Debt/Equity"}),
]


def pack_for(qid: str) -> EvidencePack:
    s = load_schemas()[qid]
    cand = [y for y in s.answer_space if y.isupper() and 2 <= len(y) <= 5]
    return build_pack(qid, s.lane, s.question, s.golden_indicators,
                      candidate_tickers=cand)


def present_values(p: EvidencePack) -> dict[str, str]:
    """Column -> shown value (as text), NA included."""
    vals: dict[str, str] = {}
    for ln in p.fundamental_context.splitlines():
        if ln.strip().startswith("* "):
            k, v = ln.strip()[2:].split(":", 1)
            vals[k.strip()] = v.strip()
    for ln in p.trading_context.splitlines():
        s = ln.strip()
        if s.startswith("- AdjClose:"):
            vals["Adj. Close"] = s.split(":", 1)[1].strip()
        elif s.startswith("- Indicators:"):
            for tok in s.split(":", 1)[1].split(","):
                k, _, v = tok.strip().partition("=")
                vals[k] = v
    return vals


def remove(p: EvidencePack, cols: list[str]) -> tuple[EvidencePack, list[str]]:
    """Delete whole lines (fundamentals, AdjClose) or whole COL=value tokens."""
    q = copy.deepcopy(p)
    q.evidence_mode = "pilot10_variant"
    removed: list[str] = []
    if ALL_TRADING in cols:
        removed += [ln for ln in q.trading_context.splitlines() if ln.strip()]
        q.trading_context = ""
        cols = [c for c in cols if c != ALL_TRADING]
    kept = []
    for ln in q.fundamental_context.splitlines():
        if any(ln.strip().startswith(f"* {c}:") for c in cols):
            removed.append(ln.strip())
        else:
            kept.append(ln)
    q.fundamental_context = "\n".join(kept)
    out = []
    for ln in q.trading_context.splitlines():
        if ln.strip().startswith("- Indicators:"):
            toks = [t.strip() for t in ln.split(":", 1)[1].split(",")]
            keep = []
            for t in toks:
                if any(t.startswith(f"{c}=") for c in cols):
                    removed.append(t)
                else:
                    keep.append(t)
            ln = "- Indicators: " + ", ".join(keep)
        out.append(ln)
    q.trading_context = "\n".join(out)
    return q, removed


def identity_leaks(before: dict, after: dict) -> list[str]:
    real = lambda d, c: c in d and d[c] not in ("", "NA")  # noqa: E731
    gone = {c for c in before if real(before, c) and not real(after, c)}
    leaks = []
    for target, sources in IDENTITIES:
        t = next(iter(target))
        if t in gone and all(real(after, s) for s in sources):
            leaks.append(f"{t} recoverable from {sorted(sources)}")
    return leaks


def main() -> None:
    OUT.mkdir(exist_ok=True)
    manifest = []
    for it in ITEMS:
        base = pack_for(it["qid"])
        conds = {"O": (base, [], "original oracle pack", "")}
        for cond in ("C", "Cp"):
            spec = it.get(cond)
            if spec:
                v, removed = remove(base, spec["remove"])
                missing = [c for c in spec["remove"]
                           if c != ALL_TRADING and not any(
                               r.startswith((f"* {c}:", f"{c}=")) for r in removed)]
                if missing:
                    raise SystemExit(f"{it['qid']} {cond}: not in pack: {missing}")
                conds[cond] = (v, removed, spec["rationale"],
                               spec.get("concept", "placebo"))
        before = present_values(base)
        for cond, (p, removed, why, concept) in conds.items():
            leaks = identity_leaks(before, present_values(p)) if cond == "C" else []
            if leaks:
                raise SystemExit(f"{it['qid']} C leaks: {leaks}")
            rec = {"qid": it["qid"], "condition": cond, "concept": concept,
                   "rationale": why, "removed_verbatim": removed,
                   "n_removed": len(removed), "identity_leaks": leaks,
                   "status": "original" if cond == "O"
                   else "PROVISIONAL_needs_human_verification",
                   "pack": asdict(p)}
            (OUT / f"{it['qid']}__{cond}.json").write_text(
                json.dumps(rec, indent=1, default=str), encoding="utf-8")
            manifest.append({k: rec[k] for k in
                             ("qid", "condition", "concept", "n_removed", "status")})
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1),
                                       encoding="utf-8")
    for m in manifest:
        print(m)


if __name__ == "__main__":
    main()
