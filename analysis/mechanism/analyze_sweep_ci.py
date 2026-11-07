"""Question-clustered bootstrap CIs for the layer sweep, with the random control.

Reads results/mechanism/<tag>/sweep_s4.jsonl and, if present, sweep_rand.jsonl.
For each (layer, direction, sign) reports, with 95% CIs (2000 resamples of qid):
  - held-out FinTradeBench, committed refs: Δ P(nc), Δ accuracy (argmax == ref)
  - held-out FinTradeBench, non-committal refs: Δ P(nc)
  - pilot10 C / C' / O: Δ P(insufficient_data), Δ P(nc)

  python analysis/mechanism/analyze_sweep_ci.py --tag gemma4 --layers 26 30 34
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "results" / "mechanism"


def p_nc(w, k):
    return sum(v for x, v in w[k].items() if x in w["noncommit"])


def acc(w, k):
    return float(max(w[k], key=w[k].get) == w["gold"])


def ins(w, k):
    return w[k].get("insufficient_data", 0.0)


def boot(rows, f, n=2000, seed=0):
    by = defaultdict(list)
    for w in rows:
        by[w["qid"]].append(f(w, "p_steer") - f(w, "p_base"))
    if not by:
        return None
    keys = list(by)
    est = float(np.mean([d for k in keys for d in by[k]]))
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(n):
        s = rng.choice(len(keys), len(keys))
        bs.append(np.mean([d for i in s for d in by[keys[i]]]))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return est, float(lo), float(hi), len(rows)


def fmt(r):
    return "–" if r is None else f"{r[0]:+.2f} [{r[1]:+.2f}, {r[2]:+.2f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layers", type=int, nargs="+", required=True)
    a = ap.parse_args()
    od = ROOT / a.tag
    W = [json.loads(l) for l in (od / "sweep_s4.jsonl").read_text().splitlines()]
    rp = od / "sweep_rand.jsonl"
    if rp.exists():
        W += [json.loads(l) for l in rp.read_text().splitlines()]
    cells = sorted({(w["layer"], w["dir"], w["sign"]) for w in W if w["layer"] in a.layers})
    out = [f"# Layer sweep with CIs and random control, {a.tag}", "",
           "Δ = steered − unsteered, mean over prompts; 95% CI from 2000 bootstrap "
           "resamples of questions. FTB = held-out FinTradeBench (sweep.py fold split). "
           "Random directions (seeds 1, 2) have the same norm as the hedge and "
           "confidence vectors (one hedge gap at that layer).", "",
           "| layer | direction | sign | FTB committed: Δ P(nc) | FTB committed: Δ acc. | "
           "FTB non-committal refs: Δ P(nc) | pilot C: Δ P(insuff.) | pilot C′: Δ P(insuff.) | "
           "pilot O: Δ P(nc) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for li, d, s in cells:
        sel = [w for w in W if (w["layer"], w["dir"], w["sign"]) == (li, d, s)]
        ftb = [w for w in sel if w["set"] == "ftb139"]
        com = [w for w in ftb if w["gold"] not in w["noncommit"]]
        nco = [w for w in ftb if w["gold"] in w["noncommit"]]
        pil = lambda c: [w for w in sel if w["set"] == "pilot10" and w["cond"] == c]  # noqa: E731
        out.append(f"| {li} | {d} | {s:+.0f} | {fmt(boot(com, p_nc))} | {fmt(boot(com, acc))} | "
                   f"{fmt(boot(nco, p_nc))} | {fmt(boot(pil('C'), ins))} | "
                   f"{fmt(boot(pil('Cp'), ins))} | {fmt(boot(pil('O'), p_nc))} |")
    n_com = len({(w['qid'], w['agent']) for w in W if w['set'] == 'ftb139'
                 and w['gold'] not in w['noncommit']})
    out += ["", f"FTB committed-ref prompts: {n_com}; pilot C prompts: "
            f"{len({(w['qid'], w['agent']) for w in W if w['set'] == 'pilot10' and w['cond'] == 'C'})}."]
    (od / "SWEEP_CI.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
