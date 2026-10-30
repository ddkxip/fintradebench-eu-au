"""Per-question behaviour history across the existing 139-question runs.

Read-only over results/. For each model and round, classifies the system's
modal prediction against the schema gold into the error taxonomy used in
NONCOMMIT_ERROR_DECOMPOSITION_FINDINGS.md. Rows built from an empty evidence
pack (the 2026-08 coverage bug) are dropped; for gemma4 and qwen3 the
evfix_<model> re-runs replace them.

Output: pilot10/item_history.csv (one row per question).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from src.schema import load_schemas  # noqa: E402

RUNS = {  # short name -> (run dir, evfix dir or None)
    "gemma4": ("ea_full_gemma4", "evfix_gemma4"),
    "qwen3_8b": ("ea_full_qwen3", "evfix_qwen3"),
    "qwen36_27b": ("ea_full_hf_qwen36_27b_fp8", None),
    "gemma4_31b": ("ea_full_hf_gemma_4_31B_it", None),
    "gemini_flash": ("gemini_full139", None),
}


def outcome(pred: str, gold: str, noncommit: set[str]) -> str:
    if not isinstance(pred, str) or not pred:
        return "missing"
    if pred == gold:
        return "correct"
    g_nc, p_nc = gold in noncommit, pred in noncommit
    if not g_nc and p_nc:
        return "hedge_collision"
    if not g_nc and not p_nc:
        return "wrong_direction"
    if g_nc and not p_nc:
        return "overcommitment"
    return "wrong_noncommit_type"


def load_run(run: str, evfix: str | None) -> pd.DataFrame:
    df = pd.read_csv(REPO / "results" / run / "rows.csv")
    if evfix:
        fx = pd.read_csv(REPO / "results" / evfix / "rows.csv")
        df = pd.concat([df[~df.question_id.isin(fx.question_id)], fx])
    empty = df["tickers"].isna() | (df["tickers"].astype(str).str.strip() == "")
    return df[~empty]


def main() -> None:
    schemas = load_schemas()
    recs = {qid: {"question_id": qid} for qid in schemas}
    for name, (run, evfix) in RUNS.items():
        df = load_run(run, evfix)
        for _, r in df.iterrows():
            s = schemas.get(r.question_id)
            if s is None:
                continue
            o = outcome(r.predicted, s.gold_label, s.noncommit_set)
            rec = recs[r.question_id]
            rec[f"{name}_r{int(r['round'])}"] = o
            rec[f"{name}_r{int(r['round'])}_pred"] = r.predicted
            rec[f"{name}_r{int(r['round'])}_pnc"] = round(float(r.p_noncommit), 3) \
                if pd.notna(r.p_noncommit) else None
            rec[f"{name}_r{int(r['round'])}_tu"] = round(float(r.tu), 3) \
                if pd.notna(r.tu) else None
    out = pd.DataFrame(recs.values())
    r1 = [f"{m}_r1" for m in RUNS]
    r0 = [f"{m}_r0" for m in RUNS]
    out["n_models"] = out[r1].notna().sum(axis=1)
    for cell in ("correct", "hedge_collision", "wrong_direction", "overcommitment"):
        out[f"n_{cell}_r1"] = (out[r1] == cell).sum(axis=1)
    out["n_lost"] = sum(((out[a] == "correct") & (out[b] != "correct")).astype(int)
                        for a, b in zip(r0, r1))
    out["n_rescued"] = sum(((out[a] != "correct") & (out[b] == "correct")).astype(int)
                           for a, b in zip(r0, r1))
    out["n_zero_tu_errors_r1"] = sum(
        ((out[f"{m}_r1"].isin(["hedge_collision", "wrong_direction", "overcommitment",
                                "wrong_noncommit_type"]))
         & (out[f"{m}_r1_tu"] == 0)).astype(int) for m in RUNS)
    dest = Path(__file__).with_name("item_history.csv")
    out.to_csv(dest, index=False)
    print(f"wrote {dest} ({len(out)} questions)")


if __name__ == "__main__":
    main()
