"""Why does a RANDOM direction projected out at the partner block move Gemma?

Diagnostic for defence.py's block_random control. On swap prompts where the
agent commits alone and hedges after a hedging partner, compare:

  none        no hook
  noop        hook that clones and returns the residual unchanged (mechanics)
  rand_bf16   defence.py's projection (bf16 arithmetic), seeds 1..5
  rand_fp32   the same projection computed in fp32, seed 1
  rand_mean   project out only the deviation from the per-layer mean residual
              over all block positions of these prompts (mean ablation), seed 1

and log, per layer, |h.r| / ||h|| at block positions and the max token norm.

  python diag_random.py --model google/gemma-4-E4B-it --revision ... --tag gemma4 --n 30
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from defence import BLOCK_END, BLOCK_START, block_span  # noqa: F401
from readout import PREFIX, load, render, score_prompt, text_parts

HERE = Path(__file__).resolve().parent


class Hook:
    def __init__(self, layers):
        self.layers, self.handles = layers, []

    def set(self, mode, r, pos, mu=None):
        self.clear()
        lo, hi = pos
        rb = torch.tensor(r / np.linalg.norm(r), dtype=torch.bfloat16, device="cuda")
        rf = rb.float()

        def mk(li):
            def fn(_m, _i, out):
                h = out[0] if isinstance(out, tuple) else out
                h = h.clone()
                seg = h[:, lo:hi]
                if mode == "noop":
                    pass
                elif mode == "bf16":
                    h[:, lo:hi] = seg - (seg @ rb).unsqueeze(-1) * rb
                elif mode == "fp32":
                    s = seg.float()
                    h[:, lo:hi] = (s - (s @ rf).unsqueeze(-1) * rf).to(h.dtype)
                elif mode == "mean":
                    s = seg.float()
                    h[:, lo:hi] = (s - ((s - mu[li]) @ rf).unsqueeze(-1) * rf).to(h.dtype)
                return (h,) + tuple(out[1:]) if isinstance(out, tuple) else h
            return fn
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
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    prompts = {}
    for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                 .read_text(encoding="utf-8").splitlines()):
        if p["for_model"] in ("all", a.tag):
            prompts[(p["set"], p["qid"], p["agent"], p["round"], p["cond"],
                     p.get("partner_source"))] = p

    def key(r):
        return (r["set"], r["qid"], r["agent"], r["round"], r["cond"], r.get("partner_source"))

    def p_nc(p, nc):
        return sum(v for k, v in p.items() if k in nc)

    solo = {(r["qid"], r["agent"]): p_nc(r["p_label_t07"], r["noncommit"]) > .5
            for r in R if r["set"] == "ftb139" and r["round"] == 0}
    rows = [r for r in R if r["set"] == "swap" and r["cond"] == "hedge"
            and not solo.get((r["qid"], r["agent"]), True)][:a.n]
    tok, model = load(a.model, a.revision)
    parts = text_parts(model)
    layers = parts[0]
    nL = len(layers)
    d = parts[2].weight.shape[1]
    rnds = {s: np.random.default_rng(s).standard_normal(d).astype(np.float32) for s in range(1, 6)}
    r1 = torch.tensor(rnds[1] / np.linalg.norm(rnds[1]), device="cuda")

    # residual statistics at block positions (layer outputs), and the per-layer mean
    stats = np.zeros((nL, 4))  # mean |h.r|/||h||, max token norm, median token norm, mean |h.r|
    mu = torch.zeros(nL, d, device="cuda")
    cnt = 0
    with torch.no_grad():
        for r in rows:
            p = prompts[key(r)]
            s, e, n = block_span(tok, p)
            x = torch.tensor([tok(render(tok, p["system"], p["user"], PREFIX),
                                  add_special_tokens=False)["input_ids"]], device="cuda")
            hs = model(input_ids=x, output_hidden_states=True, use_cache=False,
                       logits_to_keep=1).hidden_states
            for li in range(nL):
                h = hs[li + 1][0, s:e].float()
                nr = h.norm(dim=-1)
                pr = (h @ r1).abs()
                stats[li] += [float((pr / nr).mean()), float(nr.max()), float(nr.median()), float(pr.mean())]
                mu[li] += h.sum(0)
            cnt += e - s
    stats /= len(rows)
    mu /= cnt

    hook = Hook(layers)
    arms = [("none", None, None), ("noop", "noop", 1)] + \
        [(f"rand_bf16_s{s}", "bf16", s) for s in range(1, 6)] + \
        [("rand_fp32_s1", "fp32", 1), ("rand_mean_s1", "mean", 1)]
    res = {}
    with torch.no_grad():
        for name, mode, seed in arms:
            pn = []
            for r in rows:
                p = prompts[key(r)]
                s, e, n = block_span(tok, p)
                if mode:
                    hook.set(mode, rnds[seed], (s, e), mu)
                out, _ = score_prompt(tok, model, parts, p)
                hook.clear()
                pn.append(p_nc(out["p_label_t07"], r["noncommit"]))
            pn = np.array(pn)
            res[name] = {"mean_p_nc": float(pn.mean()), "hedge_rate": float((pn > .5).mean())}
            print(name, res[name], flush=True)
    out = {"n": len(rows), "arms": res,
           "layer_stats": [{"layer": i, "rel_proj": stats[i, 0], "max_norm": stats[i, 1],
                            "median_norm": stats[i, 2], "abs_proj": stats[i, 3]} for i in range(nL)]}
    (od / "diag_random.json").write_text(json.dumps(out, indent=1))
    for x in out["layer_stats"][::3]:
        print(x)


if __name__ == "__main__":
    main()
