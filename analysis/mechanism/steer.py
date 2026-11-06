"""Causal test: remove (or add) the hedge direction and re-read the labels.

The hedge direction at layer l is mean(resid | hedged) - mean(resid | committed)
over round-0 FinTradeBench agent prompts, from readouts/<tag>/. It is fitted on
one half of the questions and evaluated on the other half (2 folds, split by
question), so no question is scored with a direction that saw it. Pilot10
questions are never used for fitting and are scored with a direction fitted
on all non-pilot questions.

Interventions (hooks on every decoder layer output, all positions):
  ablate   h <- h - (h . r) r          (directional ablation, every layer)
  add:a    h <- h + a * |mean gap| r    at the source layer only (a < 0 pushes toward commit)

  python steer.py --model Qwen/Qwen3-8B --revision ... --tag qwen3_8b --layer 18
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from readout import load, score_prompt, text_parts

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


class Hook:
    def __init__(self, layers):
        self.layers, self.handles, self.mode = layers, [], None

    def set(self, mode, r=None, layer=None, scale=0.0):
        self.clear()
        if mode is None:
            return
        r = torch.tensor(r, dtype=torch.bfloat16, device="cuda")
        r = r / r.norm()

        def fn_ablate(_m, _i, out):
            h = out[0] if isinstance(out, tuple) else out
            h = h - (h @ r).unsqueeze(-1) * r
            return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h

        def fn_add(_m, _i, out):
            h = out[0] if isinstance(out, tuple) else out
            h = h + scale * r
            return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h

        if mode == "ablate":
            self.handles = [l.register_forward_hook(fn_ablate) for l in self.layers]
        else:
            self.handles = [self.layers[layer].register_forward_hook(fn_add)]

    def clear(self):
        for h in self.handles:
            h.remove()
        self.handles = []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--adds", default="-1,-2,1")
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy", mmap_mode="r")
    prompts = {(p["set"], p["qid"], p["agent"], p["round"], p["cond"]): p
               for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                            .read_text(encoding="utf-8").splitlines())
               if p["for_model"] == "all"}

    def p_nc(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])

    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    train_pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in train_pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]

    def direction(rows):
        x = np.asarray(X[[r["idx"] for r in rows], a.layer], dtype=np.float32)
        y = np.array([p_nc(r) > .5 for r in rows])
        d = x[y].mean(0) - x[~y].mean(0)
        # Unit of the add arm: one gap between the class means, so "add -1"
        # moves a typical hedged prompt to the committed mean along r.
        return d, float(np.linalg.norm(d))

    tok, model = load(a.model, a.revision)
    layers = text_parts(model)[0]
    hook = Hook(layers)
    parts = text_parts(model)
    jobs = []  # (eval rows, direction, proj)
    for k in (0, 1):
        fit = [r for r in train_pool if r["qid"] in folds[k]]
        ev = [r for r in train_pool if r["qid"] in folds[1 - k]]
        jobs.append((ev, *direction(fit)))
    jobs.append(([r for r in R if r["set"] == "pilot10"], *direction(train_pool)))

    conds = [("ablate", None)] + [("add", float(s)) for s in a.adds.split(",")]
    out_path = od / f"steer_L{a.layer}.jsonl"
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as f:
        for ev, d, proj in jobs:
            for mode, s in conds:
                hook.set(mode, d, a.layer, (s or 0) * proj)
                for r in ev:
                    p = prompts[(r["set"], r["qid"], r["agent"], r["round"], r["cond"])]
                    res, _ = score_prompt(tok, model, parts, p)
                    f.write(json.dumps({
                        "set": r["set"], "qid": r["qid"], "agent": r["agent"],
                        "cond": r["cond"], "gold": r["gold"], "noncommit": r["noncommit"],
                        "mode": mode, "scale": s, "layer": a.layer,
                        "p_base": r["p_label_t07"], "p_steer": res["p_label_t07"],
                    }) + "\n")
                hook.clear()
                print(mode, s, len(ev), f"{time.time()-t0:.0f}s", flush=True)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
