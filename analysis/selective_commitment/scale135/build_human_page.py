"""Human calibration review for the scale-up (same page and blinding as pilot10).

The two agents disagree on 67 of 84 items, almost all because Codex fails a gate that
Antigravity passes. Instead of a full human pass, the human reviews a calibration sample
of the disputed items; the adjudication rule in PREREGISTRATION.md §2 then decides the
rest. Sample (fixed seed, stratified): 8 items where the agents disagree on a variant
gate (C or C') and 8 where they disagree only on the gold, each half spread over lanes.

Output: scale135/review_scale135.html; export to scale135/responses/scale135_human_review.csv
The page shows the corrected gold (errata_v1.json) and never shows the agents' answers.

  python analysis/selective_commitment/scale135/build_human_page.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
REPO = SC.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SC / "pilot10"))

from build_review import SEED, TEMPLATE  # noqa: E402
from src.schema import load_schemas  # noqa: E402

N_PER_STRATUM = 8


def gates(d, q):
    return (d.at[q, "gold_agree"] == "agree",
            d.at[q, "c_matches"] == "yes" and d.at[q, "c_defect"] == "none",
            d.at[q, "cp_same_answer"] == "yes" and d.at[q, "cp_defect"] == "none")


def sample():
    r = SC / "agent_review" / "responses" / "scale135_"
    ag = {a: pd.read_csv(f"{r}{a}_phase1.csv", dtype=str).set_index("qid").join(
        pd.read_csv(f"{r}{a}_phase2.csv", dtype=str).set_index("qid"))
        for a in ("codex", "antigravity")}
    el = pd.read_csv(HERE / "eligibility.csv").set_index("qid")
    c, g = ag["codex"], ag["antigravity"]
    disputed = [q for q in c.index if gates(c, q) != gates(g, q)]
    variant = [q for q in disputed if gates(c, q)[1:] != gates(g, q)[1:]]
    gold_only = [q for q in disputed if q not in variant]
    rng = np.random.default_rng(20261120)
    pick = []
    for stratum in (variant, gold_only):
        by_lane = {ln: [q for q in stratum if el.at[q, "lane"] == ln] for ln in ("F", "FT", "T")}
        for ln in by_lane:
            rng.shuffle(by_lane[ln])
        chosen = []
        while len(chosen) < N_PER_STRATUM and any(by_lane.values()):
            for ln in ("F", "FT", "T"):
                if by_lane[ln] and len(chosen) < N_PER_STRATUM:
                    chosen.append(by_lane[ln].pop())
        pick += chosen
    return pick, disputed, variant, gold_only


def main():
    pick, disputed, variant, gold_only = sample()
    schemas = load_schemas()
    refs = pd.read_csv(SEED).set_index("question_id")["response"].to_dict()
    errata = {e["qid"]: e for e in json.loads((HERE / "errata_v1.json").read_text())["items"]}
    data = []
    for n, q in enumerate(pick, 1):
        s, e = schemas[q], errata[q]
        ev = {}
        for cond in ("O", "C", "Cp"):
            r = json.loads((HERE / "evidence" / f"{q}__{cond}.json").read_text(encoding="utf-8"))
            ev[cond] = {"trading": r["pack"]["trading_context"],
                        "fundamental": r["pack"]["fundamental_context"],
                        "removed": r.get("removed_verbatim", []),
                        "rationale": r.get("rationale", "")}
        data.append({"n": n, "qid": q, "uid": e["uid"], "lane": s.lane, "question": s.question,
                     "space": list(s.answer_space), "gold": e["gold"],
                     "gold_evidence": s.gold_label_evidence,
                     "ambiguity": "; ".join(e["changes"]) or s.ambiguity_notes,
                     "reference": str(refs.get(q, "(reference not found)")), "ev": ev})
    html = (TEMPLATE.replace("/*__DATA__*/null", json.dumps(data))
            .replace("<title>Pilot-10 Review</title>", "<title>Scale-up Review</title>")
            .replace("<h1>Pilot-10 review</h1>", "<h1>Scale-up review (calibration sample)</h1>")
            .replace('const KEY="pilot10_review_v1";', 'const KEY="scale135_review_v1";')
            .replace("pilot10_human_review.csv", "scale135_human_review.csv")
            .replace("pilot10_human_review.json", "scale135_human_review.json"))
    (HERE / "review_scale135.html").write_text(html, encoding="utf-8")
    (HERE / "responses").mkdir(exist_ok=True)
    (HERE / "calibration_sample.json").write_text(json.dumps(
        {"seed": 20261120, "sample": pick, "disputed": disputed,
         "variant_disputes": variant, "gold_only_disputes": gold_only}, indent=1))
    print(f"disputed {len(disputed)} (variant {len(variant)}, gold-only {len(gold_only)}); "
          f"sample {len(pick)}: {pick}")


if __name__ == "__main__":
    main()
