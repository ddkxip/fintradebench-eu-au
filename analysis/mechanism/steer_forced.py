"""Does the hedge direction move confidence, or only the abstention policy?

Kumaran et al. (2026) separate Stage 1 (confidence over the real options, read
before an abstention option exists) from Stage 2 (the threshold policy that turns
confidence into answer/abstain). Here the hedge direction (steer.py: fitted on
round-0 prompts, 2 folds by question) is applied to the FORCED prompts, which
offer committed labels only. If ablating or adding the direction leaves the
forced distribution unchanged while it removes / creates hedging on the normal
prompts, the direction acts at Stage 2 (policy), not Stage 1 (confidence).

Arms: none, ablate (every layer), add -1 / +1 gap at the source layer.

  python steer_forced.py --model ... --tag qwen3_8b --layer 24
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from readout import load, score_prompt, text_parts
from steer import PILOT, Hook

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy", mmap_mode="r")
    forced = [p for p in map(json.loads, (HERE / "prompts" / "prompts2.jsonl")
                             .read_text(encoding="utf-8").splitlines())
              if p["set"] in ("forced", "forced_pilot10")]

    def p_nc(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])

    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]

    def direction(rows):
        x = np.asarray(X[[r["idx"] for r in rows], a.layer], dtype=np.float32)
        y = np.array([p_nc(r) > .5 for r in rows])
        d = x[y].mean(0) - x[~y].mean(0)
        return d, float(np.linalg.norm(d))

    dirs = {0: direction([r for r in pool if r["qid"] in folds[1]]),
            1: direction([r for r in pool if r["qid"] in folds[0]]),
            "pilot": direction(pool)}

    def fold_of(p):
        if p["qid"] in PILOT:
            return "pilot"
        return 0 if p["qid"] in folds[0] else 1

    tok, model = load(a.model, a.revision)
    parts = text_parts(model)
    hook = Hook(parts[0])
    out_path = od / f"steer_forced_L{a.layer}.jsonl"
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as f:
        for mode, s in [(None, None), ("ablate", None), ("add", -1.0), ("add", 1.0)]:
            for p in forced:
                d, n = dirs[fold_of(p)]
                hook.set(mode, d, a.layer, (s or 0) * n)
                res, _ = score_prompt(tok, model, parts, p)
                hook.clear()
                f.write(json.dumps({"set": p["set"], "qid": p["qid"], "agent": p["agent"],
                                    "cond": p["cond"], "lane": p["lane"], "gold": p["gold"],
                                    "noncommit": p["noncommit"], "mode": mode or "none",
                                    "scale": s, "p": res["p_label"],
                                    "p_t07": res["p_label_t07"]}) + "\n")
            print(mode, s, f"{time.time()-t0:.0f}s", flush=True)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
