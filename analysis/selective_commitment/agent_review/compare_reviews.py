"""Agreement between the human review and the Codex / Antigravity reviews.

Reads whatever is present (any subset of raters works):
  human    pilot10/responses/pilot10_human_review.csv, na_review/responses/na_human_review.csv
  agents   agent_review/responses/<task>_<agent>_phase{1,2}.csv, first copied in from the
           isolated workspaces ~/agent_reviews/<agent>_<task>/ when newer there
Writes agent_review/AGREEMENT_<task>.md: per field, pairwise % agreement and Cohen's
kappa, Fleiss' kappa when all three rated, and a per-item table of every field where
the raters are not unanimous (the adjudication list). n is small (10 / 51 items), so
kappas are descriptive.

  python analysis/selective_commitment/agent_review/compare_reviews.py [--task pilot10|na]
"""
from __future__ import annotations

import argparse
import shutil
from collections import Counter
from itertools import combinations
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
AGENTS = ("codex", "antigravity")
WORKSPACES = Path.home() / "agent_reviews"
HUMAN = {"pilot10": SC / "pilot10" / "responses" / "pilot10_human_review.csv",
         "na": SC / "na_review" / "responses" / "na_human_review.csv",
         "scale135": SC / "scale135" / "responses" / "scale135_human_review.csv"}
FIELDS = {
    "pilot10": ["your_answer", "suff_label", "suff3", "item_validity", "gold_agree",
                "c_suff_label", "c_matches", "c_defect", "cp_suff_label", "cp_same_answer",
                "cp_defect"],
    "na": ["na_needed", "suff_label", "suff3", "your_answer", "gold_ok", "ref_uses_na", "action"],
    "scale135": ["your_answer", "suff_label", "suff3", "item_validity", "gold_agree",
                 "c_suff_label", "c_matches", "c_defect", "cp_suff_label", "cp_same_answer",
                 "cp_defect"],
}
SUFF3 = {"A": "sufficient", "B1": "sufficient", "B2": "sufficient", "C": "insufficient",
         "D": "invalid"}


def collect(task):
    """Copy agent CSVs from the isolated workspaces (~/agent_reviews/<agent>_<task>/)."""
    for a in AGENTS:
        for p in (1, 2):
            name = f"{task}_{a}_phase{p}.csv"
            src, dst = WORKSPACES / f"{a}_{task}" / name, HERE / "responses" / name
            if src.exists() and (not dst.exists() or src.stat().st_mtime > dst.stat().st_mtime):
                shutil.copy2(src, dst)
                print("collected", src)


def load(task):
    collect(task)
    raters = {}
    h = HUMAN[task]
    if h.exists():
        raters["human"] = pd.read_csv(h, dtype=str).set_index("qid")
    for a in AGENTS:
        parts = [HERE / "responses" / f"{task}_{a}_phase{p}.csv" for p in (1, 2)]
        got = [pd.read_csv(p, dtype=str, encoding="utf-8-sig").set_index("qid")
               for p in parts if p.exists()]
        if got:
            raters[a] = pd.concat(got, axis=1) if len(got) > 1 else got[0]
    for df in raters.values():
        if "suff_label" in df:
            df["suff3"] = df["suff_label"].map(SUFF3)
    return raters


def val(df, q, f):
    if f not in df or q not in df.index:
        return None
    v = df.at[q, f]
    return None if pd.isna(v) or str(v).strip() == "" else str(v).strip()


def cohen(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n / n
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def fleiss(rows):
    n, m = len(rows), len(rows[0])
    cats = sorted({x for r in rows for x in r})
    p_j = {c: sum(r.count(c) for r in rows) / (n * m) for c in cats}
    p_i = [(sum(r.count(c) ** 2 for c in cats) - m) / (m * (m - 1)) for r in rows]
    pbar, pe = sum(p_i) / n, sum(v * v for v in p_j.values())
    return float("nan") if pe == 1 else (pbar - pe) / (1 - pe)


def fmt(x):
    return "–" if x != x else f"{x:.2f}"


def report(task):
    R = load(task)
    names = list(R)
    out = [f"# Review agreement: {task}", "",
           "Raters present: " + (", ".join(f"{k} ({len(v)} rows)" for k, v in R.items()) or "none"),
           "", "`suff3` collapses A/B1/B2 to sufficient. κ is undefined (–) when both raters "
           "use a single category. Small n: read κ as descriptive.", ""]
    if len(names) < 2:
        out.append("Need at least two raters.")
        return "\n".join(out)
    qids = sorted(set().union(*[set(df.index) for df in R.values()]))
    pairs = list(combinations(names, 2))
    out += ["| field | " + " | ".join(f"{a}–{b}: agree (n), κ" for a, b in pairs)
            + " | all raters: unanimous, Fleiss κ |",
            "|---|" + "---|" * (len(pairs) + 1)]
    disagree = {}
    for f in FIELDS[task]:
        cells = []
        for a, b in pairs:
            xs = [(val(R[a], q, f), val(R[b], q, f)) for q in qids]
            xs = [x for x in xs if None not in x]
            cells.append("–" if not xs else
                         f"{sum(x == y for x, y in xs) / len(xs):.2f} ({len(xs)}), "
                         f"{fmt(cohen(*zip(*xs)))}")
        full = [[val(R[r], q, f) for r in names] for q in qids]
        full = [r for r in full if None not in r]
        allc = ("–" if len(names) < 3 or not full else
                f"{sum(len(set(r)) == 1 for r in full) / len(full):.2f} ({len(full)}), "
                f"{fmt(fleiss(full))}")
        out.append(f"| {f} | " + " | ".join(cells) + f" | {allc} |")
        for q in qids:
            vs = {r: val(R[r], q, f) for r in names}
            if len({v for v in vs.values() if v is not None}) > 1:
                disagree.setdefault(q, []).append((f, vs))
    out += ["", "## Items to adjudicate (fields where raters differ)", "",
            "| qid | field | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    for q in qids:
        for f, vs in disagree.get(q, []):
            out.append(f"| {q} | {f} | " + " | ".join(vs[r] or "" for r in names) + " |")
    if not disagree:
        out.append("| (none) | | " + " | ".join("" for _ in names) + " |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=list(FIELDS), nargs="*", default=["pilot10", "na"])
    a = ap.parse_args()
    for t in a.task:
        txt = report(t)
        (HERE / f"AGREEMENT_{t}.md").write_text(txt, encoding="utf-8")
        print(txt)


if __name__ == "__main__":
    main()
