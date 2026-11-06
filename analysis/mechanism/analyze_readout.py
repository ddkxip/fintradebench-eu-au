"""Analyse one model's readout: reproduction, logit lens, probes, directions, debate.

  python analyze_readout.py --tag qwen3_8b --ollama qwen3_8b
Writes readouts/<tag>/ANALYSIS.md and readouts/<tag>/directions.npz.

Units: one prompt = (question, agent, round). "Hedge" = the model's own
probability on the question's non-commit labels (mixed / conditional /
insufficient_data / none_clear) at the runs' T=0.7, > 0.5.
Pilot10 questions are excluded from every fitted direction and probe.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def pnc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--ollama", required=True, help="key in `observed` for this model")
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy").astype(np.float32)  # [N, L, d]
    N, L, D = X.shape
    df = pd.DataFrame(R)
    df["nc"] = df.noncommit.apply(set)
    df["p_nc"] = [pnc(r["p_label_t07"], set(r["noncommit"])) for r in R]
    df["hedge"] = df.p_nc > 0.5
    df["gold_committed"] = [r["gold"] not in r["noncommit"] for r in R]
    df["argmax"] = [max(r["p_label_t07"], key=r["p_label_t07"].get) for r in R]
    # Forced choice read from the same logits: best committed label.
    df["forced"] = [max((k for k in r["p_label"] if k not in r["noncommit"]),
                        key=r["p_label"].get, default=None) for r in R]
    out = [f"# Mechanism readout — {a.tag}\n",
           f"{N} prompts, {L} layers, d={D}. Hedge = model P(non-commit labels) > 0.5 "
           "at T=0.7, read exactly from the logits after `{\"label\": \"`.\n"]

    r0 = df[(df.set == "ftb139") & (df["round"] == 0)].copy()
    tr = r0[~r0.qid.isin(PILOT)]

    # 1. Reproduction against the Ollama decodes ------------------------------
    obs = []
    for _, r in r0.iterrows():
        o = r.observed.get(a.ollama, {})
        n = sum(o.values())
        obs.append(sum(v for k, v in o.items() if k in r.nc) / n if n else np.nan)
    r0["obs_p_nc"] = obs
    ok = r0.dropna(subset=["obs_p_nc"])
    agree = ((ok.p_nc > 0.5) == (ok.obs_p_nc > 0.5)).mean()
    corr = np.corrcoef(ok.p_nc, ok.obs_p_nc)[0, 1]
    out += ["\n## 1. Does full precision reproduce the logged behaviour?\n",
            f"Round-0 agent prompts: {len(ok)}. Hedge/commit agreement with the logged "
            f"Ollama decodes: **{agree:.2f}**; correlation of P(non-commit): {corr:.2f}. "
            f"Hedge rate here {ok.p_nc.gt(.5).mean():.2f} vs logged {ok.obs_p_nc.gt(.5).mean():.2f}.\n"]

    # 2. Does the model 'know' the committed answer when it hedges? -----------
    hc = r0[r0.hedge & r0.gold_committed]
    cc = r0[~r0.hedge & r0.gold_committed]
    out += ["\n## 2. Hedges on committed references: is the right answer underneath?\n",
            f"Hedged prompts with a committed reference: {len(hc)}. Best committed label "
            f"from the same logits equals the reference on **{(hc.forced == hc.gold).mean():.2f}** "
            f"of them (vs {(cc.forced == cc.gold).mean():.2f} accuracy where the model "
            f"commits; chance ≈ {np.mean([1/max(1,len(set(s)-set(n))) for s,n in zip(hc.answer_space,hc.noncommit)]):.2f}).\n"]

    # Logit lens trajectories
    def lens_curve(sub, fn):
        return np.array([[fn(R[i]["lens_first_token"][l], R[i]) for l in range(L)]
                         for i in sub.idx]).mean(0) if len(sub) else np.full(L, np.nan)
    f_nc = lambda d, r: pnc(d, set(r["noncommit"]))
    f_gold = lambda d, r: d.get(r["gold"], 0.0)
    ok_lens = hc[~hc.shared_first_token]
    c_nc, c_gold = lens_curve(ok_lens, f_nc), lens_curve(ok_lens, f_gold)
    k_nc, k_gold = lens_curve(cc[~cc.shared_first_token], f_nc), \
        lens_curve(cc[~cc.shared_first_token], f_gold)
    lead = [any(R[i]["lens_first_token"][l].get(R[i]["gold"], 0) >
                f_nc(R[i]["lens_first_token"][l], R[i]) for l in range(L // 2, L - 1))
            for i in ok_lens.idx]
    cross = []
    for i in ok_lens.idx:
        s = [f_nc(R[i]["lens_first_token"][l], R[i]) > .5 for l in range(L)]
        last_flip = max([l for l in range(L) if not s[l]], default=-1) + 1
        cross.append(last_flip)
    out += ["\nLogit lens (first label token, renormalised over the answer space), "
            f"{len(ok_lens)} hedged prompts without shared first tokens:\n",
            "| layer | hedged: P(non-commit) | hedged: P(reference) | committed: P(non-commit) | committed: P(reference) |",
            "|---|---|---|---|---|"]
    for l in sorted(set(list(range(0, L, max(1, L // 9))) + [L - 3, L - 2, L - 1])):
        out.append(f"| {l} | {c_nc[l]:.2f} | {c_gold[l]:.2f} | {k_nc[l]:.2f} | {k_gold[l]:.2f} |")
    out += [f"\nReference label leads the non-commit labels at some layer in the second "
            f"half (excluding the last) on **{np.mean(lead):.2f}** of hedged prompts. "
            f"Median layer from which non-commit stays dominant to the end: "
            f"{int(np.median(cross))} of {L}.\n"]

    # 3. Probes: is 'will hedge' linearly readable, and from where? -----------
    y = tr.hedge.values.astype(int)
    groups = tr.qid.values
    lane_base = roc_auc_score(y, tr.groupby("lane").hedge.transform("mean")) \
        if len(set(y)) > 1 else np.nan
    aucs = []
    if len(set(y)) > 1 and min(y.sum(), (1 - y).sum()) >= 10:
        for l in range(L):
            Z = X[tr.idx.values, l]
            Z = (Z - Z.mean(0)) / (Z.std(0) + 1e-6)
            pred = np.zeros(len(y))
            for a_, b_ in GroupKFold(5).split(Z, y, groups):
                m = LogisticRegression(C=0.01, max_iter=2000).fit(Z[a_], y[a_])
                pred[b_] = m.decision_function(Z[b_])
            aucs.append(roc_auc_score(y, pred))
    out += ["\n## 3. Linear probe for 'will hedge' (5-fold, grouped by question)\n",
            f"Training prompts: {len(tr)} ({y.sum()} hedged). Lane-only baseline AUC {lane_base:.2f}.\n"]
    if aucs:
        best = int(np.argmax(aucs))
        out.append("| layer | " + " | ".join(str(l) for l in range(0, L, max(1, L // 9))) + " |")
        out.append("|---|" + "---|" * len(range(0, L, max(1, L // 9))))
        out.append("| AUC | " + " | ".join(f"{aucs[l]:.2f}" for l in range(0, L, max(1, L // 9))) + " |")
        out.append(f"\nBest layer {best}: AUC {aucs[best]:.2f}.\n")

    # 4. Directions: hedge vs sufficiency ------------------------------------
    hedge_dir = X[tr.idx[tr.hedge]].mean(0) - X[tr.idx[~tr.hedge]].mean(0)  # [L, d]
    p10 = df[df.set == "pilot10"]
    pairs = []
    for (q, ag), g in p10.groupby(["qid", "agent"]):
        o, c, cp = (g[g.cond == k] for k in ("O", "C", "Cp"))
        if len(o) and len(c):
            pairs.append((X[o.idx.iloc[0]], X[c.idx.iloc[0]],
                          X[cp.idx.iloc[0]] if len(cp) else None))
    cos = lambda u, v: float(u @ v / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9))
    rng = np.random.default_rng(0)
    out += ["\n## 4. Is 'hedge' the same internal direction as 'evidence removed'?\n",
            f"Hedge direction = mean(hedged) − mean(committed) over {len(tr)} training prompts. "
            f"Sufficiency direction = mean(C − O) over {len(pairs)} matched pilot10 pairs "
            f"(same question and agent, key concept removed). Random-direction |cos| ≈ "
            f"{np.mean([abs(cos(rng.standard_normal(D), rng.standard_normal(D))) for _ in range(200)]):.3f}.\n"]
    if pairs:
        suff_dir = np.mean([c - o for o, c, _ in pairs], 0)
        plac_dir = np.mean([cp - o for o, _, cp in pairs if cp is not None], 0)
        out += ["| layer | cos(hedge, removal) | cos(hedge, placebo) | cos(removal, placebo) |",
                "|---|---|---|---|"]
        for l in range(0, L, max(1, L // 9)):
            out.append(f"| {l} | {cos(hedge_dir[l], suff_dir[l]):.2f} | "
                       f"{cos(hedge_dir[l], plac_dir[l]):.2f} | {cos(suff_dir[l], plac_dir[l]):.2f} |")
        np.savez(od / "directions.npz", hedge=hedge_dir, removal=suff_dir, placebo=plac_dir)
        # Pilot10 behaviour at full precision
        out += ["\nPilot10 at full precision (P(non-commit) / P(insufficient_data), mean of agents):\n",
                "| qid | O | C′ | C |", "|---|---|---|---|"]
        for q, g in p10.groupby("qid"):
            cell = lambda k: (f"{g[g.cond == k].p_nc.mean():.2f} / "
                              f"{np.mean([R[i]['p_label_t07'].get('insufficient_data', 0) for i in g[g.cond == k].idx]):.2f}"
                              if (g.cond == k).any() else "–")
            out.append(f"| {q} | {cell('O')} | {cell('Cp')} | {cell('C')} |")

    # 5. Debate: what does the partner's message do? --------------------------
    base = r0.set_index(["qid", "agent"]).p_nc
    r1 = df[(df.set == "ftb139") & (df["round"] == 1)]
    sw = df[df.set == "swap"]
    out += ["\n## 5. Debate: effect of the partner's message on P(non-commit)\n",
            "Same agent, same evidence; only the partner block changes. Partner messages "
            "are real logged decodes. Δ = mean change vs round 0 (no partner), paired.\n",
            "| partner message | n | mean Δ P(non-commit) | share moved > 0.2 toward hedge | toward commit |",
            "|---|---|---|---|---|"]

    def row(name, sub):
        d = np.array([r.p_nc - base.get((r.qid, r.agent), np.nan) for _, r in sub.iterrows()])
        d = d[~np.isnan(d)]
        if len(d):
            out.append(f"| {name} | {len(d)} | {d.mean():+.3f} | {(d > .2).mean():.2f} | {(d < -.2).mean():.2f} |")
    r1["partner_nc"] = [p in set(n) for p, n in zip(r1.partner_label, r1.noncommit)]
    row("actual debate, partner hedged", r1[r1.partner_nc])
    row("actual debate, partner committed", r1[~r1.partner_nc])
    for k, name in (("hedge", "swap: a hedging decode"),
                    ("commit_gold", "swap: decode committing to the reference"),
                    ("commit_other", "swap: decode committing elsewhere")):
        row(name, sw[sw.cond == k])
    # Ceiling-free version: flips can only happen from the other state, so
    # condition on the round-0 state before comparing partner types.
    h0 = (base > .5)
    out += ["\nConditional flips (ceiling-free): a hedging partner can only flip a prompt that "
            "commits alone; a committing partner can only flip one that hedges alone.\n",
            "| partner message | prompts that commit alone → hedge | prompts that hedge alone → commit |",
            "|---|---|---|"]
    for k, name in (("hedge", "swap: a hedging decode"),
                    ("commit_gold", "swap: committing to the reference"),
                    ("commit_other", "swap: committing elsewhere")):
        g = sw[sw.cond == k]
        st = np.array([h0.get((r.qid, r.agent), np.nan) for _, r in g.iterrows()], dtype=float)
        now = (g.p_nc > .5).values
        c, h = st == 0, st == 1
        out.append(f"| {name} | {now[c].mean():.2f} (n={c.sum()}) | "
                   f"{(~now[h]).mean():.2f} (n={h.sum()}) |")
    gsw = sw[sw.cond == "commit_gold"]
    if len(gsw):
        acc = np.mean([R[i]["p_label_t07"].get(R[i]["gold"], 0) for i in gsw.idx])
        acc0 = np.mean([R[i]["p_label_t07"].get(R[i]["gold"], 0)
                        for i in r0[r0.set_index(["qid", "agent"]).index.isin(
                            list(zip(gsw.qid, gsw.agent)))].idx])
        out.append(f"\nP(reference) with a reference-committing partner: {acc:.2f} vs {acc0:.2f} alone.\n")

    (od / "ANALYSIS.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
