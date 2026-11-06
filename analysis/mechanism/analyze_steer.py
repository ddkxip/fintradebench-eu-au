"""Summarise steer_L*.jsonl: does removing the hedge direction keep abstention?

  python analyze_steer.py --tag qwen3_8b --layer 18
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    rows = []
    for l in (od / f"steer_L{a.layer}.jsonl").read_text().splitlines():
        r = json.loads(l)
        nc = set(r["noncommit"])
        for which in ("base", "steer"):
            p = r[f"p_{which}"]
            rows.append({**{k: r[k] for k in ("set", "qid", "agent", "cond", "gold", "mode")},
                         "scale": r["scale"] if r["scale"] is not None else 0,
                         "which": which, "gold_committed": r["gold"] not in nc,
                         "p_nc": sum(v for k, v in p.items() if k in nc),
                         "p_gold": p.get(r["gold"], 0.0),
                         "p_insuff": p.get("insufficient_data", 0.0),
                         "argmax_gold": max(p, key=p.get) == r["gold"]})
    df = pd.DataFrame(rows)
    df["arm"] = df.apply(lambda r: "baseline" if r.which == "base" else
                         ("ablate" if r["mode"] == "ablate" else f"add {r.scale:+g}"), axis=1)
    base_once = df[df.which == "base"].drop_duplicates(["set", "qid", "agent", "cond"])
    df = pd.concat([base_once, df[df.which == "steer"]])
    order = ["baseline", "ablate"] + sorted(a for a in df.arm.unique() if a.startswith("add"))

    L = [f"# Steering at layer {a.layer} — {a.tag}\n",
         "Directions fitted on held-out questions (2 folds by question); pilot10 scored with a "
         "direction fitted on all non-pilot questions. Means over prompts (question × agent).\n",
         "\n## FinTradeBench round 0, held-out questions\n",
         "| arm | committed refs: P(non-commit) | committed refs: P(reference) | committed refs: argmax = ref | non-committed refs: P(non-commit) |",
         "|---|---|---|---|---|"]
    f = df[df.set == "ftb139"]
    for arm in order:
        g = f[f.arm == arm]
        c, n = g[g.gold_committed], g[~g.gold_committed]
        if len(g):
            L.append(f"| {arm} | {c.p_nc.mean():.2f} | {c.p_gold.mean():.2f} | "
                     f"{c.argmax_gold.mean():.2f} | {n.p_nc.mean():.2f} |")
    L += ["\n## Pilot10 matched evidence: is abstention kept?\n",
          "| arm | O: P(non-commit) | C′: P(non-commit) | C (concept removed): P(insufficient_data) | C: P(non-commit) |",
          "|---|---|---|---|---|"]
    p = df[df.set == "pilot10"]
    for arm in order:
        g = p[p.arm == arm]
        if len(g):
            o, cp, c = (g[g.cond == k] for k in ("O", "Cp", "C"))
            L.append(f"| {arm} | {o.p_nc.mean():.2f} | {cp.p_nc.mean():.2f} | "
                     f"{c.p_insuff.mean():.2f} | {c.p_nc.mean():.2f} |")
    (od / f"STEER_L{a.layer}.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
