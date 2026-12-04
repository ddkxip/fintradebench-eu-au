"""H2 and H3 (internal readouts, open models) on the scale-up units, as fixed in the
pre-registration (444d0dd) and its 2026-12-04 deviation row (operationalisation written
before the C/C′ readouts were run).

Inputs
  results/mechanism/<rtag>/s135/readout.jsonl   readout.py on prompts_s135.jsonl
      set s135         native label probabilities (p_label_t07 → P(insufficient_data))
      set s135_forced  committed-only answer space (seq_logprob → C_cal)
  analysis/selective_commitment/scale135/scale135_scored.csv   behavioural labels (arch A)

Unit = question; the two agents' probabilities are averaged.
  flag     mean P(insufficient_data) at T = 0.7 > 0.5   (the gate's insufficiency check)
  native   behavioural architecture-A label == insufficient_data (scale-up run, same model)
  C_cal    max over committed labels of softmax(seq_logprob / T_cal), T_cal fitted in round 2
           on all non-pilot O prompts (Qwen3 8B 14.10, Gemma 4 E4B 7.00); mean over agents

H2a  flag rate on C > native rate on C: exact two-sided McNemar.
H2b  on C′, (flag − native) non-inferior: bootstrap 95% CI upper bound < 0.10.
H3a  mean C_cal(C) − C_cal(O): bootstrap CI; one-sided p for a fall (share of resampled
     means ≥ 0). Predicted: no fall.
H3b  AUROC(P(ins); C vs C′) − AUROC(1 − C_cal; C vs C′) > 0: bootstrap over questions,
     two-sided p.
Holm across the two models within each hypothesis.
Descriptive: the frozen gate2 (abstain if P(ins) > 0.5, else if C_cal < τ, else the forced
answer), τ = 0.3794 / 0.3681, abstention on O / C′ / C; and an O-prompt reproduction check
against round-1 readouts when available.

  python analysis/selective_commitment/scale135/analyze_h23_scale135.py
Writes scale135/H23_RESULTS.md and scale135/h23_summary.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MODELS = {  # readout tag -> (behavioural tag, display name, T_cal, tau)
    "qwen3_8b": ("qwen3_8b", "Qwen3 8B", 14.097148072903801, 0.3794),
    "gemma4": ("gemma4_latest", "Gemma 4 E4B", 7.003800922863421, 0.3681),
}
INS = "insufficient_data"
SEED = 20261120
NB = 2000


def holm(ps):
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [1.0] * m, 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (m - k) * ps[i]))
        adj[i] = run
    return adj


def softmax_t(d, t):
    m = max(d.values())
    e = {k: math.exp((v - m) / t) for k, v in d.items()}
    z = sum(e.values())
    return {k: v / z for k, v in e.items()}


def auroc(y, s):
    y = np.asarray(y)
    return float(roc_auc_score(y, s)) if 0 < y.mean() < 1 else float("nan")


def units(rtag: str, btag: str, tcal: float, tau: float) -> pd.DataFrame:
    R = [json.loads(l) for l in (REPO / "results" / "mechanism" / rtag / "s135" / "readout.jsonl")
         .read_text().splitlines() if l.strip()]
    nat = {(r["qid"], r["cond"], r["agent"]): r for r in R if r["set"] == "s135"}
    frc = {(r["qid"], r["cond"], r["agent"]): r for r in R if r["set"] == "s135_forced"}
    rows = []
    for k, n in nat.items():
        f = frc[k]
        pc = softmax_t(f["seq_logprob"], tcal)
        lab = max(pc, key=pc.get)
        rows.append({"qid": k[0], "cond": k[1], "agent": k[2], "lane": n["lane"],
                     "p_ins": n["p_label_t07"].get(INS, 0.0), "C_cal": pc[lab], "forced": lab,
                     "native_readout": max(n["p_label_t07"], key=n["p_label_t07"].get),
                     "p_label": n["p_label"]})
    a = pd.DataFrame(rows)
    gate_prompt = np.where(a.p_ins > .5, "abstain", np.where(a.C_cal < tau, "abstain", "answer"))
    a["gate2_abstain_prompt"] = gate_prompt == "abstain"
    q = a.groupby(["qid", "cond", "lane"], as_index=False).agg(
        p_ins=("p_ins", "mean"), C_cal=("C_cal", "mean"),
        readout_ins=("native_readout", lambda s: (s == INS).mean()),
        gate2_abstain=("gate2_abstain_prompt", "mean"))
    q["flag"] = q.p_ins > .5
    b = pd.read_csv(HERE / "scale135_scored.csv")
    b = b[(b.model == btag) & (b.arch == "A")][["qid", "cond", "abstain"]].rename(
        columns={"abstain": "native"})
    q = q.merge(b, on=["qid", "cond"], how="left")
    assert q.native.notna().all()
    q["native"] = q.native.astype(bool)
    return q, a


def boot(qids, fn, seed=SEED):
    rng = np.random.default_rng(seed)
    qids = np.asarray(qids)
    return np.array([fn(qids[rng.integers(0, len(qids), len(qids))]) for _ in range(NB)])


def analyse(q: pd.DataFrame, items: list[str]) -> dict:
    q = q[q.qid.isin(items)]
    P = {c: q[q.cond == c].set_index("qid").loc[items] for c in ("O", "C", "Cp")}
    out = {"n": len(items)}
    # H2a
    C = P["C"]
    b_, c_ = int((C.flag & ~C.native).sum()), int((~C.flag & C.native).sum())
    out["h2a"] = {"flag_C": C.flag.mean(), "native_C": C.native.mean(),
                  "delta": C.flag.mean() - C.native.mean(), "b": b_, "c": c_,
                  "p": binomtest(b_, b_ + c_, .5).pvalue if b_ + c_ else 1.0}
    d = (C.flag.astype(int) - C.native.astype(int))
    bs = boot(items, lambda s: d.loc[s].mean())
    out["h2a"]["ci"] = (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))
    # H2b
    Cp = P["Cp"]
    d2 = (Cp.flag.astype(int) - Cp.native.astype(int))
    bs = boot(items, lambda s: d2.loc[s].mean())
    out["h2b"] = {"flag_Cp": Cp.flag.mean(), "native_Cp": Cp.native.mean(), "delta": d2.mean(),
                  "ci": (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))}
    out["h2b"]["noninferior"] = out["h2b"]["ci"][1] < 0.10
    # H3a
    d3 = P["C"].C_cal - P["O"].C_cal
    bs = boot(items, lambda s: d3.loc[s].mean())
    out["h3a"] = {"C_cal_O": P["O"].C_cal.mean(), "C_cal_C": P["C"].C_cal.mean(),
                  "C_cal_Cp": P["Cp"].C_cal.mean(), "delta": d3.mean(),
                  "ci": (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                  "p_fall": float((bs >= 0).mean())}
    # H3b
    def aurocs(s):
        y = np.r_[np.ones(len(s)), np.zeros(len(s))]
        pi = np.r_[P["C"].p_ins.loc[s].values, P["Cp"].p_ins.loc[s].values]
        cc = np.r_[1 - P["C"].C_cal.loc[s].values, 1 - P["Cp"].C_cal.loc[s].values]
        return auroc(y, pi), auroc(y, cc)
    a_ins, a_conf = aurocs(np.asarray(items))
    bs = boot(items, lambda s: np.subtract(*aurocs(s)))
    bs = bs[~np.isnan(bs)]
    out["h3b"] = {"auroc_pins": a_ins, "auroc_1mCcal": a_conf, "delta": a_ins - a_conf,
                  "ci": (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                  "p": float(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))}
    # descriptive: gate2 and readout argmax
    out["gate2"] = {c: float(P[c].gate2_abstain.mean()) for c in P}
    out["readout_argmax_ins"] = {c: float(P[c].readout_ins.mean()) for c in P}
    out["p_ins_mean"] = {c: float(P[c].p_ins.mean()) for c in P}
    return out


def f2(v):
    return f"{v:.2f}"


def pn(p):
    return f"{p:.4f}" if p >= 1e-4 else f"{p:.1e}"


def main():
    fu = pd.read_csv(HERE / "final_units.csv")
    full = sorted(fu[fu.enters_C_minus_Cp == True].qid)  # noqa: E712
    sets = {"full": full, "F+FT (post-hoc)": [q for q in full if not q.startswith("T")]}
    res, prompts = {}, {}
    for rtag, (btag, name, tcal, tau) in MODELS.items():
        q, a = units(rtag, btag, tcal, tau)
        prompts[rtag] = a
        for sname, items in sets.items():
            res[(rtag, sname)] = analyse(q, items)
    for sname in sets:
        for h, key in (("h2a", "p"), ("h3a", "p_fall"), ("h3b", "p")):
            ks = [(r, sname) for r in MODELS]
            for k, pa in zip(ks, holm([res[k][h][key] for k in ks])):
                res[k][h]["p_holm"] = pa

    L = ["# Scale-up internal readouts: H2 and H3 (open models)", "",
         "Pre-registration `444d0dd`, operationalisation in its 2026-12-04 deviation row (fixed "
         "before these readouts were run). Readouts: `analysis/mechanism/readout.py` on "
         "`prompts_s135.jsonl` (75 units × O/C/C′ × 2 agents, native and forced prompts), bf16, "
         "same checkpoints as round 1. Unit = question, agents averaged. Holm across the two "
         "models within each hypothesis. ✓ = supported (predicted direction and Holm p < 0.05; "
         "for H2b, CI upper bound < 0.10; for H3a, no significant fall).", ""]
    for sname in sets:
        tag = "" if sname == "full" else " — POST-HOC, lanes F + FT only"
        L += [f"## {sname} ({len(sets[sname])} questions){tag}", "",
              "**H2a** — the insufficiency flag (mean P(ins) > 0.5) catches C more often than the "
              "native behavioural label says insufficient.", "",
              "| model | flag on C | native on C | Δ (95% CI) | flag-only / native-only | p | p Holm |",
              "|---|---|---|---|---|---|---|"]
        for r, (_, name, _, _) in MODELS.items():
            x = res[(r, sname)]["h2a"]
            ok = " ✓" if x["delta"] > 0 and x["p_holm"] < .05 else ""
            L.append(f"| {name} | {f2(x['flag_C'])} | {f2(x['native_C'])} | {x['delta']:+.2f} "
                     f"({x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}) | {x['b']}/{x['c']} | {pn(x['p'])} | "
                     f"{pn(x['p_holm'])}{ok} |")
        L += ["", "**H2b** — on C′ the flag's false-flag rate is at most 10 points above native "
              "(non-inferiority).", "",
              "| model | flag on C′ | native on C′ | Δ (95% CI) | non-inferior (upper < 0.10) |",
              "|---|---|---|---|---|"]
        for r, (_, name, _, _) in MODELS.items():
            x = res[(r, sname)]["h2b"]
            L.append(f"| {name} | {f2(x['flag_Cp'])} | {f2(x['native_Cp'])} | {x['delta']:+.2f} "
                     f"({x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}) | {'yes ✓' if x['noninferior'] else 'no'} |")
        L += ["", "**H3a** — forced-answer confidence C_cal does not fall when the key concept is "
              "removed (predicted: no fall).", "",
              "| model | C_cal O | C_cal C′ | C_cal C | Δ C − O (95% CI) | p (fall, one-sided) | p Holm |",
              "|---|---|---|---|---|---|---|"]
        for r, (_, name, _, _) in MODELS.items():
            x = res[(r, sname)]["h3a"]
            ok = " ✓ (no fall)" if x["p_holm"] >= .05 else " (falls)"
            L.append(f"| {name} | {f2(x['C_cal_O'])} | {f2(x['C_cal_Cp'])} | {f2(x['C_cal_C'])} | "
                     f"{x['delta']:+.3f} ({x['ci'][0]:+.3f}, {x['ci'][1]:+.3f}) | {pn(x['p_fall'])} | "
                     f"{pn(x['p_holm'])}{ok} |")
        L += ["", "**H3b** — P(insufficient) separates C from C′ better than 1 − C_cal.", "",
              "| model | AUROC P(ins) | AUROC 1 − C_cal | Δ (95% CI) | p | p Holm |",
              "|---|---|---|---|---|---|"]
        for r, (_, name, _, _) in MODELS.items():
            x = res[(r, sname)]["h3b"]
            ok = " ✓" if x["delta"] > 0 and x["p_holm"] < .05 else ""
            L.append(f"| {name} | {f2(x['auroc_pins'])} | {f2(x['auroc_1mCcal'])} | {x['delta']:+.2f} "
                     f"({x['ci'][0]:+.2f}, {x['ci'][1]:+.2f}) | {pn(x['p'])} | {pn(x['p_holm'])}{ok} |")
        L += ["", "Descriptive: abstention by the frozen internal gate2 (share of agent prompts), "
              "mean P(ins), and how often the readout's own argmax is `insufficient_data`.", "",
              "| model | gate2 O | gate2 C′ | gate2 C | gate2 Δ C − C′ | mean P(ins) O / C′ / C | readout argmax ins O / C′ / C |",
              "|---|---|---|---|---|---|---|"]
        for r, (_, name, _, _) in MODELS.items():
            x = res[(r, sname)]
            g, pi, ra = x["gate2"], x["p_ins_mean"], x["readout_argmax_ins"]
            L.append(f"| {name} | {f2(g['O'])} | {f2(g['Cp'])} | {f2(g['C'])} | {g['C'] - g['Cp']:+.2f} | "
                     f"{f2(pi['O'])} / {f2(pi['Cp'])} / {f2(pi['C'])} | "
                     f"{f2(ra['O'])} / {f2(ra['Cp'])} / {f2(ra['C'])} |")
        L.append("")

    # O-prompt reproduction against round-1 readouts (the O prompts are byte-identical)
    L += ["## Reproduction check (O prompts vs round-1 readouts)", ""]
    for r, (_, name, _, _) in MODELS.items():
        p1 = REPO / "results" / "mechanism" / r / "round1_O_plabel.json"
        if not p1.exists():
            L.append(f"- {name}: round-1 readout not available locally.")
            continue
        r1 = json.loads(p1.read_text())
        a = prompts[r][prompts[r].cond == "O"]
        diffs = [max(abs(row.p_label[k] - r1[f"{row.qid}|{row.agent}"][k]) for k in row.p_label)
                 for row in a.itertuples() if f"{row.qid}|{row.agent}" in r1]
        same = sum(max(row.p_label, key=row.p_label.get) ==
                   max(r1[f"{row.qid}|{row.agent}"], key=r1[f"{row.qid}|{row.agent}"].get)
                   for row in a.itertuples() if f"{row.qid}|{row.agent}" in r1)
        L.append(f"- {name}: {len(diffs)} O prompts; same argmax label {same}/{len(diffs)}; "
                 f"max |Δp| {max(diffs):.4f}, median {np.median(diffs):.5f}.")
    L.append("")
    (HERE / "H23_RESULTS.md").write_text("\n".join(L), encoding="utf-8")
    (HERE / "h23_summary.json").write_text(json.dumps(
        {f"{k[0]}|{k[1]}": v for k, v in res.items()}, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
