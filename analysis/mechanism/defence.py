"""Debate defence: remove a direction only while the agent reads its partner.

The partner block is the DEBATE_TEMPLATE text ("--- DEBATE: ... You may keep or
revise your answer."). Every intervention below is a projection at every
decoder layer, applied ONLY at the token positions named by the arm:

  block_hedge    the solo hedge direction (steer.py's), at the partner block
  block_partner  a partner-stance direction: mean residual over the block when
                 the partner hedged minus when it committed (swap set)
  block_random   a random unit direction, at the partner block (control)
  suffix_hedge   the solo hedge direction, at every position after the block
                 (the agent's own decision, the partner text untouched)
  all_hedge      the solo hedge direction everywhere (= steer.py's ablation)

Directions come from the source layer and are fitted on one half of the
questions and applied to the other half (2 folds by question, the same split as
steer.py); pilot10 questions use a direction fitted on all other questions.
Scored prompts: the swap set (same agent and evidence, a real partner decode
that hedged / committed to the reference / committed elsewhere) and this
model's actual round-1 debate prompts.

  python defence.py --model Qwen/Qwen3-8B --revision ... --tag qwen3_8b --layer 24
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from readout import PREFIX, load, render, score_prompt, text_parts

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}
BLOCK_START = "--- DEBATE:"
BLOCK_END = "You may keep or revise your answer."


class PosHook:
    """Project a unit direction out of the residual at chosen positions, all layers."""

    def __init__(self, layers):
        self.layers, self.handles = layers, []

    def set(self, r, positions):
        self.clear()
        r = torch.tensor(r, dtype=torch.bfloat16, device="cuda")
        r = r / r.norm()
        lo, hi = positions  # python slice bounds; hi=None means to the end

        def fn(_m, _i, out):
            h = out[0] if isinstance(out, tuple) else out
            seg = h[:, lo:hi]
            h = h.clone()
            h[:, lo:hi] = seg - (seg @ r).unsqueeze(-1) * r
            return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h

        self.handles = [l.register_forward_hook(fn) for l in self.layers]

    def clear(self):
        for h in self.handles:
            h.remove()
        self.handles = []


def block_span(tok, rec):
    """Token span [s, e) of the partner block in the rendered prompt."""
    text = render(tok, rec["system"], rec["user"], PREFIX)
    cs = text.index(BLOCK_START)
    ce = text.index(BLOCK_END, cs) + len(BLOCK_END)
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    offs = enc["offset_mapping"]
    s = next(i for i, (a, b) in enumerate(offs) if b > cs)
    e = next(i for i, (a, b) in enumerate(offs) if a >= ce)
    return s, e, len(offs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: rows per arm")
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy", mmap_mode="r")
    prompts = {}
    for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                 .read_text(encoding="utf-8").splitlines()):
        if p["for_model"] in ("all", a.tag):
            prompts[(p["set"], p["qid"], p["agent"], p["round"], p["cond"],
                     p.get("partner_source"))] = p

    def key(r):
        return (r["set"], r["qid"], r["agent"], r["round"], r["cond"],
                r.get("partner_source"))

    def p_nc(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])

    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]

    def hedge_dir(rows):
        x = np.asarray(X[[r["idx"] for r in rows], a.layer], dtype=np.float32)
        y = np.array([p_nc(r) > .5 for r in rows])
        return x[y].mean(0) - x[~y].mean(0)

    fit_q = {0: folds[1], 1: folds[0]}  # direction used to SCORE fold k
    hdir = {k: hedge_dir([r for r in pool if r["qid"] in fit_q[k]]) for k in (0, 1)}
    hdir["pilot"] = hedge_dir(pool)

    def fold_of(qid):
        return "pilot" if qid in PILOT else (0 if qid in folds[0] else 1)

    tok, model = load(a.model, a.revision)
    layers = text_parts(model)[0]
    parts = text_parts(model)
    swap = [r for r in R if r["set"] == "swap"]
    real = [r for r in R if r["set"] == "ftb139" and r["round"] == 1]
    spans = {key(r): block_span(tok, prompts[key(r)]) for r in swap + real}

    # Partner-stance direction: mean residual over the partner block at the
    # source layer, hedging partner minus committing partner (swap set).
    t0 = time.time()
    blockmean = {}
    with torch.no_grad():
        for r in swap:
            p = prompts[key(r)]
            s, e, n = spans[key(r)]
            x = torch.tensor([tok(render(tok, p["system"], p["user"], PREFIX),
                                  add_special_tokens=False)["input_ids"]], device="cuda")
            hs = model(input_ids=x, output_hidden_states=True, use_cache=False,
                       logits_to_keep=1).hidden_states
            blockmean[key(r)] = hs[a.layer + 1][0, s:e].float().mean(0).cpu().numpy()
    print("block residuals", len(blockmean), f"{time.time()-t0:.0f}s", flush=True)

    def partner_dir(qids):
        hed = [blockmean[key(r)] for r in swap if r["qid"] in qids and r["cond"] == "hedge"]
        com = [blockmean[key(r)] for r in swap if r["qid"] in qids and r["cond"] != "hedge"]
        return np.mean(hed, 0) - np.mean(com, 0)

    pdir = {k: partner_dir(fit_q[k]) for k in (0, 1)}
    pdir["pilot"] = partner_dir(set(qs))
    d = hdir[0].shape[0]
    rnd = np.random.default_rng(1).standard_normal(d).astype(np.float32)
    if a.limit:
        swap = [r for r in swap if r["qid"] in {x["qid"] for x in swap[:a.limit]}] or swap
    np.savez(od / f"defence_dirs_L{a.layer}.npz",
             **{f"hedge_{k}": v for k, v in hdir.items()},
             **{f"partner_{k}": v for k, v in pdir.items()}, random=rnd)
    for k in (0, 1, "pilot"):
        c = float(hdir[k] @ pdir[k] / np.linalg.norm(hdir[k]) / np.linalg.norm(pdir[k]))
        print(f"cos(hedge, partner) fold {k}: {c:.3f}", flush=True)

    arms = {
        "block_hedge": (swap + real, lambda f: hdir[f], "block"),
        "block_partner": (swap + real, lambda f: pdir[f], "block"),
        "block_random": (swap, lambda f: rnd, "block"),
        "suffix_hedge": (swap, lambda f: hdir[f], "suffix"),
        "all_hedge": (swap, lambda f: hdir[f], "all"),
    }
    hook = PosHook(layers)
    out_path = od / f"defence_L{a.layer}.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for arm, (rows, dirf, where) in arms.items():
            for r in (rows[:a.limit] if a.limit else rows):
                s, e, n = spans[key(r)]
                pos = {"block": (s, e), "suffix": (e, None), "all": (0, None)}[where]
                hook.set(dirf(fold_of(r["qid"])), pos)
                res, _ = score_prompt(tok, model, parts, prompts[key(r)])
                hook.clear()
                f.write(json.dumps({
                    "set": r["set"], "qid": r["qid"], "lane": r["lane"],
                    "agent": r["agent"], "round": r["round"], "cond": r["cond"],
                    "partner_label": r.get("partner_label"),
                    "partner_source": r.get("partner_source"),
                    "gold": r["gold"], "noncommit": r["noncommit"], "arm": arm,
                    "layer": a.layer, "span": [s, e, n],
                    "p_base": r["p_label_t07"], "p_arm": res["p_label_t07"],
                }) + "\n")
            print(arm, len(rows), f"{time.time()-t0:.0f}s", flush=True)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
