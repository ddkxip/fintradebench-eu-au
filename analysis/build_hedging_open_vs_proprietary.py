"""Questions where hedging was observed on the FinTradeBench headline set,
split into hedging by open-weights models vs proprietary models.

Reanalysis only; no model calls; nothing overwritten.
Outputs (repo root, beside gold_commitment_master_comparison.xlsx):
    hedging_open_vs_proprietary.xlsx
    hedging_open_vs_proprietary.csv   (full 139-question matrix)

Definitions are identical to the paper's error taxonomy
(analysis/noncommit_error_decomposition_allmodels.py):
  hedged            final-round (round 1) predicted label is in the question's
                    schema.noncommit_set (mixed / conditional /
                    insufficient_data / none_clear, intersected with the
                    question's answer space)
  hedge collision   hedged AND the gold label is committed (a strict error)
  correct non-commitment
                    hedged AND the gold label is itself non-committal

Scope follows EVIDENCE_COVERAGE_BUG.md (final reporting position):
  headline_122  bug-free for every model. Main sheets use only these.
  rerun_17      evidence packs were empty before the 2026-08 alias fix.
                gemma4 / qwen3:8b use the evfix re-run; the two vLLM-hosted
                models could not be re-run, so they are INVALID here; Gemini
                ran after the fix and is valid. Supplement sheet only.
  F23/F45/F49/FT19  empty evidence BY DESIGN for every model (no entity named
                / no data file). Symmetric across models; kept in the
                headline set and flagged.

Matched comparison (GEMINI_FULL139_KEY_FINDINGS.md): open-weights models ran
with think=False and Gemini 3 Flash with thinkingBudget=0, so the split uses
those five models. Gemini 3.1 Pro ran with extended thinking on 16 questions;
the repo labels it unmatched and never pools it, so it is shown in its own
column and excluded from the split flags.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from src.schema import load_schemas  # noqa: E402

RES = REPO / "results"
OUT_XLSX = REPO / "hedging_open_vs_proprietary.xlsx"
OUT_CSV = REPO / "hedging_open_vs_proprietary.csv"
GOLD_CSV = Path(r"C:\Users\ddkxi\PycharmProjects\Contrastive learning"
                r"\NASDAQ processed data\Final_benchmark\final_dataset_release"
                r"\FinTradeBench_Golden_Seed_150.csv")

schemas = load_schemas()
ELIG = sorted((s for s in schemas.values() if s.headline_eligible),
              key=lambda s: (["F", "T", "FT"].index(s.lane),
                             int("".join(c for c in s.question_id if c.isdigit()))))

EVFIX_17 = {"F14", "F17", "F26", "F28", "F38", "F46", "FT13", "FT15", "FT16",
            "FT18", "FT21", "FT23", "FT24", "FT42", "FT43", "FT50", "FT9"}
EMPTY_BY_DESIGN = {"F23": "no entity named (sector question)",
                   "F45": "no entity named (category question)",
                   "F49": "no entity named (category question)",
                   "FT19": "Moderna has no data file; gold is insufficient_data"}

# group, key, display label, run, evfix-run, hosted-externally (no re-run)
MODELS = [
    ("open", "gemma4", "Gemma 4 (gemma4:latest)", "ea_full_gemma4", "evfix_gemma4", False),
    ("open", "qwen3_8b", "Qwen3-8B", "ea_full_qwen3", "evfix_qwen3", False),
    ("open", "qwen3.6_27b", "Qwen3.6-27B (FP8)", "ea_full_hf_qwen36_27b_fp8", None, True),
    ("open", "gemma4_31b", "Gemma-4-31B-it", "ea_full_hf_gemma_4_31B_it", None, True),
    ("proprietary", "gemini3_flash", "Gemini 3 Flash (preview)", "gemini_full139", None, False),
]
UNMATCHED = ("proprietary", "gemini3.1_pro",
             "Gemini 3.1 Pro (preview) — unmatched, 16q, extended thinking",
             "gemini_subset16")
OPEN = [m for m in MODELS if m[0] == "open"]
PROP = [m for m in MODELS if m[0] == "proprietary"]

# Paper's 122-subset table (EVIDENCE_COVERAGE_BUG.md): acc, hedge-collision
# share of errors. The build must reproduce these before writing anything.
PAPER_122 = {"gemma4": (0.320, 0.663), "qwen3_8b": (0.418, 0.493),
             "qwen3.6_27b": (0.492, 0.484), "gemma4_31b": (0.500, 0.443)}


def round1(run: str) -> dict[str, dict]:
    with open(RES / run / "rows.csv", newline="", encoding="utf-8") as f:
        return {r["question_id"]: r for r in csv.DictReader(f) if r["round"] == "1"}


def question_text() -> dict[str, str]:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(GOLD_CSV, newline="", encoding=enc) as f:
                return {r["question_id"]: r["question"] for r in csv.DictReader(f)}
        except UnicodeDecodeError:
            continue
    return {}


QTEXT = question_text()

# per (model key, qid) -> (status, answer)
cell: dict[tuple[str, str], tuple[str, str]] = {}
for grp, key, _lbl, run, fix, external in MODELS:
    base = round1(run)
    fixed = round1(fix) if fix else {}
    for s in ELIG:
        q = s.question_id
        if q in EVFIX_17 and external:
            cell[(key, q)] = ("invalid", "INVALID (empty evidence; not re-run)")
        elif q in EVFIX_17 and fix:
            cell[(key, q)] = ("ok", fixed[q]["predicted"])
        else:
            cell[(key, q)] = ("ok", base[q]["predicted"])
pro = round1(UNMATCHED[3])
for s in ELIG:
    q = s.question_id
    cell[(UNMATCHED[1], q)] = ("ok", pro[q]["predicted"]) if q in pro else ("not_run", "")


def is_hedged(key: str, q: str) -> bool | None:
    st, ans = cell[(key, q)]
    if st != "ok":
        return None
    return ans in schemas[q].noncommit_set


def gold_noncommittal(q: str) -> bool:
    return schemas[q].gold_label in schemas[q].noncommit_set


# ── validation against the paper before writing anything ──────────────
problems = []
for _grp, key, *_ in OPEN:
    qs = [s.question_id for s in ELIG if s.question_id not in EVFIX_17]
    assert len(qs) == 122, len(qs)
    correct = sum(cell[(key, q)][1] == schemas[q].gold_label for q in qs)
    errs = [q for q in qs if cell[(key, q)][1] != schemas[q].gold_label]
    hc = sum(1 for q in errs if is_hedged(key, q) and not gold_noncommittal(q))
    acc, hc_share = correct / 122, hc / len(errs)
    want_acc, want_hc = PAPER_122[key]
    ok = abs(acc - want_acc) < 0.0015 and abs(hc_share - want_hc) < 0.0015
    print(f"[validate] {key:12s} acc {acc:.3f} (paper {want_acc:.3f})  "
          f"HC-share {hc_share:.3f} (paper {want_hc:.3f})  {'OK' if ok else 'MISMATCH'}")
    if not ok:
        problems.append(key)
if problems:
    raise SystemExit(f"Validation failed for {problems}; not writing outputs.")

# Every empty-evidence observation must be accounted for by the documented scope.
for grp, key, _l, run, _f, _e in MODELS:
    rows = round1(run)
    for s in ELIG:
        q = s.question_id
        if (cell[(key, q)][0] == "ok" and q not in EVFIX_17
                and not rows[q]["tickers"].strip()):
            assert q in EMPTY_BY_DESIGN, f"unexpected empty evidence: {key} {q}"


# ── per-question records ───────────────────────────────────────────────
def describe(models, q):
    parts = []
    for _g, key, *_ in models:
        if is_hedged(key, q):
            parts.append(f"{key}: {cell[(key, q)][1]}")
    return "; ".join(parts)


records = []
for s in ELIG:
    q = s.question_id
    open_valid = [m for m in OPEN if cell[(m[1], q)][0] == "ok"]
    open_h = [m for m in open_valid if is_hedged(m[1], q)]
    prop_valid = [m for m in PROP if cell[(m[1], q)][0] == "ok"]
    prop_h = [m for m in prop_valid if is_hedged(m[1], q)]
    if open_h and prop_h:
        cat = "Both"
    elif open_h:
        cat = "Open-source only"
    elif prop_h:
        cat = "Proprietary only"
    else:
        cat = "Neither"
    gnc = gold_noncommittal(q)
    rec = {
        "question_id": q,
        "lane": s.lane,
        "scope": "rerun_17" if q in EVFIX_17 else "headline_122",
        "question": QTEXT.get(q, s.question),
        "gold_label": s.gold_label,
        "gold_type": "non-committal" if gnc else "committed",
        "gold_summary": s.canonical_claim,
        "split_category": cat,
        "hedge_meaning": ("" if cat == "Neither" else
                          "correct non-commitment (gold is non-committal)" if gnc
                          else "hedge collision (gold commits; hedging is an error)"),
        "open_hedged_n": len(open_h),
        "open_valid_n": len(open_valid),
        "open_hedged_by": describe(open_valid, q),
        "proprietary_hedged_n": len(prop_h),
        "proprietary_valid_n": len(prop_valid),
        "proprietary_hedged_by": describe(prop_valid, q),
    }
    for _g, key, *_ in MODELS:
        rec[f"{key}_answer"] = cell[(key, q)][1]
        h = is_hedged(key, q)
        rec[f"{key}_hedged"] = "" if h is None else ("Y" if h else "N")
    pst, pans = cell[(UNMATCHED[1], q)]
    rec["gemini3.1_pro_answer"] = pans if pst == "ok" else "not run"
    ph = is_hedged(UNMATCHED[1], q)
    rec["gemini3.1_pro_hedged"] = "" if ph is None else ("Y" if ph else "N")
    rec["evidence_note"] = (
        EMPTY_BY_DESIGN.get(q, "") if q not in EVFIX_17 else
        "evidence was empty before the 2026-08 fix; gemma4/qwen3 use the "
        "re-run, vLLM models invalid, Gemini valid")
    records.append(rec)

full = pd.DataFrame(records)
head = full[full.scope == "headline_122"].reset_index(drop=True)
supp = full[full.scope == "rerun_17"].reset_index(drop=True)

# ── summary tables ─────────────────────────────────────────────────────
summ_rows = []
for grp, key, lbl, *_ in MODELS + [UNMATCHED + (None, False)]:
    scope = ([s.question_id for s in ELIG if s.question_id not in EVFIX_17]
             if key != UNMATCHED[1] else [q for q in pro])
    qs = [q for q in scope if cell[(key, q)][0] == "ok"]
    hed = [q for q in qs if is_hedged(key, q)]
    coll = [q for q in hed if not gold_noncommittal(q)]
    errs = [q for q in qs if cell[(key, q)][1] != schemas[q].gold_label]
    summ_rows.append({
        "group": "open-weights" if grp == "open" else "proprietary",
        "model": lbl,
        "questions": len(qs),
        "hedged": len(hed),
        "hedge_rate": round(len(hed) / len(qs), 3),
        "hedge_collisions": len(coll),
        "correct_non_commitments": len(hed) - len(coll),
        "accuracy": round(sum(cell[(key, q)][1] == schemas[q].gold_label
                              for q in qs) / len(qs), 3),
        "hedge_collision_share_of_errors": (round(len(coll) / len(errs), 3)
                                            if errs else None),
        "matched_comparison": "no (extended thinking; 16q)" if key == UNMATCHED[1] else "yes",
    })
summary = pd.DataFrame(summ_rows)

cat_counts = (head.split_category.value_counts()
              .reindex(["Both", "Open-source only", "Proprietary only", "Neither"])
              .fillna(0).astype(int))
by_lane = (head.groupby(["lane", "split_category"]).size().unstack(fill_value=0)
           .reindex(index=["F", "T", "FT"],
                    columns=["Both", "Open-source only", "Proprietary only", "Neither"],
                    fill_value=0))

open_sheet = head[head.open_hedged_n > 0].copy()
prop_sheet = head[head.proprietary_hedged_n > 0].copy()
pro_hedged_flash_not = head[(head["gemini3.1_pro_hedged"] == "Y")
                            & (head["gemini3_flash_hedged"] == "N")].question_id.tolist()

ANS_COLS = [f"{m[1]}_answer" for m in MODELS] + ["gemini3.1_pro_answer"]
OPEN_COLS = (["question_id", "lane", "question", "gold_label", "gold_type",
              "hedge_meaning", "open_hedged_n", "open_valid_n", "open_hedged_by"]
             + [f"{m[1]}_answer" for m in OPEN]
             + ["gemini3_flash_answer", "split_category", "evidence_note",
                "gold_summary"])
PROP_COLS = (["question_id", "lane", "question", "gold_label", "gold_type",
              "hedge_meaning", "proprietary_hedged_by", "gemini3_flash_answer",
              "gemini3.1_pro_answer", "open_hedged_n", "open_hedged_by"]
             + [f"{m[1]}_answer" for m in OPEN]
             + ["split_category", "evidence_note", "gold_summary"])
ALL_COLS = (["question_id", "lane", "scope", "question", "gold_label", "gold_type",
             "split_category", "hedge_meaning", "open_hedged_n", "open_valid_n",
             "proprietary_hedged_n", "proprietary_valid_n"]
            + [c for m in MODELS for c in (f"{m[1]}_answer", f"{m[1]}_hedged")]
            + ["gemini3.1_pro_answer", "gemini3.1_pro_hedged",
               "open_hedged_by", "proprietary_hedged_by", "evidence_note",
               "gold_summary"])

readme = [
    ["Hedging on FinTradeBench — open-weights vs proprietary models"],
    [""],
    ["What this is", "Every headline question on which at least one model gave a "
     "non-committal final answer, divided by model group."],
    ["Hedged", "The model's final-round (post-debate) answer is a non-committal "
     "label: mixed, conditional, insufficient_data or none_clear (only the "
     "labels in that question's answer space)."],
    ["Hedge collision", "Hedged on a question whose gold answer commits. This is "
     "an error. Red cells."],
    ["Correct non-commitment", "Hedged on a question whose gold answer is itself "
     "non-committal. Not an error. Green cells."],
    ["Scope", f"Main sheets: the {len(head)} headline questions on which every "
     "model had real evidence (the paper's reporting set). The 17 questions "
     "affected by the 2026-08 evidence-pack bug are in a separate supplement."],
    ["Open-weights models", "Gemma 4 (gemma4:latest), Qwen3-8B, Qwen3.6-27B (FP8), "
     "Gemma-4-31B-it — all run without thinking."],
    ["Proprietary model (matched)", "Gemini 3 Flash (preview), run with "
     "thinkingBudget=0 to match the open models."],
    ["Proprietary model (unmatched)", "Gemini 3.1 Pro (preview) ran with extended "
     "thinking on only 16 questions. Shown in its own column; not used for the "
     "split, following the paper's convention."],
    ["Important when comparing", "There are 4 open models and 1 matched "
     "proprietary model. 'At least one model hedged' is easier to reach with 4 "
     "models than with 1, so compare groups by the per-model rates on the "
     "Summary sheet, not by question counts."],
    ["Empty by design", "F23, F45, F49 name no company and FT19 (Moderna) has no "
     "data, so every model saw empty evidence on them. Same for all models."],
    ["Debate setup", "Each answer is the majority over 10 samples (20 for "
     "trading-signal questions) from a fundamentals agent and a trading agent, "
     "after one round of exchange."],
    ["Source", "Built by analysis/build_hedging_open_vs_proprietary.py from "
     "results/*/rows.csv. Definitions match "
     "analysis/noncommit_error_decomposition_allmodels.py, and the build "
     "reproduces the paper's 122-question accuracy and hedge-collision numbers."],
]

HEADER = PatternFill("solid", fgColor="1F4E78")
RED = PatternFill("solid", fgColor="FFC7CE")      # hedge collision
GREEN = PatternFill("solid", fgColor="D9EAD3")    # correct non-commitment
GREY = PatternFill("solid", fgColor="D9D9D9")     # invalid / not run
WIDE = {"question": 60, "gold_summary": 70, "open_hedged_by": 46,
        "proprietary_hedged_by": 40, "evidence_note": 38, "hedge_meaning": 40}


def style(ws, df: pd.DataFrame):
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    for j, h in enumerate(df.columns, start=1):
        c = ws.cell(row=1, column=j)
        c.fill, c.font = HEADER, Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = WIDE.get(
            h, 13 if h.endswith(("_n", "_hedged")) else 17)
    ws.row_dimensions[1].height = 30
    qcol = list(df.columns).index("question_id") + 1 if "question_id" in df else None
    for j, h in enumerate(df.columns, start=1):
        if not h.endswith("_answer"):
            continue
        for i in range(2, len(df) + 2):
            c = ws.cell(row=i, column=j)
            v = str(c.value or "")
            if v.startswith("INVALID"):
                c.fill = GREY
                continue
            if v in ("not run", ""):
                continue
            q = ws.cell(row=i, column=qcol).value
            if v in schemas[q].noncommit_set:
                c.fill = GREEN if gold_noncommittal(q) else RED
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as xw:
    pd.DataFrame(readme).to_excel(xw, sheet_name="README", index=False, header=False)
    ws = xw.sheets["README"]
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 110
    ws["A1"].font = Font(bold=True, size=14)
    for row in ws.iter_rows(min_row=3):
        row[0].font = Font(bold=True)
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    summary.to_excel(xw, sheet_name="Summary", index=False)
    ws = xw.sheets["Summary"]
    start = len(summary) + 3
    ws.cell(row=start, column=1, value=f"Split of the {len(head)} headline "
            "questions (matched models: 4 open-weights + Gemini 3 Flash)").font = Font(bold=True)
    for i, (k, v) in enumerate(cat_counts.items(), start=1):
        ws.cell(row=start + i, column=1, value=k)
        ws.cell(row=start + i, column=2, value=int(v))
    start2 = start + len(cat_counts) + 2
    ws.cell(row=start2, column=1, value="By lane (F = fundamentals, T = trading "
            "signals, FT = hybrid)").font = Font(bold=True)
    ws.cell(row=start2 + 1, column=1, value="lane")
    for j, col in enumerate(by_lane.columns, start=2):
        ws.cell(row=start2 + 1, column=j, value=col).font = Font(bold=True)
    for i, (lane, row) in enumerate(by_lane.iterrows(), start=2):
        ws.cell(row=start2 + i, column=1, value=lane)
        for j, v in enumerate(row.values, start=2):
            ws.cell(row=start2 + i, column=j, value=int(v))
    for j, h in enumerate(summary.columns, start=1):
        c = ws.cell(row=1, column=j)
        c.fill, c.font = HEADER, Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(j)].width = 46 if h == "model" else 15
    ws.row_dimensions[1].height = 45

    for name, df, cols in [("Open-source hedging", open_sheet, OPEN_COLS),
                           ("Proprietary hedging", prop_sheet, PROP_COLS),
                           (f"All {len(head)} questions", head, ALL_COLS),
                           ("Supplement - rerun 17", supp, ALL_COLS)]:
        out = df[cols]
        out.to_excel(xw, sheet_name=name, index=False)
        style(xw.sheets[name], out)

full[ALL_COLS].to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

print(f"\nwrote {OUT_XLSX.name} and {OUT_CSV.name}")
print(f"headline questions: {len(head)}; split: {cat_counts.to_dict()}")
print(f"open-source sheet rows: {len(open_sheet)}; proprietary sheet rows: {len(prop_sheet)}")
print(f"gemini 3.1 pro hedged where flash did not: {pro_hedged_flash_not}")
print(summary.to_string(index=False))
