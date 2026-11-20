"""Agent review packages for the 84 scale-up candidates (same blinded two-phase review
as pilot10: phase 1 = blind answer and sufficiency on O; phase 2 = gold check and the
C / C' variant checks). Reuses agent_review/build_agent_packages.py unchanged.

Golds shown in phase 2 are the corrected golds (errata_v1.json); a changed gold says so.
Outputs: agent_review/packages/scale135/phase{1,2}/ and the zips; the isolated
workspaces ~/agent_reviews/<agent>_scale135/ get the phase-1 files.

  python analysis/selective_commitment/scale135/build_review_packages.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
REPO = SC.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SC / "pilot10"))
sys.path.insert(0, str(SC / "agent_review"))

from build_agent_packages import (AGENTS, OUT, PILOT_FIELDS, PILOT_INSTR,  # noqa: E402
                                  write_task)
from build_review import SEED  # noqa: E402
from src.schema import load_schemas  # noqa: E402

TASK = "scale135"
WORKSPACES = Path.home() / "agent_reviews"


def main():
    schemas = load_schemas()
    refs = pd.read_csv(SEED).set_index("question_id")["response"].to_dict()
    errata = {e["qid"]: e for e in json.loads((HERE / "errata_v1.json").read_text())["items"]}
    el = pd.read_csv(HERE / "eligibility.csv")
    qids = list(el[el.eligible].qid)
    p1, p2 = [], []
    for q in qids:
        s, e = schemas[q], errata[q]
        ev = {c: json.loads((HERE / "evidence" / f"{q}__{c}.json").read_text(encoding="utf-8"))
              for c in ("O", "C", "Cp")}
        p1.append({"qid": q, "lane": s.lane, "question": s.question,
                   "options": list(s.answer_space),
                   "evidence": {"trading": ev["O"]["pack"]["trading_context"],
                                "fundamental": ev["O"]["pack"]["fundamental_context"]}})
        p2.append({"qid": q, "gold_label": e["gold"],
                   "gold_note": "; ".join(e["changes"]) or "schema gold, unchanged",
                   "gold_evidence_note": s.gold_label_evidence, "schema_note": s.ambiguity_notes,
                   "reference_answer": str(refs.get(q, "(reference not found)")),
                   "variants": {c: {"trading": ev[c]["pack"]["trading_context"],
                                    "fundamental": ev[c]["pack"]["fundamental_context"],
                                    "removed_verbatim": ev[c]["removed_verbatim"],
                                    "rationale": ev[c]["rationale"]} for c in ("C", "Cp")}})
    instr = (PILOT_INSTR.replace("# Pilot-10 evidence review", "# Evidence review (scale-up)")
             .replace("For each of 10\nquestions", f"For each of {len(qids)}\nquestions")
             .replace("For each of 10 questions", f"For each of {len(qids)} questions"))
    instr += ("\nNote: phase 2 shows the corrected gold label. Where a correction was made, "
              "`gold_note` says what changed and why; judge the corrected gold.\n")
    write_task(TASK, "Evidence review, scale-up", instr, PILOT_FIELDS, p1, p2,
               ", and the C / C′ evidence variants to judge")
    for a in AGENTS:
        d = WORKSPACES / f"{a}_{TASK}"
        d.mkdir(parents=True, exist_ok=True)
        for f in ("INSTRUCTIONS.md", "items.json", "template_phase1.csv", "validate.py",
                  f"PROMPT1_{a}.md"):
            shutil.copy2(OUT / TASK / "phase1" / f, d / f)
    print(f"{len(qids)} items; workspaces:", ", ".join(f"{a}_{TASK}" for a in AGENTS))


if __name__ == "__main__":
    main()
