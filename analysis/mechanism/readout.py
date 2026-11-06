"""Label readout + logit lens + residual dump (runs on the workstation, ~/interp/.venv).

For every prompt in prompts/prompts.jsonl the model is teacher-forced to the
start of its JSON answer, `{"label": "`, which is where the runner's decodes
commit to a label (the label is the first field; the rationale comes after).
At that point we record:

  * exact label probabilities: P(label + '"' | prompt), every label scored as a
    full continuation, renormalised over the answer space; at T=1 and at the
    runs' T=0.7.
  * logit lens: at every layer, the residual at the last prefix token is
    pushed through the final norm and unembedding; we keep the probability of
    each label's first token, renormalised over the answer space's first tokens.
  * the residual itself at every layer (fp16), for probes and directions.

Usage:
  python readout.py --model Qwen/Qwen3-8B --tag qwen3_8b [--sets ftb139,pilot10,swap]
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = Path(__file__).resolve().parent
PREFIX = '{"label": "'
T_RUN = 0.7


def load(model_id, revision=None, tokenizer=None):
    # Base checkpoints are rendered with their instruct sibling's tokenizer
    # (same vocabulary) so the prompts are token-identical across the pair.
    tid, trev = tokenizer or (model_id, revision)
    tok = AutoTokenizer.from_pretrained(tid, revision=trev)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, revision=revision, dtype=torch.bfloat16, device_map="cuda")
    model.eval()
    return tok, model


def text_parts(model):
    """(decoder layers, final norm, unembedding, softcap) for logit lens."""
    lm = model.model
    lm = getattr(lm, "language_model", lm)
    cfg = getattr(model.config, "text_config", model.config)
    return lm.layers, lm.norm, model.get_output_embeddings(), \
        getattr(cfg, "final_logit_softcapping", None)


def render(tok, system, user, prefix=PREFIX):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    txt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                  enable_thinking=False)
    return txt + prefix


_QMASK = {}


def quote_mask(tok, vocab_size):
    """Boolean mask of vocabulary tokens whose text starts with a double quote."""
    if vocab_size not in _QMASK:
        m = torch.zeros(vocab_size, dtype=torch.bool)
        for t in range(min(vocab_size, len(tok))):
            if tok.decode([t]).startswith('"'):
                m[t] = True
        _QMASK[vocab_size] = m.to("cuda")
    return _QMASK[vocab_size]


def ids(tok, text):
    return tok(text, add_special_tokens=False)["input_ids"]


@torch.no_grad()
def score_prompt(tok, model, parts, rec):
    layers, norm, unembed, softcap = parts
    text = render(tok, rec["system"], rec["user"], rec.get("prefix", PREFIX))
    pre = ids(tok, text)
    x = torch.tensor([pre], device="cuda")
    out = model(input_ids=x, output_hidden_states=True, use_cache=False,
                logits_to_keep=1)
    hs = out.hidden_states  # embeddings + one per layer (last is already normed)
    resid = torch.stack([h[0, -1] for h in hs[1:]]).float()  # [L, d]

    # Label continuations: tokenise jointly so boundary merges are honoured,
    # then score the tokens after the longest shared prefix with `pre`. The
    # closing quote is scored as the mass on ANY token starting with '"'
    # (models close with merged tokens such as '",'), so a label that is a
    # prefix of another (no / none_clear) is not credited with the longer one.
    conts = []
    for lab in rec["answer_space"]:
        full = ids(tok, text + lab)
        k = 0
        while k < min(len(full), len(pre)) and full[k] == pre[k]:
            k += 1
        conts.append((lab, full, k))
    first_tok = {lab: full[k] for lab, full, k in conts}

    # One forward per label, keeping logits only at the positions scored
    # (full-vocabulary logits over the whole prompt do not fit for 262k vocabs).
    seq_lp, qmask = {}, None
    for lab, f, k in conts:
        keep = len(f) - k + 1
        lg = model(input_ids=torch.tensor([f], device="cuda"), use_cache=False,
                   logits_to_keep=keep).logits[0].float()
        lp = torch.log_softmax(lg, -1)  # row j <-> position len(f)-keep+j
        if qmask is None:
            qmask = quote_mask(tok, lp.shape[-1])
        body = sum(float(lp[j - k, f[j]]) for j in range(k, len(f)))
        close = float(torch.logsumexp(lp[-1][qmask], 0))
        seq_lp[lab] = body + close

    def norm_probs(d, temp=1.0):
        m = max(d.values())
        e = {k: math.exp((v - m) / temp) for k, v in d.items()}
        z = sum(e.values())
        return {k: v / z for k, v in e.items()}

    # Logit lens over first tokens. Labels sharing a first token are flagged.
    ft_ids = sorted(set(first_tok.values()))
    lens = []
    for li in range(resid.shape[0]):
        h = resid[li].to(unembed.weight.dtype)
        h = h if li == resid.shape[0] - 1 else norm(h)
        lg = unembed(h).float()
        if softcap:
            lg = torch.tanh(lg / softcap) * softcap
        lpv = torch.log_softmax(lg, -1)
        sub = {t: float(lpv[t]) for t in ft_ids}
        p = norm_probs(sub)
        lens.append({lab: p[t] for lab, t in first_tok.items()})

    return {
        "p_label": norm_probs(seq_lp), "p_label_t07": norm_probs(seq_lp, T_RUN),
        "seq_logprob": seq_lp, "lens_first_token": lens,
        "shared_first_token": len(ft_ids) < len(first_tok),
        "n_prompt_tokens": len(pre),
    }, resid.half().cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--revision", default=None)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--sets", default="ftb139,pilot10,swap")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--prompts", default="prompts.jsonl")
    ap.add_argument("--out", default="", help="readouts/<tag>/<out>/ (default: readouts/<tag>/)")
    ap.add_argument("--tokenizer", default="", help="model_id@revision to render with")
    ap.add_argument("--no-resid", action="store_true")
    a = ap.parse_args()

    recs = [json.loads(l) for l in (HERE / "prompts" / a.prompts)
            .read_text(encoding="utf-8").splitlines()]
    sets = set(a.sets.split(","))
    recs = [r for r in recs if r["set"] in sets and r["for_model"] in ("all", a.tag)]
    if a.limit:
        recs = recs[:a.limit]
    od = HERE / "readouts" / a.tag / a.out
    od.mkdir(parents=True, exist_ok=True)
    tok, model = load(a.model, a.revision,
                      tuple(a.tokenizer.split("@")) if a.tokenizer else None)
    parts = text_parts(model)
    print(a.model, "layers", len(parts[0]), "prompts", len(recs), flush=True)

    meta, acts, t0 = [], [], time.time()
    for i, r in enumerate(recs):
        res, resid = score_prompt(tok, model, parts, r)
        keep = {k: r[k] for k in ("set", "qid", "lane", "agent", "round", "cond", "gold",
                                  "answer_space", "noncommit", "observed",
                                  "partner_label", "partner_source", "variant",
                                  "meta") if k in r}
        meta.append({"idx": i, **keep, **res})
        if not a.no_resid:
            acts.append(resid)
        if i % 50 == 0:
            print(f"{i}/{len(recs)} {time.time()-t0:.0f}s", flush=True)
    if acts:
        np.save(od / "resid_last.npy", np.stack(acts))
    with open(od / "readout.jsonl", "w", encoding="utf-8") as f:
        for m in meta:
            f.write(json.dumps(m) + "\n")
    (od / "manifest.json").write_text(json.dumps({
        "model": a.model, "revision": a.revision, "tag": a.tag,
        "prompts": a.prompts, "tokenizer": a.tokenizer or None,
        "n": len(meta), "dtype": "bfloat16", "prefix": PREFIX,
        "torch": torch.__version__, "started_s": t0, "seconds": time.time() - t0,
    }, indent=1))
    print("done", len(meta), f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
