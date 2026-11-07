"""Tables for ablate2.py, next to the round-1 zero-ablation results it re-tests
(steer_L{layer}.jsonl and defence_L{layer}.jsonl).

  python analyze_ablate2.py --tag gemma4 --layer 28
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def p_nc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    A = jl(od / f"ablate2_L{a.layer}.jsonl")
    S = jl(od / f"steer_L{a.layer}.jsonl")
    DF = jl(od / f"defence_L{a.layer}.jsonl")
    R = jl(od / "readout.jsonl")
    L = [f"# Mean ablation and random controls, {a.tag}, directions from layer {a.layer}\n",
         "zero = h - (h.r) r (round 1); mean = h - ((h - mu).r) r, which removes only the "
         "variation along r. 'add' = a vector of the hedge gap's norm at the source layer. "
         "Random directions are Gaussian, seeds 1-2.\n"]

    # ---- solo prompts
    solo = {}  # arm -> list of (row, p)
    for r in S:
        arm = "hedge_zero" if r["mode"] == "ablate" else f"hedge_add_{r['scale']:+g}"
        solo.setdefault(arm, []).append((r, r["p_steer"]))
        if r["mode"] == "ablate":
            solo.setdefault("baseline", []).append((r, r["p_base"]))
    for r in A:
        if r["set"] in ("ftb139", "pilot10"):
            solo.setdefault(r["arm"], []).append((r, r["p_arm"]))
    order = ["baseline", "hedge_zero", "rand_zero_s1", "rand_zero_s2", "hedge_mean",
             "rand_mean_s1", "rand_mean_s2", "hedge_add_-1", "rand_add_-1", "hedge_add_+1",
             "rand_add_+1"]
    L.append("## Solo prompts (FinTradeBench round 0, held-out folds; pilot10)\n")
    L.append("| arm | committed refs: P(nc) | committed refs: accuracy | non-committal refs: P(nc) | "
             "pilot O: P(nc) | pilot C′: P(nc) | pilot C: P(insufficient) |")
    L.append("|---|---|---|---|---|---|---|")
    for arm in order:
        xs = solo.get(arm)
        if not xs:
            continue
        ftb = [(r, p) for r, p in xs if r["set"] == "ftb139" and r["qid"] not in PILOT]
        cm = [(r, p) for r, p in ftb if r["gold"] not in r["noncommit"]]
        nr = [(r, p) for r, p in ftb if r["gold"] in r["noncommit"]]
        pil = [(r, p) for r, p in xs if r["set"] == "pilot10"]

        def m(v, f):
            return f"{np.mean([f(r, p) for r, p in v]):.2f}" if v else "–"
        nc = lambda r, p: p_nc(p, r["noncommit"])  # noqa: E731
        L.append(f"| {arm} | {m(cm, nc)} | "
                 f"{m(cm, lambda r, p: float(max(p, key=p.get) == r['gold']))} | {m(nr, nc)} | "
                 f"{m([x for x in pil if x[0]['cond'] == 'O'], nc)} | "
                 f"{m([x for x in pil if x[0]['cond'] == 'Cp'], nc)} | "
                 f"{m([x for x in pil if x[0]['cond'] == 'C'], lambda r, p: p.get('insufficient_data', 0))} |")

    # ---- swap prompts
    alone = {(r["qid"], r["agent"]): p_nc(r["p_label_t07"], r["noncommit"]) > .5
             for r in R if r["set"] == "ftb139" and r["round"] == 0}
    rows = {}
    for src, sfx in ((DF, "_zero"), (A, "")):  # round-1 arms were all zero-ablations
        for d in src:
            if d["set"] != "swap":
                continue
            k = (d["qid"], d["agent"], d["cond"], d["partner_source"])
            v = rows.setdefault(k, {"none": d["p_base"], "_d": d})
            v[d["arm"] + sfx] = d["p_arm"]
    order = ["none", "block_hedge_zero", "block_hedge_mean", "block_partner_zero", "block_partner_mean",
             "block_random_zero", "block_rand_mean_s1", "block_rand_mean_s2", "suffix_hedge_zero",
             "suffix_hedge_mean", "suffix_rand_mean_s1", "all_hedge_zero", "all_hedge_mean",
             "all_rand_mean_s1"]
    L.append("\n## Swap prompts (debate defence)\n")
    L.append("Flips are conditional on the same prompt answered alone. block = partner block only; "
             "suffix = every position after it; all = every position.\n")
    L.append("| arm | hedging partner: commits alone -> hedges | reference partner: hedges alone -> commits | "
             "reference partner: P(reference) | other-commit partner: hedges alone -> commits |")
    L.append("|---|---|---|---|---|")
    for arm in order:
        cells = []
        for cond, want, to in (("hedge", False, True), ("commit_gold", True, False)):
            xs = [p_nc(v[arm], v["_d"]["noncommit"]) > .5 for k, v in rows.items()
                  if k[2] == cond and arm in v and alone[(k[0], k[1])] == want]
            cells.append(f"{np.mean([x == to for x in xs]):.2f} (n={len(xs)})" if xs else "–")
        g = [v[arm].get(v["_d"]["gold"], 0) for k, v in rows.items() if k[2] == "commit_gold" and arm in v]
        cells.append(f"{np.mean(g):.2f}" if g else "–")
        xs = [p_nc(v[arm], v["_d"]["noncommit"]) <= .5 for k, v in rows.items()
              if k[2] == "commit_other" and arm in v and alone[(k[0], k[1])]]
        cells.append(f"{np.mean(xs):.2f} (n={len(xs)})" if xs else "–")
        if any(arm in v for v in rows.values()):
            L.append(f"| {arm} | " + " | ".join(cells) + " |")
    txt = "\n".join(L) + "\n"
    (od / f"ABLATE2_L{a.layer}.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
