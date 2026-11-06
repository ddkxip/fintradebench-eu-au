"""Verbal-confidence prompts (the paper's separate self-evaluation pass).

For each forced-choice prompt (prompts2.jsonl sets forced / forced_pilot10), the
model's own forced answer (argmax of its forced readout) is shown back with the
same system prompt, evidence and question, and the model rates the probability
that the answer is correct on ten bins (digit 0 = 0-10% ... 9 = 90-100%). The
digit distribution is read exactly by readout.py (prefix `{"confidence": "`).

  python build_verbal.py --tag qwen3_8b   # needs readouts/<tag>/forced/readout.jsonl
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CUT = "You must answer with ONLY a JSON object:"
ASK = ('You answered "{label}". How likely is it that this answer is correct? '
       "Rate it on ten bins: 0 means 0-10%, 1 means 10-20%, and so on up to "
       "9, which means 90-100%.\n\n"
       "You must answer with ONLY a JSON object:\n"
       '{{"confidence": "<a single digit 0-9>"}}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    a = ap.parse_args()
    P = {(p["set"], p["qid"], p["agent"], p["cond"]): p for p in
         map(json.loads, (HERE / "prompts" / "prompts2.jsonl")
             .read_text(encoding="utf-8").splitlines())
         if p["set"] in ("forced", "forced_pilot10")}
    out = []
    for r in map(json.loads, (HERE / "readouts" / a.tag / "forced" / "readout.jsonl")
                 .read_text().splitlines()):
        p = P[(r["set"], r["qid"], r["agent"], r["cond"])]
        lab = max(r["p_label"], key=r["p_label"].get)
        user = p["user"][:p["user"].index(CUT)] + ASK.format(label=lab)
        out.append({**{k: p[k] for k in ("qid", "lane", "gold", "noncommit", "agent",
                                         "round", "cond", "for_model")},
                    "set": "verbal" if r["set"] == "forced" else "verbal_pilot10",
                    "variant": "verbal", "system": p["system"], "user": user,
                    "prefix": '{"confidence": "', "answer_space": [str(d) for d in range(10)],
                    "meta": {"forced_label": lab, "forced_p": r["p_label"][lab]}})
    path = HERE / "prompts" / f"verbal_{a.tag}.jsonl"
    path.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n",
                    encoding="utf-8")
    print("wrote", path, len(out))


if __name__ == "__main__":
    main()
