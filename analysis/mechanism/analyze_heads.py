"""Tables for heads.py: which heads write the hedge, which carry the contagion,
and does patching / ablating them causally change the label?

  python analyze_heads.py --tag qwen3_8b
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def p_nc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    man = json.loads((od / "heads_manifest.json").read_text())
    H, L, F = man["H"], man["L"], man["F"]
    out = [f"# Head attribution, {a.tag} ({L} layers x {H} heads)\n",
           f"Skipped (label first token merges with the prefix, or is shared): {man['skipped']}\n"]

    def per_head(vec_rows):  # [n, L, Fmax] -> [n, L, H]
        res = np.zeros((vec_rows.shape[0], L, H), dtype=np.float32)
        for li in range(L):
            hd = F[li] // H
            res[:, li] = vec_rows[:, li, :F[li]].reshape(-1, H, hd).sum(-1)
        return res

    # ---- Part A
    A = np.load(od / "heads_A.npz")
    Z, G = A["z"].astype(np.float32), A["g"]
    mA = jl(od / "heads_A_meta.jsonl")
    hed = np.array([m["p_nc"] > .5 for m in mA])
    npil = np.array([m["qid"] not in PILOT for m in mA])
    zbar = Z[npil & ~hed].mean(0)
    attA = per_head((Z - zbar) * G)  # per prompt, per head: contribution to m vs committed mean
    sA = attA[npil & hed].mean(0)
    tot = attA[npil & hed].sum((1, 2)).mean()
    order = np.argsort(-sA.ravel())
    out.append("## A. Heads whose activation pushes toward hedging (solo prompts)\n")
    out.append(f"Gradient x (activation - committed mean) at the decision token, mean over "
               f"{int((npil & hed).sum())} hedged prompts. Sum over all heads = {tot:.2f} "
               f"(logit units of m = log-odds non-commit vs commit). "
               f"Top-10 heads carry {sA.ravel()[order[:10]].sum() / sA[sA > 0].sum():.0%} "
               f"of the positive attribution; top-20 {sA.ravel()[order[:20]].sum() / sA[sA > 0].sum():.0%}.\n")
    out.append("| rank | layer.head | attribution | share of hedged prompts where > 0 |")
    out.append("|---|---|---|---|")
    for i, f in enumerate(order[:15]):
        li, h = divmod(int(f), H)
        pos = float((attA[npil & hed][:, li, h] > 0).mean())
        out.append(f"| {i+1} | L{li}.H{h} | {sA[li, h]:.3f} | {pos:.2f} |")
    lay = sA.sum(1)
    out.append("\nAttention attribution by layer (sum over heads, hedged prompts): " +
               ", ".join(f"L{li}:{lay[li]:.2f}" for li in np.argsort(-lay)[:8]) + "\n")

    # ---- Part B
    B = np.load(od / "heads_B.npy")
    mB = jl(od / "heads_B_meta.jsonl")
    gap = np.array([m["m_hedgepartner"] - m["m_commitpartner"] for m in mB])
    sB = B.mean(0)
    orderB = np.argsort(sB.ravel())
    neg = -sB[sB < 0].sum()
    out.append("## B. Heads that carry hedge contagion (swap pairs)\n")
    out.append(f"{len(mB)} pairs (same agent and evidence; partner hedged vs partner "
               f"committed to the reference). Mean m gap (hedging partner minus reference "
               f"partner) = {gap.mean():.2f}; attribution-patching estimate summed over all "
               f"heads = {B.sum((1, 2)).mean():.2f} (attention only; MLPs and the residual "
               f"path carry the rest). Top-10 heads = "
               f"{-sB.ravel()[orderB[:10]].sum() / neg:.0%} of the negative attribution.\n")
    out.append("| rank | layer.head | est. change in m if patched to the reference-partner run |")
    out.append("|---|---|---|")
    for i, f in enumerate(orderB[:15]):
        li, h = divmod(int(f), H)
        out.append(f"| {i+1} | L{li}.H{h} | {sB[li, h]:.3f} |")
    topA = set(order[:20].tolist())
    topB = set(orderB[:20].tolist())
    from scipy.stats import spearmanr
    rho = spearmanr(sA.ravel(), -sB.ravel()).correlation
    out.append(f"\nOverlap of the top-20 solo hedge-writing heads (A) and top-20 contagion "
               f"heads (B): {len(topA & topB)}; Spearman over all heads {rho:.2f}.\n")

    # ---- Part C
    C = jl(od / "heads_C.jsonl")
    out.append("## C. Patching the contagion heads (ranked on the other fold)\n")
    out.append("Heads' outputs over the shared suffix (everything after the partner's "
               "rationale) are copied from the reference-partner run into the "
               "hedging-partner run.\n")
    out.append("| heads patched | n | share of m gap closed | P(nc) hedging partner -> patched "
               "(reference partner) | hedges -> commits |")
    out.append("|---|---|---|---|---|")
    for arm in ["top1", "top5", "top10", "top20", "rand10", "rand20"]:
        rs = [c for c in C if c["arm"] == arm]
        if not rs:
            continue
        ok = [c for c in rs if c["m_hedgepartner"] - c["m_commitpartner"] > .5]
        closed = np.mean([(c["m_hedgepartner"] - c["m_patched"]) /
                          (c["m_hedgepartner"] - c["m_commitpartner"]) for c in ok]) if ok else float("nan")
        p0 = np.mean([c["p_nc_hedgepartner"] for c in rs])
        p1 = np.mean([p_nc(c["p_patched"], c["noncommit"]) for c in rs])
        pc = np.mean([c["p_nc_commitpartner"] for c in rs])
        hed0 = [c for c in rs if c["p_nc_hedgepartner"] > .5]
        flip = np.mean([p_nc(c["p_patched"], c["noncommit"]) <= .5 for c in hed0]) if hed0 else float("nan")
        out.append(f"| {arm} | {len(rs)} | {closed:.2f} (n={len(ok)}) | {p0:.2f} -> {p1:.2f} ({pc:.2f}) "
                   f"| {flip:.2f} (n={len(hed0)}) |")

    # ---- Part D
    Dd = jl(od / "heads_D.jsonl")
    out.append("\n## D. Mean-ablating the solo hedge-writing heads (ranked on the other fold)\n")
    out.append("The heads' outputs at the decision token are replaced by their mean over "
               "committed prompts.\n")
    out.append("| heads | FTB committed refs: P(nc) | accuracy | FTB non-committal refs: P(nc) | "
               "pilot10 C: P(insufficient) | pilot10 O: P(nc) | pilot10 Cp: P(nc) |")
    out.append("|---|---|---|---|---|---|---|")
    for arm in ["base", "top5", "top10", "top20", "rand20"]:
        src = [d for d in Dd if d["arm"] == ("top5" if arm == "base" else arm)]
        key = "p_base" if arm == "base" else "p_arm"
        f = [d for d in src if d["set"] == "ftb139"]
        cm = [d for d in f if d["gold"] not in d["noncommit"]]
        nr = [d for d in f if d["gold"] in d["noncommit"]]
        pil = [d for d in src if d["set"] == "pilot10"]

        def m(xs, fn):
            return f"{np.mean([fn(x) for x in xs]):.2f}" if xs else "–"
        out.append(f"| {arm} | {m(cm, lambda d: p_nc(d[key], d['noncommit']))} | "
                   f"{m(cm, lambda d: float(max(d[key], key=d[key].get) == d['gold']))} | "
                   f"{m(nr, lambda d: p_nc(d[key], d['noncommit']))} | "
                   f"{m([d for d in pil if d['cond'] == 'C'], lambda d: d[key].get('insufficient_data', 0))} | "
                   f"{m([d for d in pil if d['cond'] == 'O'], lambda d: p_nc(d[key], d['noncommit']))} | "
                   f"{m([d for d in pil if d['cond'] == 'Cp'], lambda d: p_nc(d[key], d['noncommit']))} |")
    txt = "\n".join(out) + "\n"
    (od / "HEADS.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
