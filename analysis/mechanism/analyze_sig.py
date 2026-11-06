"""Which kind of financial evidence makes the model hedge? (set "sig" of prompts2)

Blocks: PX raw market data (AdjClose first/last/% change), TECH derived technical
indicators, FACT derived return factors, FUND company fundamentals (ratios). All
16 subsets are scored, so each block's contribution is an exact Shapley value:
its average marginal effect over every order in which evidence could be added.
A block is "required" for a question when it holds one of the question's golden
indicators, otherwise it is a distractor for that question.

Subsets are diagnostics, not labelled items: when a required block is missing,
abstaining may be correct. Accuracy is therefore reported only as a shift, and
the main contrasts are about distractors (removing them cannot remove needed
evidence) and about the explicit NA entries.

  python analyze_sig.py --tag qwen3_8b --layer 24
"""
from __future__ import annotations

import argparse
import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}
BLOCKS = ("PX", "TECH", "FACT", "FUND")
NAMES = {"PX": "market price (raw)", "TECH": "technical indicators (derived)",
         "FACT": "return factors (derived)", "FUND": "fundamentals (ratios)"}


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def vname(sub):
    return "+".join(b for b in BLOCKS if b in sub) or "none"


def shapley(v):
    """v: dict subset-name -> value. Returns {block: phi}."""
    n = len(BLOCKS)
    phi = {}
    for b in BLOCKS:
        others = [x for x in BLOCKS if x != b]
        s = 0.0
        for k in range(n):
            for S in combinations(others, k):
                w = math.factorial(k) * math.factorial(n - k - 1) / math.factorial(n)
                s += w * (v[vname(set(S) | {b})] - v[vname(set(S))])
        phi[b] = s
    return phi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    S = jl(od / "sig" / "readout.jsonl")
    by = {}
    for r in S:
        if r["qid"] in PILOT:
            continue
        by.setdefault((r["qid"], r["agent"]), {})[r["variant"]] = r
    full = "PX+TECH+FACT+FUND"

    def nc(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])

    def ins(r):
        return r["p_label_t07"].get("insufficient_data", 0.0)

    def mixed(r):
        return sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"]
                   and k != "insufficient_data")

    def gold(r):
        return r["p_label_t07"].get(r["gold"], 0.0)

    out = [f"# Which evidence makes {a.tag} hedge?\n",
           f"{len(by)} round-0 prompts (pilot10 questions excluded), 16 block subsets each "
           "plus targeted variants. P(nc) = P(non-commit labels) at T = 0.7.\n"]

    # 1. per-variant table
    out.append("## 1. Hedging by evidence composition\n")
    out.append("| evidence shown | P(nc) | hedge rate | P(insufficient) | P(other non-commit, e.g. mixed) | "
               "committed refs: P(reference) |")
    out.append("|---|---|---|---|---|---|")
    order = sorted({v for d in by.values() for v in d},
                   key=lambda v: (v.startswith(("minus", "no_", "golden")), v.count("+"), v))
    for v in order:
        rs = [d[v] for d in by.values() if v in d]
        cm = [r for r in rs if r["gold"] not in r["noncommit"]]
        out.append(f"| {v} | {np.mean([nc(r) for r in rs]):.2f} | {np.mean([nc(r) > .5 for r in rs]):.2f} | "
                   f"{np.mean([ins(r) for r in rs]):.2f} | {np.mean([mixed(r) for r in rs]):.2f} | "
                   f"{np.mean([gold(r) for r in cm]):.2f} |")

    # 2. Shapley values
    out.append("\n## 2. Each block's contribution (exact Shapley value, averaged over prompts)\n")
    out.append("Positive = adding this kind of evidence raises the quantity. 'Required' = the block "
               "holds one of the question's golden indicators; 'distractor' = it does not.\n")
    out.append("| block | effect on P(nc) | when required | when a distractor | on P(insufficient) | "
               "on P(other non-commit) | committed refs: on P(reference) |")
    out.append("|---|---|---|---|---|---|---|")
    phis = {f: [] for f in ("nc", "ins", "mix", "gold")}
    req = []
    for (q, ag), d in by.items():
        if not all(vname(set(s)) in d for k in range(5) for s in combinations(BLOCKS, k)):
            continue
        r0 = d[full]
        for f, fn in (("nc", nc), ("ins", ins), ("mix", mixed), ("gold", gold)):
            phis[f].append((shapley({v: fn(r) for v, r in d.items()}),
                            r0["gold"] not in r0["noncommit"]))
        req.append(r0["meta"]["required"])
    for b in BLOCKS:
        allv = [p[b] for p, _ in phis["nc"]]
        rq = [p[b] for (p, _), rr in zip(phis["nc"], req) if rr[b]]
        ds = [p[b] for (p, _), rr in zip(phis["nc"], req) if not rr[b]]
        g = [p[b] for p, c in phis["gold"] if c]

        def ci(xs):
            if len(xs) < 2:
                return "–"
            se = np.std(xs, ddof=1) / np.sqrt(len(xs))
            return f"{np.mean(xs):+.3f} ± {1.96 * se:.3f} (n={len(xs)})"
        out.append(f"| {NAMES[b]} | {ci(allv)} | {ci(rq)} | {ci(ds)} | "
                   f"{np.mean([p[b] for p, _ in phis['ins']]):+.3f} | "
                   f"{np.mean([p[b] for p, _ in phis['mix']]):+.3f} | {ci(g)} |")
    out.append("\n(± is a 95% interval over prompts; prompts from the same question are not independent, "
               "so it is optimistic. PX is never required: no golden indicator is the raw price.)\n")

    # by lane and agent
    out.append("Shapley effect on P(nc) by question lane and agent:\n")
    out.append("| block | " + " | ".join(f"{l} lane" for l in ("F", "T", "FT")) +
               " | fundamental agent | trading agent |")
    out.append("|---|---|---|---|---|---|")
    keys = [k for k, d in by.items() if all(vname(set(s)) in d for k in range(5)
                                            for s in combinations(BLOCKS, k))]
    lanes = [by[k][full]["lane"] for k in keys]
    agents = [k[1] for k in keys]
    for b in BLOCKS:
        cells = []
        for l in ("F", "T", "FT"):
            xs = [p[b] for (p, _), ll in zip(phis["nc"], lanes) if ll == l]
            cells.append(f"{np.mean(xs):+.3f}" if xs else "–")
        for g_ in ("fundamental", "trading"):
            xs = [p[b] for (p, _), aa in zip(phis["nc"], agents) if aa == g_]
            cells.append(f"{np.mean(xs):+.3f}" if xs else "–")
        out.append(f"| {NAMES[b]} | " + " | ".join(cells) + " |")

    # 3. targeted variants vs the original pack
    out.append("\n## 3. Targeted edits of the original pack\n")
    out.append("| variant | what changes | Δ P(nc) | Δ P(insufficient) | Δ P(other nc) | "
               "committed refs: Δ P(reference) | hedges flipped to commit | commits flipped to hedge |")
    out.append("|---|---|---|---|---|---|---|---|")
    desc = {"no_NA": "every NA entry removed", "golden_only": "only the golden indicators",
            "golden+PX": "golden indicators + raw price", "minus_PROF": "profitability ratios removed",
            "minus_VAL": "valuation ratios removed", "minus_LEV": "leverage ratios removed",
            "PX+TECH+FACT": "fundamentals removed", "FUND": "all trading data removed",
            "none": "no evidence at all"}
    for v, dsc in desc.items():
        pr = [(d[full], d[v]) for d in by.values() if v in d]
        if not pr:
            continue
        cm = [(x, y) for x, y in pr if x["gold"] not in x["noncommit"]]
        h0 = [(x, y) for x, y in pr if nc(x) > .5]
        c0 = [(x, y) for x, y in pr if nc(x) <= .5]
        out.append(f"| {v} | {dsc} | {np.mean([nc(y) - nc(x) for x, y in pr]):+.3f} | "
                   f"{np.mean([ins(y) - ins(x) for x, y in pr]):+.3f} | "
                   f"{np.mean([mixed(y) - mixed(x) for x, y in pr]):+.3f} | "
                   f"{np.mean([gold(y) - gold(x) for x, y in cm]):+.3f} | "
                   f"{np.mean([nc(y) <= .5 for x, y in h0]):.2f} (n={len(h0)}) | "
                   f"{np.mean([nc(y) > .5 for x, y in c0]):.2f} (n={len(c0)}) |")

    # NA split: is a golden indicator itself NA?
    out.append("\nNA entries split by whether a golden indicator is itself NA (then removing the NA "
               "line hides a real gap, and abstaining may be right):\n")
    for has in (True, False):
        pr = []
        for d in by.values():
            if "no_NA" not in d:
                continue
            x = d[full]
            u = x["meta"]["kept"]  # components in the full pack
            gna = False
            for g in x["meta"]["golden_cols"]:
                # golden column present in the pack text as NA?
                gna |= any(c.endswith(":" + g) for c in u) and \
                    g not in {c.split(":", 1)[1] for c in d["no_NA"]["meta"]["kept"]}
            if gna == has:
                pr.append((x, d["no_NA"]))
        if pr:
            out.append(f"- golden indicator NA = {has}: n = {len(pr)}, Δ P(nc) "
                       f"{np.mean([nc(y) - nc(x) for x, y in pr]):+.3f}, Δ P(insufficient) "
                       f"{np.mean([ins(y) - ins(x) for x, y in pr]):+.3f}, hedge rate "
                       f"{np.mean([nc(x) > .5 for x, y in pr]):.2f} -> {np.mean([nc(y) > .5 for x, y in pr]):.2f}")

    # 4. hedge-direction projection as a mediator
    rp = od / "sig" / "resid_last.npy"
    if rp.exists():
        X = np.load(rp, mmap_mode="r")
        R = jl(od / "readout.jsonl")
        X0 = np.load(od / "resid_last.npy", mmap_mode="r")
        r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0 and r["qid"] not in PILOT]
        x0 = np.asarray(X0[[r["idx"] for r in r0], a.layer], np.float32)
        y0 = np.array([nc(r) > .5 for r in r0])
        u = x0[y0].mean(0) - x0[~y0].mean(0)
        u /= np.linalg.norm(u)
        idx = {(r["qid"], r["agent"], r["variant"]): r["idx"] for r in S}
        proj, dp = [], []
        for (q, ag), d in by.items():
            if full not in d:
                continue
            pf = float(np.asarray(X[idx[(q, ag, full)], a.layer], np.float32) @ u)
            for v, r in d.items():
                if v == full:
                    continue
                proj.append(float(np.asarray(X[idx[(q, ag, v)], a.layer], np.float32) @ u) - pf)
                dp.append(nc(r) - nc(d[full]))
        out.append(f"\n## 4. Does evidence act through the hedge direction?\n\nAcross all "
                   f"(prompt, variant) pairs, the change in the residual's projection on the hedge "
                   f"direction (layer {a.layer}) vs the change in P(nc): r = "
                   f"{np.corrcoef(proj, dp)[0, 1]:.2f} (n = {len(dp)}).\n")
    txt = "\n".join(out) + "\n"
    (od / "SIGNALS.md").write_text(txt, encoding="utf-8")
    print(txt)


if __name__ == "__main__":
    main()
