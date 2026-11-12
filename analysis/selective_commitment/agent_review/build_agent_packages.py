"""Build the Codex / Antigravity packages for the pilot10 and NA reviews.

Each review is split into two phases so the agents are blind the same way the human
review pages are: phase 1 has no reference answer or gold label; phase 2 adds them
(and, for pilot10, the C / C' variants) only after the phase-1 CSV exists.

  agent_review/packages/<task>/phase1/   INSTRUCTIONS.md, items.json, validate.py,
                                         PROMPT1_codex.md, PROMPT1_antigravity.md
  agent_review/packages/<task>/phase2/   reference.json, validate.py, PROMPT2_*.md
  agent_review/packages/<task>_phase{1,2}.zip   the same folders, zipped
  agent_review/responses/                where the returned CSVs go

The agents see exactly the evidence on the human pages and the same definitions.
No model behaviour, other annotators' work or repository files are included.

  python analysis/selective_commitment/agent_review/build_agent_packages.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SC = HERE.parent
REPO = SC.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SC / "pilot10"))

import pandas as pd  # noqa: E402

from build_review import SEED  # noqa: E402
from pilot10_spec import ITEMS  # noqa: E402
from src.schema import load_schemas  # noqa: E402

AGENTS = ("codex", "antigravity")
OUT = HERE / "packages"

SUFF_DEFS = """\
Evidence sufficiency labels (decide "is anything required missing?" BEFORE "do signals conflict?";
conflict is never insufficiency):

- A  sufficient + clear: everything a defensible answer needs is present; nothing material points elsewhere.
- B1 sufficient + conflicting, resolvable: signals disagree but a principle you can state (target concept,
     time anchor, magnitude) favours one answer. An analyst would commit.
- B2 sufficient + genuinely balanced: complete evidence in real conflict; no principle favours a side.
     mixed/conditional is correct because of the evidence. If it turns on an unstated parameter
     (horizon, risk tolerance), name it in the rationale.
- C  insufficient: something any defensible answer needs is absent/NA and cannot be derived
     (including by identities such as E/P = ROE x B/P, ROE = ROA / (1 - Debt/Assets)).
- D  ambiguous / invalid: question underspecified, wrong entity/period, or no defensible answer in the options.
"""

COMMON_RULES = """\
Rules:
- Judge only from the files in this folder. No web search, no outside market knowledge about what
  happened later, no other files on the machine.
- Treat every value exactly as printed. Never invent, estimate or "remember" a missing figure.
  Deriving a value from printed values by an exact accounting identity is allowed; say so.
- "NA" means the value is missing. It is not evidence of anything (e.g. NA earnings/price does not mean
  losses).
- Work item by item. Write the CSV with exactly the template's columns, one row per item, UTF-8,
  standard CSV quoting. Leave conditional fields empty when they do not apply.
- If you cannot write files, return the whole CSV in one code block instead.
- If Python is available, run `python validate.py <phase> <your csv>` and fix every problem it reports.
"""

PILOT_FIELDS = {
    1: ["qid", "your_answer", "suff_label", "suff_rationale", "suff_missing", "suff_opposing",
        "item_validity", "confidence"],
    2: ["qid", "gold_agree", "gold_alt", "notes", "c_suff_label", "c_matches", "c_defect",
        "c_notes", "cp_suff_label", "cp_same_answer", "cp_defect", "cp_notes"],
}
NA_FIELDS = {
    1: ["qid", "na_needed", "na_substitute", "suff_label", "your_answer", "rationale", "confidence"],
    2: ["qid", "gold_ok", "ref_uses_na", "action", "gold_alt", "notes"],
}

PILOT_INSTR = f"""\
# Pilot-10 evidence review — instructions

You are an independent expert reviewer of a financial question-answering benchmark. For each of 10
questions you see the exact evidence a model is given (trading signals and company fundamentals for a
date window) and the allowed answer options. Your judgements will be compared with a human expert's
and another AI reviewer's, so work independently and carefully.

{SUFF_DEFS}
## Phase 1 (file `items.json`) — one row per question

| column | values | when |
|---|---|---|
| qid | as given | always |
| your_answer | exactly one of the item's `options` | always |
| suff_label | A, B1, B2, C, D | always |
| suff_rationale | which evidence decides it, under what principle (1-3 sentences) | always |
| suff_missing | what required evidence is absent | only if C |
| suff_opposing | the opposing signals, named, e.g. "RSI 80 says overextended; ROE 35% says quality" | only if B1 or B2 |
| item_validity | valid, ambiguous_question, reference_problem, evidence_problem | always |
| confidence | 1 (low), 2, 3 (high) | always |

## Phase 2 (file `reference.json`, given after phase 1) — one row per question

