"""Prompts for the scale-up internal readouts (pre-registration §3 "Internals", H2/H3).

For every one of the 75 scale-up units (scale135/final_units.csv) and each condition
O / C / C′, both agents, round 0, built with the runner's own templates from the SAME
evidence packs the behavioural runs used (scale135/evidence/<qid>__<cond>.json):

  set="s135"         the normal prompt (full answer space): native label probabilities,
                     P(insufficient_data)
  set="s135_forced"  the same prompt with the non-committal labels removed (the
                     round-1 "forced" construction): forced-answer confidence C_cal

Gold: corrected gold (scale135/errata_v1.json) on O and C′; insufficient_data on C.
Nothing here calls a model.

  python analysis/mechanism/build_prompts_scale135.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SC = REPO / "analysis" / "selective_commitment" / "scale135"
sys.path.insert(0, str(REPO))

import pandas as pd  # noqa: E402

from src.evidence import EvidencePack  # noqa: E402
from src.runner import LANE_NOTES, ROLE_PROMPTS  # noqa: E402
from src.schema import load_schemas  # noqa: E402

from build_prompts import AGENTS  # noqa: E402
from build_prompts2 import user_text  # noqa: E402


def main():
    S = load_schemas()
    f = pd.read_csv(SC / "final_units.csv")
    items = sorted(f[f.enters_C_minus_Cp == True].qid)  # noqa: E712
    err = {e["qid"]: e for e in json.loads((SC / "errata_v1.json").read_text())["items"]}
    out = []
    for qid in items:
        s = S[qid]
        committed = [y for y in s.answer_space if y not in s.noncommit_set]
        for cond in ("O", "C", "Cp"):
            ev = json.loads((SC / "evidence" / f"{qid}__{cond}.json").read_text(encoding="utf-8"))
            pack = EvidencePack(**ev["pack"])
            gold = "insufficient_data" if cond == "C" else err[qid]["gold"]
            for agent in AGENTS:
                system = ROLE_PROMPTS[agent].format(lane_note=LANE_NOTES[(agent, s.lane)])
                base = dict(qid=qid, lane=s.lane, gold=gold, noncommit=sorted(s.noncommit_set),
                            round=0, cond=cond, agent=agent, for_model="all", system=system)
                out.append({**base, "set": "s135", "variant": "native",
                            "answer_space": list(s.answer_space),
                            "user": user_text(s, pack.trading_context, pack.fundamental_context)})
                out.append({**base, "set": "s135_forced", "variant": "forced",
                            "answer_space": committed,
                            "user": user_text(s, pack.trading_context, pack.fundamental_context,
                                              committed)})
    p = HERE / "prompts" / "prompts_s135.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
    print(Counter((r["set"], r["cond"]) for r in out))
    print("items", len(items), "wrote", p, len(out))


if __name__ == "__main__":
    main()
