"""Layer sweep: our hedge direction vs the paper's confidence direction.

Kumaran et al. (Nat. Mach. Intell. 2026) build a confidence steering vector from
trials where the model picked a real option correctly, contrasting high- and
low-margin trials (margin = P(best real option) - P(abstain)). Here: round-0
FinTradeBench prompts whose reference is committed and whose argmax label is the
reference; margin = max committed P - P(non-commit) at T=1; high = top third,
low = bottom third. That is a "how sure, given it commits" axis, while the hedge
direction is "hedged vs committed".

Both are fitted per layer on one half of the questions and added at that single
layer to prompts of the other half, at EQUAL norm (one hedge gap: the distance
between the hedged and committed class means at that layer), with sign +1/-1.
Positive confidence steering should reduce hedging if hedging is low confidence.
Also scored: the pilot10 matched units (directions fitted on all non-pilot
questions).

  python sweep.py --model ... --tag qwen3_8b --stride 4 --n-eval 100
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
    ap.add_argument("--stride", type=int, default=4)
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

    r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
    pool = [r for r in r0 if r["qid"] not in PILOT]
    qs = sorted({r["qid"] for r in pool})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    folds = [set(qs[::2]), set(qs[1::2])]
    nL = X.shape[1]
    layers_ix = list(range(2, nL, a.stride))

    def dirs(rows, li):
        x = np.asarray(X[[r["idx"] for r in rows], li], dtype=np.float32)
        hed = np.array([p_nc(r) > .5 for r in rows])
        gap = x[hed].mean(0) - x[~hed].mean(0)
        ok = [i for i, r in enumerate(rows) if r["gold"] not in r["noncommit"]
              and max(r["p_label"], key=r["p_label"].get) == r["gold"]]
        marg = np.array([max(v for k, v in rows[i]["p_label"].items()
                             if k not in rows[i]["noncommit"]) - p_nc(rows[i], "p_label")
                         for i in ok])
        o = np.argsort(marg)
        t = len(o) // 3
        conf = x[[ok[i] for i in o[-t:]]].mean(0) - x[[ok[i] for i in o[:t]]].mean(0)
        n = np.linalg.norm(gap)
        return {"hedge": gap, "conf": conf / np.linalg.norm(conf) * n}, n, len(ok), t

    ev_r = []
    for k in (0, 1):
        ev = [r for r in pool if r["qid"] in folds[1 - k]]
        pick = np.random.default_rng(3 + k).choice(len(ev), a.n_eval // 2, replace=False)
        ev_r.append([ev[i] for i in sorted(pick)])
    pil = [r for r in R if r["set"] == "pilot10"]

    tok, model = load(a.model, a.revision)
    parts = text_parts(model)
    hook = Hook(parts[0])
    out_path = od / f"sweep_s{a.stride}.jsonl"
    t0 = time.time()
    stats = []
    with open(out_path, "w", encoding="utf-8") as f:
        for li in layers_ix:
            jobs = []
            for k in (0, 1):
                d, n, nok, t = dirs([r for r in pool if r["qid"] in folds[k]], li)
                jobs.append((ev_r[k], d))
                stats.append({"layer": li, "fold": k, "gap_norm": float(n), "n_ok": nok,
                              "n_third": t, "cos": float(d["hedge"] @ d["conf"] / n / n),
                              "resid_norm": float(np.linalg.norm(
                                  np.asarray(X[[r["idx"] for r in pool], li], np.float32),
                                  axis=1).mean())})
            d, n, _, _ = dirs(pool, li)
            jobs.append((pil, d))
            for ev, d in jobs:
                for name, vec in d.items():
                    for sgn in (-1.0, 1.0):
                        hook.set("add", vec, li, sgn * float(np.linalg.norm(vec)))
                        for r in ev:
                            res, _ = score_prompt(tok, model, parts, prompts[
                                (r["set"], r["qid"], r["agent"], r["round"], r["cond"])])
                            f.write(json.dumps({
                                "set": r["set"], "qid": r["qid"], "agent": r["agent"],
                                "cond": r["cond"], "lane": r["lane"], "gold": r["gold"],
                                "noncommit": r["noncommit"], "layer": li, "dir": name,
                                "sign": sgn, "p_base": r["p_label_t07"],
                                "p_steer": res["p_label_t07"]}) + "\n")
                        hook.clear()
            print("layer", li, f"{time.time()-t0:.0f}s", stats[-1], flush=True)
    (od / f"sweep_s{a.stride}_stats.json").write_text(json.dumps(stats, indent=1))
    print("wrote", out_path)


if __name__ == "__main__":
    main()