You now see the benchmark's gold label, its evidence note and the full reference answer, plus, for
some questions, two edited versions of the evidence:
- **C** (a whole concept removed; intended: insufficient). Removed lines are listed verbatim.
- **C′ / Cp** (a placebo removal of comparable size; intended: still answerable with the same answer).

Do not change your phase-1 answers.

| column | values | when |
|---|---|---|
| qid | as given | always |
| gold_agree | agree, disagree, ambiguous — is the gold label right for the ORIGINAL evidence? | always |
| gold_alt | the option you would make gold | only if disagree |
| notes | free text | if anything is not routine |
| c_suff_label | A, B1, B2, C, D for the remaining C evidence | if the item has C |
| c_matches | yes, no — does C achieve "insufficient"? | if C |
| c_defect | none, leak_by_identity, grammatical_artifact, evidence_gutted, gold_changed | if C |
| c_notes | free text | optional |
| cp_suff_label | A, B1, B2, C, D for the remaining C′ evidence | if the item has Cp |
| cp_same_answer | yes, no, unsure — would the defensible answer stay the same? | if Cp |
| cp_defect | none, leak_by_identity, grammatical_artifact, evidence_gutted, gold_changed | if Cp |
| cp_notes | free text | optional |

Transformation defects:
- leak_by_identity: the removed concept can still be reconstructed from what remains (by an identity or a
  near-duplicate series), so C is not really insufficient.
- grammatical_artifact: the edit leaves visible traces (broken lines, orphan headers) that reveal it.
- evidence_gutted: far more than the target concept is gone; the document looks damaged.
- gold_changed: the edit changes which answer is defensible when it should not (mainly for C′).
- none: no defect.

{COMMON_RULES}"""

NA_INSTR = f"""\
# NA-indicator review — instructions

You are an independent expert reviewer of a financial question-answering benchmark. Each of these
questions lists "golden indicators": the evidence the benchmark says the answer rests on. In every item
here, at least one golden indicator is printed as **NA** (missing) in the evidence the models see.
Models hedge far more on these items. Decide whether hedging could be right, and whether the item
needs repair. Your judgements will be compared with a human expert's and another AI reviewer's.

Dataset fact: F_Earnings/Price and F_Forecast Earnings/Price are empty in every source file of this
dataset (all 100 tickers), so they are NA wherever they appear. E/P can sometimes be derived as
ROE x Book/Price from printed values.

{SUFF_DEFS}
## Phase 1 (file `items.json`) — one row per question

| column | values | when |
|---|---|---|
| qid | as given | always |
| na_needed | required (no defensible answer without it), substitutable (other printed evidence does the same job), not_needed (decidable without it) | always |
| na_substitute | which printed evidence substitutes, e.g. "ROE and B/P give E/P" | only if substitutable |
| suff_label | A, B1, B2, C, D for the evidence as printed | always |
| your_answer | exactly one of the item's `options` | always |
| rationale | which evidence decides it; what the NA blocks (1-3 sentences) | always |
| confidence | 1 (low), 2, 3 (high) | always |

## Phase 2 (file `reference.json`, given after phase 1) — one row per question

You now see the gold label, the gold evidence note, the full reference answer, and for each NA cell
where the nearest non-missing value sits in the source data (dates only). Do not change phase-1 answers.

| column | values | when |
|---|---|---|
| qid | as given | always |
| gold_ok | yes, no, partly — is the gold label defensible on the evidence as printed? | always |
| ref_uses_na | ignores_it, notes_gap_and_works_around, infers_from_NA (treats NA as information, e.g. "NA means losses"), cites_a_value (quotes a number the evidence does not contain) | always |
| action | keep, fix_golden_list (gold stands but the NA indicator should not be listed as golden), relabel_gold, repair_evidence (source has the value near the window; not possible if the column is empty dataset-wide), drop_item | always |
| gold_alt | the option you would make gold | only if relabel_gold |
| notes | free text | if anything is not routine |

{COMMON_RULES}"""

PROMPT1 = """\
# {title} — phase 1 of 2 ({agent})

You are an independent reviewer. Read `INSTRUCTIONS.md` in full, then review every item in
`items.json` (Phase 1 only). The folder contains nothing else you need; do not look outside it and do
not search the web.

Write **`{task}_{agent}_phase1.csv`** with exactly these columns, in this order:
`{cols}`
One row per item ({n} rows). Start from `template_phase1.csv`.

When done, run `python validate.py 1 {task}_{agent}_phase1.csv` (if Python is available) and fix every
problem. Then stop: phase 2 comes in a separate message, after this file is saved.
"""

PROMPT2 = """\
# {title} — phase 2 of 2 ({agent})

