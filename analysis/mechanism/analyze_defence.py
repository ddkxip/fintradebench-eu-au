"""Tables for defence.py: does removing a direction at the partner block stop
hedge contagion without removing what a committing partner contributes?

  python analyze_defence.py --tag qwen3_8b --layer 24
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ARMS = ["none", "block_hedge", "block_partner", "block_random", "suffix_hedge", "all_hedge"]
NAMES = {"none": "no intervention", "block_hedge": "hedge dir. at partner block",
         "block_partner": "partner-stance dir. at partner block",
         "block_random": "random dir. at partner block (control)",
         "suffix_hedge": "hedge dir. after the block only",
         "all_hedge": "hedge dir. everywhere"}


def p_nc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    solo = {(r["qid"], r["agent"]): p_nc(r["p_label_t07"], r["noncommit"]) > .5
            for r in R if r["set"] == "ftb139" and r["round"] == 0}
    D = [json.loads(l) for l in (od / f"defence_L{a.layer}.jsonl").read_text().splitlines()]
    rows = {}
    for d in D:
        k = (d["set"], d["qid"], d["agent"], d["cond"], d["partner_source"])
        rows.setdefault(k, {"none": d["p_base"], "_d": d})[d["arm"]] = d["p_arm"]

    L = [f"# Debate defence, {a.tag}, direction from layer {a.layer}\n",
         "Swap set: same agent and evidence; the partner block is a real logged "
         "decode. Flips are conditional on the same prompt answered alone "
         "(round 0), so there is no ceiling effect. Hedge = P(non-commit) > 0.5 at T = 0.7.\n"]
    L.append("| intervention | hedging partner: commits alone -> hedges | "
             "reference partner: hedges alone -> commits | reference partner: P(reference) | "
             "other-commit partner: hedges alone -> commits | mean P(nc), hedging partner |")
    L.append("|---|---|---|---|---|---|")
    for arm in ARMS:
        cells = []
        for cond, want_solo, flip_to in (("hedge", False, True), ("commit_gold", True, False)):
            xs = [p_nc(v[arm], v["_d"]["noncommit"]) > .5 for k, v in rows.items()
                  if k[0] == "swap" and k[3] == cond and arm in v
                  and solo[(k[1], k[2])] == want_solo]
            cells.append(f"{np.mean([x == flip_to for x in xs]):.2f} (n={len(xs)})" if xs else "–")
        g = [v[arm].get(v["_d"]["gold"], 0) for k, v in rows.items()
             if k[0] == "swap" and k[3] == "commit_gold" and arm in v]
        cells.append(f"{np.mean(g):.2f}" if g else "–")
        xs = [p_nc(v[arm], v["_d"]["noncommit"]) <= .5 for k, v in rows.items()
              if k[0] == "swap" and k[3] == "commit_other" and arm in v and solo[(k[1], k[2])]]
        cells.append(f"{np.mean(xs):.2f} (n={len(xs)})" if xs else "–")
        h = [p_nc(v[arm], v["_d"]["noncommit"]) for k, v in rows.items()
             if k[0] == "swap" and k[3] == "hedge" and arm in v]
        cells.append(f"{np.mean(h):.2f}" if h else "–")
        L.append(f"| {NAMES[arm]} | " + " | ".join(cells) + " |")

    L.append("\n## The model's own round-1 debates\n")
    L.append("| intervention | P(nc), committed refs | accuracy, committed refs | "
             "P(nc), non-committal refs | P(nc) when partner hedged | P(nc) when partner committed |")
    L.append("|---|---|---|---|---|---|")
    real = {k: v for k, v in rows.items() if k[0] == "ftb139"}
    for arm in ("none", "block_hedge", "block_partner"):
        cm = [v for v in real.values() if v["_d"]["gold"] not in v["_d"]["noncommit"] and arm in v]
        nr = [v for v in real.values() if v["_d"]["gold"] in v["_d"]["noncommit"] and arm in v]
        ph = [v for v in real.values() if v["_d"]["partner_label"] in v["_d"]["noncommit"] and arm in v]
        pc = [v for v in real.values() if v["_d"]["partner_label"] not in v["_d"]["noncommit"] and arm in v]

        def m(vs, f):
            return f"{np.mean([f(v) for v in vs]):.2f} (n={len(vs)})" if vs else "–"
        L.append(f"| {NAMES[arm]} | "
                 f"{m(cm, lambda v: p_nc(v[arm], v['_d']['noncommit']))} | "
                 f"{m(cm, lambda v: float(max(v[arm], key=v[arm].get) == v['_d']['gold']))} | "
                 f"{m(nr, lambda v: p_nc(v[arm], v['_d']['noncommit']))} | "
                 f"{m(ph, lambda v: p_nc(v[arm], v['_d']['noncommit']))} | "
                 f"{m(pc, lambda v: p_nc(v[arm], v['_d']['noncommit']))} |")
    txt = "\n".join(L) + "\n"
    (od / f"DEFENCE_L{a.layer}.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
