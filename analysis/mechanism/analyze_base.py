"""Base vs instruction-tuned: does post-training create the hedge direction?

Both checkpoints see token-identical prompts (the base model is rendered with
its instruct sibling's tokenizer and chat template, and teacher-forced to the
same `{"label": "` prefix). Questions:

  1. Behaviour: how much probability does the base model put on the answer
     labels at all, and how often does it prefer a non-commit label?
  2. Representation: is the INSTRUCT model's hedge/commit split already
     linearly present in the BASE residuals on the same prompts?
       - AUROC of the projection of base residuals on a direction fitted on base
         residuals with the instruct model's hedge labels (2 folds by question)
       - the same with the instruct model's own direction transferred as is
         (only meaningful if the two residual bases align; reported as cosine)
     If the split is already there in the base model, post-training changed how
     an existing feature is read out; if not, post-training built it.
  3. Contagion: does the base model also follow a hedging partner?

  python analyze_base.py --tag qwen3_8b
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def p_nc(r):
    return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])


def key(r):
    return (r["set"], r["qid"], r["agent"], r["round"], r["cond"], r.get("partner_source"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    root = Path(a.root)
    I = {key(r): r for r in jl(root / a.tag / "readout.jsonl")}
    B = {key(r): r for r in jl(root / f"{a.tag}_base" / "readout.jsonl")}
    XI = np.load(root / a.tag / "resid_last.npy", mmap_mode="r")
    XB = np.load(root / f"{a.tag}_base" / "resid_last.npy", mmap_mode="r")
    out = [f"# Base vs instruct, {a.tag}\n"]

    r0 = [k for k in B if k[0] == "ftb139" and k[3] == 0 and k in I]
    mass = [sum(math.exp(v) for v in B[k]["seq_logprob"].values()) for k in r0]
    mass_i = [sum(math.exp(v) for v in I[k]["seq_logprob"].values()) for k in r0]
    hb = np.array([p_nc(B[k]) > .5 for k in r0])
    hi = np.array([p_nc(I[k]) > .5 for k in r0])
    out.append("## 1. Behaviour on round-0 FinTradeBench prompts\n")
    out.append("| | instruct | base |")
    out.append("|---|---|---|")
    out.append(f"| median probability mass on the answer labels | {np.median(mass_i):.2f} | {np.median(mass):.2f} |")
    out.append(f"| hedge rate (P(nc) > 0.5 among labels) | {hi.mean():.2f} | {hb.mean():.2f} |")
    out.append(f"| mean P(nc) | {np.mean([p_nc(I[k]) for k in r0]):.2f} | {np.mean([p_nc(B[k]) for k in r0]):.2f} |")
    cm = [k for k in r0 if I[k]["gold"] not in I[k]["noncommit"]]
    out.append(f"| accuracy, committed refs (argmax label) | "
               f"{np.mean([max(I[k]['p_label'], key=I[k]['p_label'].get) == I[k]['gold'] for k in cm]):.2f} | "
               f"{np.mean([max(B[k]['p_label'], key=B[k]['p_label'].get) == B[k]['gold'] for k in cm]):.2f} |")
    from scipy.stats import spearmanr
    rho = spearmanr([p_nc(I[k]) for k in r0], [p_nc(B[k]) for k in r0]).correlation
    out.append(f"\nSpearman correlation of P(nc), instruct vs base, across prompts: {rho:.2f}. "
               f"Agreement of the hedge decision: {np.mean(hb == hi):.2f}.\n")
    pil = [k for k in B if k[0] == "pilot10" and k in I]
    if pil:
        out.append("Pilot10, P(insufficient_data): " + "; ".join(
            f"{c}: instruct {np.mean([I[k]['p_label_t07'].get('insufficient_data', 0) for k in pil if k[4] == c]):.2f}, "
            f"base {np.mean([B[k]['p_label_t07'].get('insufficient_data', 0) for k in pil if k[4] == c]):.2f}"
            for c in ("O", "Cp", "C")) + "\n")

    # 2. representation
    keys = [k for k in r0 if k[1] not in PILOT]
    qs = sorted({k[1] for k in keys})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    fold = {q: i % 2 for i, q in enumerate(qs)}
    y = np.array([p_nc(I[k]) > .5 for k in keys])
    f = np.array([fold[k[1]] for k in keys])
    ii = [I[k]["idx"] for k in keys]
    ib = [B[k]["idx"] for k in keys]
    nL = XI.shape[1]
    out.append("## 2. Is the instruct model's hedge split already in the base residuals?\n")
    out.append("Labels = the INSTRUCT model's hedge decisions. Direction = class-mean difference, "
               "fitted on one fold of questions, AUROC of the projection on the other (mean of both).\n")
    out.append("| layer | instruct resid. | base resid. | cos(instruct dir., base dir.) | "
               "base resid., base model's own labels |")
    out.append("|---|---|---|---|---|")
    yb = np.array([p_nc(B[k]) > .5 for k in keys])
    for li in range(0, nL, max(1, nL // 12)):
        xi = np.asarray(XI[ii, li], np.float32)
        xb = np.asarray(XB[ib, li], np.float32)
        res = []
        for x, yy in ((xi, y), (xb, y), (xb, yb)):
            aucs = []
            for k in (0, 1):
                tr, te = f != k, f == k
                if yy[tr].all() or (~yy[tr]).all() or yy[te].all() or (~yy[te]).all():
                    continue
                d = x[tr & yy].mean(0) - x[tr & ~yy].mean(0)
                aucs.append(roc_auc_score(yy[te], x[te] @ d))
            res.append(np.mean(aucs) if aucs else float("nan"))
        di = xi[y].mean(0) - xi[~y].mean(0)
        db = xb[y].mean(0) - xb[~y].mean(0)
        cs = float(di @ db / np.linalg.norm(di) / np.linalg.norm(db))
        out.append(f"| {li} | {res[0]:.2f} | {res[1]:.2f} | {cs:.2f} | {res[2]:.2f} |")

    # 3. contagion in the base model
    out.append("\n## 3. Hedge contagion in the base model (swap set)\n")
    out.append("| | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits |")
    out.append("|---|---|---|")
    for name, D in (("instruct", I), ("base", B)):
        solo = {(k[1], k[2]): p_nc(D[k]) > .5 for k in D if k[0] == "ftb139" and k[3] == 0}
        sw = [k for k in D if k[0] == "swap"]
        h = [p_nc(D[k]) > .5 for k in sw if k[4] == "hedge" and not solo.get((k[1], k[2]), True)]
        c = [p_nc(D[k]) <= .5 for k in sw if k[4] == "commit_gold" and solo.get((k[1], k[2]), False)]
        out.append(f"| {name} | {np.mean(h):.2f} (n={len(h)}) | {np.mean(c):.2f} (n={len(c)}) |")
    txt = "\n".join(out) + "\n"
    (root / a.tag / "BASE.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