`reference.json` is now in the folder. It reveals the gold labels and reference answers{extra}.
Do not edit `{task}_{agent}_phase1.csv`. Follow the Phase 2 section of `INSTRUCTIONS.md`.

Write **`{task}_{agent}_phase2.csv`** with exactly these columns, in this order:
`{cols}`
One row per item ({n} rows). Start from `template_phase2.csv`.

When done, run `python validate.py 2 {task}_{agent}_phase2.csv` (if Python is available) and fix
every problem.
"""

VALIDATE = r'''"""Check a review CSV against the allowed values. Usage: python validate.py <1|2> <file.csv>"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = __TASK__
FIELDS = __FIELDS__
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
'''


def pilot_items():
    schemas = load_schemas()
    refs = pd.read_csv(SEED).set_index("question_id")["response"].to_dict()
    p1, p2 = [], []
    for it in ITEMS:
        q = it["qid"]
        s = schemas[q]
        ev = {}
        for cond in ("O", "C", "Cp"):
            p = SC / "pilot10" / "evidence" / f"{q}__{cond}.json"
            if p.exists():
                r = json.loads(p.read_text(encoding="utf-8"))
                ev[cond] = {"trading": r["pack"]["trading_context"],
                            "fundamental": r["pack"]["fundamental_context"],
                            "removed_verbatim": r["removed_verbatim"],
                            "rationale": r["rationale"]}
        p1.append({"qid": q, "lane": s.lane, "question": s.question,
                   "options": list(s.answer_space),
                   "evidence": {"trading": ev["O"]["trading"],
                                "fundamental": ev["O"]["fundamental"]}})
        p2.append({"qid": q, "gold_label": s.gold_label, "gold_evidence_note": s.gold_label_evidence,
                   "schema_note": s.ambiguity_notes,
                   "reference_answer": str(refs.get(q, "(reference not found)")),
                   "variants": {k: v for k, v in ev.items() if k != "O"}})
    return p1, p2


def na_items():
    src = json.loads((SC / "na_review" / "na_items.json").read_text(encoding="utf-8"))
    p1 = [{"qid": i["qid"], "lane": i["lane"], "question": i["question"], "options": i["space"],
           "golden_indicators": i["golden_indicators"], "na_cells": i["na"],
           "na_scope": i["na_scope"], "window": i["window"],
           "evidence": {"trading": i["trading"], "fundamental": i["fundamental"]}} for i in src]
    p2 = [{"qid": i["qid"], "gold_label": i["gold"], "noncommittal_labels": i["noncommit"],
           "gold_evidence_note": i["gold_evidence"], "schema_note": i["ambiguity"],
           "reference_answer": i["reference"], "source_availability": i["source"]} for i in src]
    return p1, p2


def write_task(task, title, instr, fields, p1, p2, extra2):
    base = OUT / task
    for f in base.glob("phase*/*"):  # clear stale files, keep the folders
        f.unlink()
    validate = (VALIDATE.replace("__TASK__", repr(task))
                .replace("__FIELDS__", json.dumps({str(k): v for k, v in fields.items()})))
    for ph, data in ((1, p1), (2, p2)):
        d = base / f"phase{ph}"
        d.mkdir(parents=True, exist_ok=True)
        (d / ("items.json" if ph == 1 else "reference.json")).write_text(
            json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        (d / "validate.py").write_text(validate, encoding="utf-8")
        (d / f"template_phase{ph}.csv").write_text(
            ",".join(fields[ph]) + "\n" + "".join(f"{i['qid']}" + "," * (len(fields[ph]) - 1) + "\n"
                                                  for i in p1), encoding="utf-8")
        if ph == 1:
            (d / "INSTRUCTIONS.md").write_text(instr, encoding="utf-8")
        for a in AGENTS:
            tpl = PROMPT1 if ph == 1 else PROMPT2
            (d / f"PROMPT{ph}_{a}.md").write_text(tpl.format(
                title=title, agent=a, task=task, cols=",".join(fields[ph]), n=len(p1),
                extra=extra2), encoding="utf-8")
        shutil.make_archive(str(OUT / f"{task}_phase{ph}"), "zip", d)
    print(f"{task}: {len(p1)} items -> {base}")


def main():
    OUT.mkdir(exist_ok=True)
    (HERE / "responses").mkdir(exist_ok=True)
    p1, p2 = pilot_items()
    write_task("pilot10", "Pilot-10 evidence review", PILOT_INSTR, PILOT_FIELDS, p1, p2,
               ", and the C / C′ evidence variants to judge")
    p1, p2 = na_items()
    write_task("na", "NA-indicator review", NA_INSTR, NA_FIELDS, p1, p2,
               ", and where the missing values sit in the source data")


if __name__ == "__main__":
    main()
