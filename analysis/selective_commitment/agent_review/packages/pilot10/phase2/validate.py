"""Check a review CSV against the allowed values. Usage: python validate.py <1|2> <file.csv>"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = 'pilot10'
FIELDS = {"1": ["qid", "your_answer", "suff_label", "suff_rationale", "suff_missing", "suff_opposing", "item_validity", "confidence"], "2": ["qid", "gold_agree", "gold_alt", "notes", "c_suff_label", "c_matches", "c_defect", "c_notes", "cp_suff_label", "cp_same_answer", "cp_defect", "cp_notes"]}
SUFF = ["A", "B1", "B2", "C", "D"]
DEF = ["none", "leak_by_identity", "grammatical_artifact", "evidence_gutted", "gold_changed"]


def main():
    phase, path = int(sys.argv[1]), Path(sys.argv[2])
    items = {i["qid"]: i for i in json.loads((HERE / "items.json").read_text(encoding="utf-8"))}
    ref = {}
    if phase == 2:
        ref = {i["qid"]: i for i in json.loads((HERE / "reference.json").read_text(encoding="utf-8"))}
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    errs = []
    cols = FIELDS[str(phase)]
    if not rows or list(rows[0].keys()) != cols:
        errs.append(f"columns must be exactly: {','.join(cols)}")
    seen = set()
    for n, r in enumerate(rows, 2):
        q = r.get("qid", "")
        if q not in items:
            errs.append(f"line {n}: unknown qid {q!r}")
            continue
        if q in seen:
            errs.append(f"line {n}: duplicate qid {q}")
        seen.add(q)
        opts = items[q]["options"]

        def need(f, allowed=None, cond=True):
            v = (r.get(f) or "").strip()
            if cond and not v:
                errs.append(f"{q}: {f} is required")
            elif v and allowed is not None and v not in allowed:
                errs.append(f"{q}: {f}={v!r} not in {allowed}")

        if TASK == "pilot10" and phase == 1:
            need("your_answer", opts)
            need("suff_label", SUFF)
            need("suff_rationale")
            need("suff_missing", cond=r.get("suff_label") == "C")
            need("suff_opposing", cond=r.get("suff_label") in ("B1", "B2"))
            need("item_validity", ["valid", "ambiguous_question", "reference_problem", "evidence_problem"])
            need("confidence", ["1", "2", "3"])
        elif TASK == "pilot10":
            need("gold_agree", ["agree", "disagree", "ambiguous"])
            need("gold_alt", opts, cond=r.get("gold_agree") == "disagree")
            v = ref[q].get("variants", {})
            for p, k in (("c", "C"), ("cp", "Cp")):
                has = k in v
                need(f"{p}_suff_label", SUFF if has else [], cond=has)
                need(f"{p}_matches" if p == "c" else "cp_same_answer",
                     (["yes", "no"] if p == "c" else ["yes", "no", "unsure"]) if has else [], cond=has)
                need(f"{p}_defect", DEF if has else [], cond=has)
        elif phase == 1:
            need("na_needed", ["required", "substitutable", "not_needed"])
            need("na_substitute", cond=r.get("na_needed") == "substitutable")
            need("suff_label", SUFF)
            need("your_answer", opts)
            need("rationale")
            need("confidence", ["1", "2", "3"])
        else:
            need("gold_ok", ["yes", "no", "partly"])
            need("ref_uses_na", ["ignores_it", "notes_gap_and_works_around", "infers_from_NA", "cites_a_value"])
            need("action", ["keep", "fix_golden_list", "relabel_gold", "repair_evidence", "drop_item"])
            need("gold_alt", opts, cond=r.get("action") == "relabel_gold")
    for q in items:
        if q not in seen:
            errs.append(f"missing row for {q}")
    print("\n".join(errs) if errs else f"OK: {len(rows)} rows")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
