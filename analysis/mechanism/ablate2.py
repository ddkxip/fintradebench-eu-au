"""Re-test the round-1 ablations with mean ablation and random-direction controls.

diag_random.py showed that zero-ablation, h <- h - (h.r) r, is not a neutral
removal: residuals share a large common component (|mean| ~ 0.95 of the norm),
so zero-ablating even a RANDOM direction shifts every edited token by a constant
offset, and Gemma 4 responds to that offset (hedge rate 0.80 -> 0.13..0.60
depending on the seed). Mean ablation removes only the variation along r:

  mean   h <- h - ((h - mu_l) . r) r      mu_l = per-layer mean residual

mu_l is the mean over the same kind of positions as the edit: the partner block
(swap prompts) for block arms, all positions but the first (round-0 prompts)
otherwise. The first position (attention sink) is never mean-ablated.

Part S, solo prompts (FinTradeBench round 0, held-out folds, + pilot10), every
layer, all positions:
  hedge_mean, rand_mean_s{1,2}, rand_zero_s{1,2} (control for steer.py's
  ablate), rand_add_{-1,+1} at the source layer with the hedge gap's norm
  (control for steer.py's add arms)
Part D, swap prompts (as defence.py), every layer:
  block_hedge_mean, block_partner_mean, block_rand_mean_s{1,2},
  suffix_hedge_mean, suffix_rand_mean_s1, all_hedge_mean, all_rand_mean_s1

Directions: defence_dirs_L{layer}.npz (same folds as steer.py / defence.py).

  python ablate2.py --model google/gemma-4-E4B-it --revision ... --tag gemma4 --layer 28
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from defence import block_span
from readout import PREFIX, load, render, score_prompt, text_parts

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


class Hook:
    """mode 'zero' / 'mean' projection at positions [lo, hi) on every layer, or
    'add' of a vector at one layer (all positions)."""

    def __init__(self, layers):
        self.layers, self.handles = layers, []

    def set(self, mode, r, pos=(0, None), mu=None, layer=None, scale=0.0):
        self.clear()
        rf = torch.tensor(r / np.linalg.norm(r), dtype=torch.float32, device="cuda")
        lo, hi = pos

        def mk(li):
            def fn(_m, _i, out):
                h = out[0] if isinstance(out, tuple) else out
                h = h.clone()
                if mode == "add":
                    h = (h.float() + scale * rf).to(h.dtype)
                else:
                    s = h[:, lo:hi].float()
                    c = s @ rf if mode == "zero" else (s - mu[li]) @ rf
                    h[:, lo:hi] = (s - c.unsqueeze(-1) * rf).to(h.dtype)
                return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h
            return fn
        if mode == "add":
            self.handles = [self.layers[layer].register_forward_hook(mk(layer))]
        else:
            self.handles = [l.register_forward_hook(mk(i)) for i, l in enumerate(self.layers)]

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
    ap.add_argument("--n-mean", type=int, default=60, help="prompts for each mean")
    ap.add_argument("--limit", type=int, default=0, help="smoke test: rows per arm")
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    D = np.load(od / f"defence_dirs_L{a.layer}.npz")
    prompts = {}
    for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                 .read_text(encoding="utf-8").splitlines()):
        if p["for_model"] in ("all", a.tag):
            prompts[(p["set"], p["qid"], p["agent"], p["round"], p["cond"],
                     p.get("partner_source"))] = p

    def key(r):
        return (r["set"], r["qid"], r["agent"], r["round"], r["cond"], r.get("partner_source"))

    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]

    def fold_of(qid):
        return "pilot" if qid in PILOT else (0 if qid in folds[0] else 1)

    tok, model = load(a.model, a.revision)
    parts = text_parts(model)
    layers = parts[0]
    nL = len(layers)
    d = D["hedge_0"].shape[0]
    rnd = {s: np.random.default_rng(s).standard_normal(d).astype(np.float32) for s in (1, 2)}
    swap = [r for r in R if r["set"] == "swap"]
    spans = {key(r): block_span(tok, prompts[key(r)]) for r in swap}

    # per-layer means: all positions but the first (round-0), and the partner block (swap)
    t0 = time.time()
    mu_all = torch.zeros(nL, d, device="cuda", dtype=torch.float64)
    mu_blk = torch.zeros(nL, d, device="cuda", dtype=torch.float64)
    n_all = n_blk = 0
    pick = np.random.default_rng(2)
    cur = {}  # the layer outputs the hooks edit (hidden_states[-1] is post-norm)

    def grab(li):
        def fn(_m, _i, out):
            cur[li] = (out[0] if isinstance(out, tuple) else out)[0]
        return fn
    grabs = [l.register_forward_hook(grab(i)) for i, l in enumerate(layers)]
    with torch.no_grad():
        for rows, acc in ((pool, "all"), (swap, "blk")):
            for i in pick.choice(len(rows), min(a.n_mean, len(rows)), replace=False):
                r = rows[i]
                p = prompts[key(r)]
                x = torch.tensor([tok(render(tok, p["system"], p["user"], PREFIX),
                                      add_special_tokens=False)["input_ids"]], device="cuda")
                model(input_ids=x, use_cache=False, logits_to_keep=1)
                if acc == "all":
                    for li in range(nL):
                        mu_all[li] += cur[li][1:].double().sum(0)
                    n_all += x.shape[1] - 1
                else:
                    s, e, _ = spans[key(r)]
                    for li in range(nL):
                        mu_blk[li] += cur[li][s:e].double().sum(0)
                    n_blk += e - s
    for g in grabs:
        g.remove()
    mu_all = (mu_all / n_all).float()
    mu_blk = (mu_blk / n_blk).float()
    print("means", n_all, n_blk, f"{time.time()-t0:.0f}s", flush=True)

    gap = {k: float(np.linalg.norm(D[f"hedge_{k}"])) for k in (0, 1, "pilot")}
    solo = pool + [r for r in R if r["set"] == "pilot10"]
    H = lambda f: D[f"hedge_{f}"]  # noqa: E731
    P = lambda f: D[f"partner_{f}"]  # noqa: E731
    # name, rows, direction(fold), mode, where, add scale (in gap units)
    arms = [
        ("hedge_mean", solo, H, "mean", "all", 0),
        ("rand_mean_s1", solo, lambda f: rnd[1], "mean", "all", 0),
        ("rand_mean_s2", solo, lambda f: rnd[2], "mean", "all", 0),
        ("rand_zero_s1", solo, lambda f: rnd[1], "zero", "all0", 0),
        ("rand_zero_s2", solo, lambda f: rnd[2], "zero", "all0", 0),
        ("rand_add_-1", solo, lambda f: rnd[1], "add", None, -1.0),
        ("rand_add_+1", solo, lambda f: rnd[1], "add", None, 1.0),
        ("block_hedge_mean", swap, H, "mean", "block", 0),
        ("block_partner_mean", swap, P, "mean", "block", 0),
        ("block_rand_mean_s1", swap, lambda f: rnd[1], "mean", "block", 0),
        ("block_rand_mean_s2", swap, lambda f: rnd[2], "mean", "block", 0),
        ("suffix_hedge_mean", swap, H, "mean", "suffix", 0),
        ("suffix_rand_mean_s1", swap, lambda f: rnd[1], "mean", "suffix", 0),
        ("all_hedge_mean", swap, H, "mean", "all", 0),
        ("all_rand_mean_s1", swap, lambda f: rnd[1], "mean", "all", 0),
    ]
    hook = Hook(layers)
    out_path = od / f"ablate2_L{a.layer}.jsonl"
    with open(out_path, "w", encoding="utf-8") as f, torch.no_grad():
        for name, rows, dirf, mode, where, sc in arms:
            for r in (rows[:a.limit] if a.limit else rows):
                fo = fold_of(r["qid"])
                if mode == "add":
                    hook.set("add", dirf(fo), layer=a.layer, scale=sc * gap[fo])
                else:
                    if where in ("block", "suffix"):
                        s, e, _ = spans[key(r)]
                        pos = (s, e) if where == "block" else (e, None)
                    else:
                        pos = (0, None) if where == "all0" else (1, None)
                    hook.set(mode, dirf(fo), pos, mu_blk if where == "block" else mu_all)
                res, _ = score_prompt(tok, model, parts, prompts[key(r)])
                hook.clear()
                f.write(json.dumps({
                    "set": r["set"], "qid": r["qid"], "lane": r.get("lane"),
                    "agent": r["agent"], "round": r["round"], "cond": r["cond"],
                    "partner_source": r.get("partner_source"),
                    "gold": r["gold"], "noncommit": r["noncommit"], "arm": name,
                    "layer": a.layer, "p_base": r["p_label_t07"], "p_arm": res["p_label_t07"],
                }) + "\n")
            print(name, len(rows), f"{time.time()-t0:.0f}s", flush=True)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
