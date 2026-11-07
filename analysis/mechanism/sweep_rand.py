"""Random-direction control for the layer sweep (sweep.py).

Same held-out evaluation prompts (fold split, seeds 3/4, n_eval/2 per fold) and the
pilot10 units as sweep.py. At each requested layer a Gaussian random direction
(seeds 1, 2) is added at sign -1/+1 with norm equal to that layer's hedge gap
(per fold for the FinTradeBench halves, full pool for pilot10), i.e. the same norm
the hedge and confidence directions were given. Output rows match sweep_s4.jsonl
with dir = "rand_s1" / "rand_s2".

  python sweep_rand.py --model ... --tag gemma4 --layers 26 30 34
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
    ap.add_argument("--layers", type=int, nargs="+", required=True)
    ap.add_argument("--n-eval", type=int, default=100)
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy", mmap_mode="r")
    prompts = {(p["set"], p["qid"], p["agent"], p["round"], p["cond"]): p
               for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                            .read_text(encoding="utf-8").splitlines())
               if p["for_model"] == "all"}

    def p_nc(r, key="p_label_t07"):
        return sum(v for k, v in r[key].items() if k in r["noncommit"])

    # identical split and evaluation sample to sweep.py
    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]

    def gap_norm(rows, li):
        x = np.asarray(X[[r["idx"] for r in rows], li], dtype=np.float32)
        hed = np.array([p_nc(r) > .5 for r in rows])
        return float(np.linalg.norm(x[hed].mean(0) - x[~hed].mean(0)))

    ev_r = []
    for k in (0, 1):
        ev = [r for r in pool if r["qid"] in folds[1 - k]]
        pick = np.random.default_rng(3 + k).choice(len(ev), a.n_eval // 2, replace=False)
        ev_r.append([ev[i] for i in sorted(pick)])
    pil = [r for r in R if r["set"] == "pilot10"]

    tok, model = load(a.model, a.revision)
    parts = text_parts(model)
    hook = Hook(parts[0])
    dim = X.shape[2]
    out_path = od / "sweep_rand.jsonl"
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as f:
        for li in a.layers:
            jobs = [(ev_r[k], gap_norm([r for r in pool if r["qid"] in folds[k]], li))
                    for k in (0, 1)] + [(pil, gap_norm(pool, li))]
            for seed in (1, 2):
                vec = np.random.default_rng(seed).standard_normal(dim).astype(np.float32)
                for ev, n in jobs:
                    for sgn in (-1.0, 1.0):
                        hook.set("add", vec, li, sgn * n)
                        for r in ev:
                            res, _ = score_prompt(tok, model, parts, prompts[
                                (r["set"], r["qid"], r["agent"], r["round"], r["cond"])])
                            f.write(json.dumps({
                                "set": r["set"], "qid": r["qid"], "agent": r["agent"],
                                "cond": r["cond"], "lane": r["lane"], "gold": r["gold"],
                                "noncommit": r["noncommit"], "layer": li,
                                "dir": f"rand_s{seed}", "sign": sgn,
                                "p_base": r["p_label_t07"],
                                "p_steer": res["p_label_t07"]}) + "\n")
                        hook.clear()
            print("layer", li, f"{time.time()-t0:.0f}s", flush=True)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
