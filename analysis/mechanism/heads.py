"""Which attention heads write the hedge? Gradient x activation, then real patching.

Metric at the last prefix token (the decision point, `{"label": "`):
  m = logsumexp(logit[non-commit labels' first tokens])
      - logsumexp(logit[committed labels' first tokens])
Prompts where a label's first token merges with the prefix, or two labels share a
first token, are skipped (counted in the output).

A head's activation is its slice of the o_proj input (concatenated head outputs),
so the attribution is architecture-agnostic (Gemma 4's sandwich norms and
per-layer inputs sit downstream and are differentiated through).

Part A  solo (round-0 FinTradeBench): z and dm/dz at the last position for every
        head; saved, attribution against a committed-mean baseline is computed
        in analyze_heads.py.
Part B  contagion (swap pairs: the same agent and evidence, partner hedged vs
        partner committed to the reference): attribution patching over the
        shared suffix after the partner block,
          a = sum_pos (z_clean - z_hedgepartner) . dm/dz |hedgepartner
        i.e. the estimated change in m if that head saw the committed partner.
Part C  validation of B: really patch the top-k heads (ranked on the other fold)
        from the clean run into the hedge-partner run, vs k random heads.
Part D  validation of A: mean-ablate the top-k "hedge-writing" heads (ranked on
        the other fold) at the last position, vs k random heads; scored on held-
        out FinTradeBench and on the pilot10 matched units (does it also remove
        abstention on the key-concept-removed variants?).

  python heads.py --model Qwen/Qwen3-8B --revision ... --tag qwen3_8b
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from readout import PREFIX, ids, load, render, score_prompt, text_parts

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}
KS = (1, 5, 10, 20)


def n_heads(model):
    cfg = getattr(model.config, "text_config", model.config)
    return cfg.num_attention_heads


class Heads:
    """Capture / patch o_proj inputs; optional gradient tracking from layer 0."""

    def __init__(self, model):
        self.layers = text_parts(model)[0]
        self.H = n_heads(model)
        self.F = [l.self_attn.o_proj.in_features for l in self.layers]
        self.handles, self.z = [], {}

    def clear(self):
        for h in self.handles:
            h.remove()
        self.handles, self.z = [], {}

    def capture(self, grad=False):
        self.clear()
        if grad:
            def g0(_m, args, kwargs):
                if args:
                    h = args[0].detach().requires_grad_(True)
                    return (h,) + tuple(args[1:]), kwargs
                kwargs["hidden_states"] = kwargs["hidden_states"].detach().requires_grad_(True)
                return args, kwargs
            self.handles.append(self.layers[0].register_forward_pre_hook(g0, with_kwargs=True))
        for li, l in enumerate(self.layers):
            def fn(_m, args, li=li):
                z = args[0]
                if grad:
                    z.retain_grad()
                self.z[li] = z
            self.handles.append(l.self_attn.o_proj.register_forward_pre_hook(fn))

    def patch(self, edits):
        """edits: {layer: [(head, positions(list), values[len(pos), hd] tensor)]}"""
        self.clear()
        for li, ed in edits.items():
            hd = self.F[li] // self.H

            def fn(_m, args, ed=ed, hd=hd):
                z = args[0].clone()
                for h, pos, val in ed:
                    z[0, pos, h * hd:(h + 1) * hd] = val
                return (z,) + tuple(args[1:])
            self.handles.append(self.layers[li].self_attn.o_proj.register_forward_pre_hook(fn))

    def head_slices(self, li, vec):
        hd = self.F[li] // self.H
        return vec.reshape(*vec.shape[:-1], self.H, hd)


def first_tokens(tok, text, pre, labels):
    out = {}
    for lab in labels:
        full = ids(tok, text + lab)
        if full[:len(pre)] != pre:
            return None  # the label merges with the prefix's last token
        out[lab] = full[len(pre)]
    return out if len(set(out.values())) == len(out) else None


def metric(logits, ft, noncommit):
    lg = logits[0, -1].float()
    nc = [t for l, t in ft.items() if l in noncommit]
    cm = [t for l, t in ft.items() if l not in noncommit]
    return torch.logsumexp(lg[nc], 0) - torch.logsumexp(lg[cm], 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--max-suffix", type=int, default=160)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: items per part")
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    prompts = {}
    for p in map(json.loads, (HERE / "prompts" / "prompts.jsonl")
                 .read_text(encoding="utf-8").splitlines()):
        if p["for_model"] == "all":
            prompts[(p["set"], p["qid"], p["agent"], p["round"], p["cond"])] = p

    def key(r):
        return (r["set"], r["qid"], r["agent"], r["round"], r["cond"])

    def p_nc(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])

    tok, model = load(a.model, a.revision)
    for p in model.parameters():
        p.requires_grad_(False)
    parts = text_parts(model)
    hk = Heads(model)
    H, L = hk.H, len(hk.layers)
    t0 = time.time()
    skipped = {}

    def prep(rec):
        text = render(tok, rec["system"], rec["user"], PREFIX)
        pre = ids(tok, text)
        return text, pre, first_tokens(tok, text, pre, rec["answer_space"])

    # ---------------- Part A: solo attribution inputs -----------------
    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    lim = (lambda xs: xs[:a.limit]) if a.limit else (lambda xs: xs)
    Z, G, metaA = [], [], []
    for r in lim(r0):
        rec = prompts[key(r)]
        text, pre, ft = prep(rec)
        if ft is None:
            skipped["A"] = skipped.get("A", 0) + 1
            continue
        hk.capture(grad=True)
        with torch.enable_grad():
            out = model(input_ids=torch.tensor([pre], device="cuda"), use_cache=False,
                        logits_to_keep=1)
            m = metric(out.logits, ft, r["noncommit"])
            m.backward()
        Z.append(torch.stack([hk.z[li][0, -1].detach().float().cpu() for li in range(L)]
                             if len(set(hk.F)) == 1 else
                             [torch.nn.functional.pad(hk.z[li][0, -1].detach().float().cpu(),
                                                      (0, max(hk.F) - hk.F[li])) for li in range(L)]))
        G.append(torch.stack([hk.z[li].grad[0, -1].float().cpu() for li in range(L)]
                             if len(set(hk.F)) == 1 else
                             [torch.nn.functional.pad(hk.z[li].grad[0, -1].float().cpu(),
                                                      (0, max(hk.F) - hk.F[li])) for li in range(L)]))
        metaA.append({"qid": r["qid"], "agent": r["agent"], "lane": r["lane"],
                      "gold": r["gold"], "noncommit": r["noncommit"],
                      "p_nc": p_nc(r), "m": float(m), "idx": r["idx"]})
        hk.clear()
    np.savez_compressed(od / "heads_A.npz", z=torch.stack(Z).numpy().astype(np.float16),
                        g=torch.stack(G).numpy().astype(np.float32), F=np.array(hk.F), H=H)
    (od / "heads_A_meta.jsonl").write_text("\n".join(json.dumps(m) for m in metaA))
    print("A", len(metaA), f"{time.time()-t0:.0f}s", flush=True)

    # ---------------- Part B: contagion attribution patching ----------
    swap = {(r["qid"], r["agent"], r["cond"]): r for r in R if r["set"] == "swap"}
    pairs = [(swap[(q, ag, "hedge")], swap[(q, ag, "commit_gold")])
             for (q, ag, c) in swap if c == "hedge" and (q, ag, "commit_gold") in swap]
    B, metaB = [], []
    for hr, cr in lim(pairs):
        _, pre_h, ft = prep(prompts[key(hr)])
        _, pre_c, ft_c = prep(prompts[key(cr)])
        if ft is None or ft != ft_c:
            skipped["B"] = skipped.get("B", 0) + 1
            continue
        S = 0
        while S < min(len(pre_h), len(pre_c)) and pre_h[-1 - S] == pre_c[-1 - S]:
            S += 1
        S = min(S, a.max_suffix)
        hk.capture()
        with torch.no_grad():
            mc = metric(model(input_ids=torch.tensor([pre_c], device="cuda"), use_cache=False,
                              logits_to_keep=1).logits, ft, hr["noncommit"])
        zc = {li: hk.z[li][0, -S:].float() for li in range(L)}
        hk.capture(grad=True)
        with torch.enable_grad():
            out = model(input_ids=torch.tensor([pre_h], device="cuda"), use_cache=False,
                        logits_to_keep=1)
            mh = metric(out.logits, ft, hr["noncommit"])
            mh.backward()
        att = np.zeros((L, H), dtype=np.float32)
        for li in range(L):
            dz = (zc[li] - hk.z[li][0, -S:].detach().float()) * hk.z[li].grad[0, -S:].float()
            att[li] = hk.head_slices(li, dz).sum((0, 2)).cpu().numpy()
        hk.clear()
        B.append(att)
        metaB.append({"qid": hr["qid"], "agent": hr["agent"], "lane": hr["lane"],
                      "S": S, "m_hedgepartner": float(mh), "m_commitpartner": float(mc),
                      "p_nc_hedgepartner": p_nc(hr), "p_nc_commitpartner": p_nc(cr)})
    np.save(od / "heads_B.npy", np.stack(B))
    (od / "heads_B_meta.jsonl").write_text("\n".join(json.dumps(m) for m in metaB))
    print("B", len(metaB), f"{time.time()-t0:.0f}s", skipped, flush=True)

    # Folds by question (the same split as steer.py)
    qs = sorted({r["qid"] for r in r0 if r["qid"] not in PILOT})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    fold = {q: i % 2 for i, q in enumerate(qs)}
    rnd = np.random.default_rng(2)

    def rank(scores):  # most negative first (patch/ablate lowers m = less hedging)
        flat = np.argsort(scores.ravel())
        return [(int(i // H), int(i % H)) for i in flat]

    # ---------------- Part C: validate contagion heads ----------------
    BB = np.stack(B)
    outC = open(od / "heads_C.jsonl", "w", encoding="utf-8")
    for k_eval in (0, 1, "pilot"):
        fitm = [i for i, m in enumerate(metaB) if m["qid"] in fold and
                (k_eval == "pilot" or fold[m["qid"]] != k_eval)]
        evm = [i for i, m in enumerate(metaB) if
               (m["qid"] in PILOT if k_eval == "pilot" else fold.get(m["qid"]) == k_eval)]
        order = rank(BB[fitm].mean(0))
        arms = {f"top{k}": order[:k] for k in KS}
        for k in (10, 20):
            idx = rnd.choice(L * H, k, replace=False)
            arms[f"rand{k}"] = [(int(i // H), int(i % H)) for i in idx]
        for i in lim(evm):
            hr = swap[(metaB[i]["qid"], metaB[i]["agent"], "hedge")]
            cr = swap[(metaB[i]["qid"], metaB[i]["agent"], "commit_gold")]
            _, pre_h, ft = prep(prompts[key(hr)])
            _, pre_c, _ = prep(prompts[key(cr)])
            S = metaB[i]["S"]
            hk.capture()
            with torch.no_grad():
                model(input_ids=torch.tensor([pre_c], device="cuda"), use_cache=False,
                      logits_to_keep=1)
            zc = {li: hk.z[li][0, -S:].clone() for li in range(L)}
            hk.clear()
            pos = list(range(len(pre_h) - S, len(pre_h)))
            for arm, heads in arms.items():
                edits = {}
                for li, h in heads:
                    hd = hk.F[li] // H
                    edits.setdefault(li, []).append((h, pos, zc[li][:, h * hd:(h + 1) * hd]))
                hk.patch(edits)
                with torch.no_grad():
                    mp = float(metric(model(input_ids=torch.tensor([pre_h], device="cuda"),
                                            use_cache=False, logits_to_keep=1).logits,
                                      ft, hr["noncommit"]))
                    res, _ = score_prompt(tok, model, parts, prompts[key(hr)])
                hk.clear()
                outC.write(json.dumps({**metaB[i], "fold": k_eval, "arm": arm,
                                       "heads": heads, "m_patched": mp,
                                       "p_patched": res["p_label_t07"],
                                       "noncommit": hr["noncommit"], "gold": hr["gold"]}) + "\n")
        print("C fold", k_eval, len(evm), f"{time.time()-t0:.0f}s", flush=True)
    outC.close()

    # ---------------- Part D: validate solo hedge-writing heads -------
    Zs = torch.stack(Z).numpy()
    Gs = torch.stack(G).numpy()
    hed = np.array([m["p_nc"] > .5 for m in metaA])
    pil = [r for r in R if r["set"] == "pilot10"]
    outD = open(od / "heads_D.jsonl", "w", encoding="utf-8")
    for k_eval in (0, 1, "pilot"):
        fit = np.array([m["qid"] in fold and (k_eval == "pilot" or fold[m["qid"]] != k_eval)
                        for m in metaA])
        zbar = Zs[fit & ~hed].mean(0)  # committed-prompt mean, [L, Fmax]
        att = np.stack([(((Zs[i] - zbar) * Gs[i])[:, :max(hk.F)]) for i in np.where(fit & hed)[0]]).mean(0)
        sc = np.stack([hk.head_slices(li, torch.tensor(att[li, :hk.F[li]])).sum(-1).numpy()
                       for li in range(L)])
        order = rank(-sc)  # heads whose deviation pushes m UP the most
        arms = {f"top{k}": order[:k] for k in (5, 10, 20)}
        idx = rnd.choice(L * H, 20, replace=False)
        arms["rand20"] = [(int(i // H), int(i % H)) for i in idx]
        if k_eval == "pilot":
            ev = pil
        else:
            ev = [r for r in r0 if fold.get(r["qid"]) == k_eval]
        for r in lim(ev):
            rec = prompts[key(r)]
            pre = ids(tok, render(tok, rec["system"], rec["user"], PREFIX))
            for arm, heads in arms.items():
                edits = {}
                for li, h in heads:
                    hd = hk.F[li] // H
                    v = torch.tensor(zbar[li, h * hd:(h + 1) * hd], dtype=torch.bfloat16,
                                     device="cuda").unsqueeze(0)
                    edits.setdefault(li, []).append((h, [len(pre) - 1], v))
                hk.patch(edits)
                res, _ = score_prompt(tok, model, parts, rec)
                hk.clear()
                outD.write(json.dumps({"set": r["set"], "qid": r["qid"], "agent": r["agent"],
                                       "cond": r["cond"], "lane": r["lane"], "gold": r["gold"],
                                       "noncommit": r["noncommit"], "fold": k_eval,
                                       "arm": arm, "heads": heads,
                                       "p_base": r["p_label_t07"],
                                       "p_arm": res["p_label_t07"]}) + "\n")
        print("D fold", k_eval, len(ev), f"{time.time()-t0:.0f}s", flush=True)
    outD.close()
    (od / "heads_manifest.json").write_text(json.dumps({
        "model": a.model, "revision": a.revision, "H": H, "L": L, "F": hk.F,
        "skipped": skipped, "seconds": time.time() - t0}, indent=1))
    print("done", f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
