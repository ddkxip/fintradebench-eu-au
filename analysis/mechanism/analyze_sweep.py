"""Tables for sweep.py: where along depth does steering move hedging, and is the
paper's confidence direction the same thing as the hedge direction?

  python analyze_sweep.py --tag qwen3_8b
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def p_nc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--stride", type=int, default=4)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    W = [json.loads(l) for l in (od / f"sweep_s{a.stride}.jsonl").read_text().splitlines()]
    st = json.loads((od / f"sweep_s{a.stride}_stats.json").read_text())
    out = [f"# Layer sweep, {a.tag}\n",
           "Each direction is added at one layer with norm equal to that layer's hedge gap "
           "(distance between hedged and committed class means), sign -1 or +1. "
           "'conf' = the paper's confidence direction (high- minus low-margin correct answers), "
           "rescaled to the same norm. Δ = steered minus unsteered.\n"]
    out.append("| layer | gap / mean resid. norm | cos(hedge, conf) | hedge -1: Δ P(nc) | hedge +1: Δ P(nc) | "
               "conf +1: Δ P(nc) | conf -1: Δ P(nc) | hedge -1: Δ acc. | conf +1: Δ acc. | "
               "pilot C: Δ P(insuff.) hedge -1 / conf +1 |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for li in sorted({w["layer"] for w in W}):
        s = [x for x in st if x["layer"] == li]
        ratio = np.mean([x["gap_norm"] / x["resid_norm"] for x in s])
        cos = np.mean([x["cos"] for x in s])

        def d(dir_, sgn, f, sset="ftb139", cond=None, committed=True):
            xs = [w for w in W if w["layer"] == li and w["dir"] == dir_ and w["sign"] == sgn
                  and w["set"] == sset and (cond is None or w["cond"] == cond)
                  and (not committed or w["gold"] not in w["noncommit"])]
            return np.mean([f(w, "p_steer") - f(w, "p_base") for w in xs]) if xs else float("nan")
        nc = lambda w, k: p_nc(w[k], w["noncommit"])  # noqa: E731
        acc = lambda w, k: float(max(w[k], key=w[k].get) == w["gold"])  # noqa: E731
        ins = lambda w, k: w[k].get("insufficient_data", 0.0)  # noqa: E731
        out.append(f"| {li} | {ratio:.2f} | {cos:.2f} | {d('hedge', -1.0, nc):+.2f} | {d('hedge', 1.0, nc):+.2f} | "
                   f"{d('conf', 1.0, nc):+.2f} | {d('conf', -1.0, nc):+.2f} | {d('hedge', -1.0, acc):+.2f} | "
                   f"{d('conf', 1.0, acc):+.2f} | "
                   f"{d('hedge', -1.0, ins, 'pilot10', 'C', False):+.2f} / {d('conf', 1.0, ins, 'pilot10', 'C', False):+.2f} |")
    n_ok = sorted({(x["fold"], x["n_ok"], x["n_third"]) for x in st})
    out.append(f"\nCorrect committed prompts available for the confidence direction (fold, n, third): {n_ok[:2]}\n")
    txt = "\n".join(out) + "\n"
    (od / "SWEEP.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
