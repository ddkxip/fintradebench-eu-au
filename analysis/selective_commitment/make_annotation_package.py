"""Build the multi-annotator package and the interactive review platform.

    python analysis/selective_commitment/make_annotation_package.py

Run after build_core400_audit.py. Writes, under annotation/:
    batches/batch_NN.jsonl          8 batches of 50 blinded items
    templates/annotations_TEMPLATE.csv   blank sheet, all 400 item_uids
    PROMPT_CODEX.md / PROMPT_ANTIGRAVITY.md / PROMPT_CLAUDE.md
    responses/                      where completed annotator CSVs go
    review_platform.html            self-contained human review tool

Also importable: `validate(path)` checks a completed annotation CSV.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANN = HERE / "annotation"

DIMENSIONS = [
    "single_signal_lookup", "arithmetic_computation", "comparison",
    "multi_document_synthesis", "cross_signal_reconciliation",
    "fundamental_market_conflict", "temporal_reasoning", "valuation_judgment",
    "qualitative_business_judgment", "missing_comparator_reasoning",
    "set_valued_screening",
]
COLUMNS = (["item_uid"] + [f"rd_{d}" for d in DIMENSIONS]
           + ["rd_primary", "judgment_level", "ref_verdict", "ref_commitment",
              "ref_noncommit_type", "item_validity", "confidence", "notes"])
ALLOWED = {
    "rd_primary": set(DIMENSIONS),
    "judgment_level": {"LOW", "HIGH", "UNCLEAR"},
    "ref_commitment": {"committed", "noncommitted", "no_verdict"},
    "ref_noncommit_type": {"mixed", "conditional", "insufficient_data", "none_clear",
                           "other", "na"},
    "item_validity": {"valid", "ambiguous_question", "reference_problem",
                      "evidence_problem"},
    "confidence": {"1", "2", "3"},
}
BATCH = 50

PROMPT = """# Annotation task for {who}

You are an independent annotator. Read `ANNOTATOR_INSTRUCTIONS.md` in this folder
in full before starting, and follow it exactly.

Inputs (read-only): `batches/batch_01.jsonl` ... `batches/batch_08.jsonl`
(50 items each; 400 total). Full evidence per item, if you need it:
`annotation_evidence.jsonl` (look items up by `item_uid`).

Output: write **`responses/annotations_{tag}.csv`** with exactly the columns of
`templates/annotations_TEMPLATE.csv`, one row per `item_uid`, all 400 rows.

Constraints:
- Do not open any other file in the repository. In particular do not read
  `../data/`, `../matched_evidence_feasibility.csv`, other files in `responses/`,
  `review_data.json`, or anything under `results/` or `schemas/` -- they contain
  lane labels, gold labels or other annotators' work, and reading them would
  invalidate the agreement study.
- No web search. Judge from the question, reference answer and evidence only.
- Work batch by batch. After each batch, append its 50 rows to the output file
  so progress is not lost.
- When finished, run:
  `python ../make_annotation_package.py --validate responses/annotations_{tag}.csv`
  and fix every reported problem.
"""


def validate(path: Path) -> list[str]:
    """Problems in a completed annotation CSV (empty list = valid).

    AI annotator files must contain exactly the template columns. The human
    export from review_platform.html carries extra columns and a `status`
    column; only its `done` rows are checked, and missing rows are reported
    as coverage rather than as errors.
    """
    errs = []
    with open(path, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or []
        missing = [c for c in COLUMNS if c not in fields]
        if missing:
            return [f"missing columns: {missing}"]
        rows = list(rd)
    if "status" in fields:
        n_all = len(rows)
        rows = [r for r in rows if r["status"] == "done"]
        errs.append(f"(coverage) {len(rows)}/{n_all} rows marked done; only those are checked")
    ids = [r["item_uid"] for r in rows]
    want = {json.loads(l)["item_uid"] for l in open(ANN / "annotation_items.jsonl",
                                                     encoding="utf-8")}
    if len(ids) != len(set(ids)):
        errs.append("duplicate item_uid rows")
    if "status" not in fields and set(ids) != want:
        errs.append(f"item set differs: missing {len(want - set(ids))}, "
                    f"unexpected {len(set(ids) - want)}")
    for r in rows:
        u = r["item_uid"]
        for d in DIMENSIONS:
            if r[f"rd_{d}"] not in ("0", "1"):
                errs.append(f"{u}: rd_{d}={r[f'rd_{d}']!r} (must be 0/1)")
        for c, ok in ALLOWED.items():
            if r[c] not in ok:
                errs.append(f"{u}: {c}={r[c]!r} not in {sorted(ok)}")
        if r["rd_primary"] in DIMENSIONS and r[f"rd_{r['rd_primary']}"] != "1":
            errs.append(f"{u}: rd_primary={r['rd_primary']} but that dimension is coded 0")
        if r["ref_commitment"] == "noncommitted" and r["ref_noncommit_type"] == "na":
            errs.append(f"{u}: noncommitted needs a ref_noncommit_type")
        if r["ref_commitment"] != "noncommitted" and r["ref_noncommit_type"] != "na":
            errs.append(f"{u}: ref_noncommit_type must be na unless noncommitted")
        if r["rd_fundamental_market_conflict"] == "1" and not r["notes"].strip():
            errs.append(f"{u}: fundamental_market_conflict=1 requires notes naming the signals")
        if r["item_validity"] != "valid" and not r["notes"].strip():
            errs.append(f"{u}: item_validity={r['item_validity']} requires notes")
        if not r["ref_verdict"].strip():
            errs.append(f"{u}: ref_verdict is empty")
    return errs


def build():
    items = [json.loads(l) for l in open(ANN / "annotation_items.jsonl", encoding="utf-8")]
    (ANN / "batches").mkdir(exist_ok=True)
    (ANN / "templates").mkdir(exist_ok=True)
    (ANN / "responses").mkdir(exist_ok=True)
    for i in range(0, len(items), BATCH):
        with open(ANN / "batches" / f"batch_{i // BATCH + 1:02d}.jsonl", "w",
                  encoding="utf-8") as fh:
            for it in items[i:i + BATCH]:
                fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    with open(ANN / "templates" / "annotations_TEMPLATE.csv", "w", encoding="utf-8",
              newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for it in items:
            w.writerow([it["item_uid"]] + [""] * (len(COLUMNS) - 1))
    for tag, who in (("codex", "Codex"), ("antigravity", "Antigravity (Gemini)"),
                     ("claude", "Claude")):
        (ANN / f"PROMPT_{tag.upper()}.md").write_text(PROMPT.format(who=who, tag=tag),
                                                      encoding="utf-8")
    # interactive platform: inject the payload into the template
    tpl = (HERE / "review_platform_template.html").read_text(encoding="utf-8")
    payload = (ANN / "review_data.json").read_text(encoding="utf-8").replace("</", "<\\/")
    assert tpl.count("/*__DATA__*/null") == 1, "template placeholder missing"
    (ANN / "review_platform.html").write_text(tpl.replace("/*__DATA__*/null", payload),
                                              encoding="utf-8")
    print(f"{len(items)} items -> {(len(items) + BATCH - 1) // BATCH} batches, template, "
          f"3 prompts, review_platform.html "
          f"({(ANN / 'review_platform.html').stat().st_size:,} bytes)")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--validate":
        problems = validate(Path(sys.argv[2]))
        real = [p for p in problems if not p.startswith("(coverage)")]
        print("\n".join(problems[:200]) if problems else "OK: file is valid")
        if not real:
            print("OK: no errors in checked rows")
        sys.exit(1 if real else 0)
    build()
