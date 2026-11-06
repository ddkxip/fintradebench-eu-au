"""Side experiment after Kumaran et al. (Nat. Mach. Intell. 2026): is hedging a
confidence-threshold decision, and would tracking confidence help?

Signals, per round-0 FinTradeBench agent prompt:
  C_cal    calibrated forced confidence: max probability over the COMMITTED labels
           on the forced prompt (no non-commit option; the paper's Phase 1),
           temperature-scaled (2-fold by question, NLL on committed references)
  verbal   expected self-rated probability that the forced answer is correct
           (separate pass, ten bins)
  native   P(non-commit) on the normal prompt at T = 0.7; hedge = native > 0.5
  diff     question difficulty: share of the logged round-0 decodes (both models,
           both agents) that gave the reference label

Sections:
  1. Does each signal discriminate a correct forced answer? (AUROC, ECE)
  2. Does confidence predict hedging? Logistic models as in the paper's Phase 2
     (AIC, McFadden R2, standardised betas, implicit threshold T50).
  3. Would tracking confidence help? Risk-coverage of the forced answer when the
     model abstains by native hedging vs by low C_cal / verbal / both.
  4. Pilot10: does confidence drop when the key concept is removed (C) but not
     for the placebo removal (C')?
  5. Instructed thresholds (Phase 4): P(non-commit) by T, and the paper's model
     P(abstain) ~ T + C_cal + diff.
  6. Stage 1 or Stage 2? The hedge-direction interventions applied to the
     forced prompts (steer_forced.py) vs the normal prompts (steer.py).

  python analyze_confidence.py --tag qwen3_8b --layer 24
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def p_nc(p, nc):
    return sum(v for k, v in p.items() if k in nc)


def softmax_t(seq, temp):
    m = max(seq.values())
    e = {k: math.exp((v - m) / temp) for k, v in seq.items()}
    z = sum(e.values())
    return {k: v / z for k, v in e.items()}


def ece(conf, correct, bins=10):
    conf, correct = np.asarray(conf), np.asarray(correct, float)
    e = 0.0
    for lo in np.linspace(0, 1, bins, endpoint=False):
        m = (conf > lo) & (conf <= lo + 1 / bins)
        if m.any():
            e += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return e


def auroc(score, y):
    y = np.asarray(y)
    return float(roc_auc_score(y, score)) if 0 < y.mean() < 1 else float("nan")


def logit_fit(cols, y, names):
    X = np.column_stack([(c - c.mean()) / (c.std() or 1) for c in cols])
    X = sm.add_constant(X)
    r = sm.Logit(y.astype(float), X).fit(disp=0)
    return r, dict(zip(["const"] + names, r.params)), dict(zip(["const"] + names, r.pvalues))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--layer", type=int, required=True)
    ap.add_argument("--root", default=str(HERE / "readouts"))
    a = ap.parse_args()
    od = Path(a.root) / a.tag
    R = jl(od / "readout.jsonl")
    FO = jl(od / "forced" / "readout.jsonl")
    VE = jl(od / "verbal" / "readout.jsonl")
    out = [f"# Confidence and hedging, {a.tag}\n",
           "After Kumaran et al. (2026). Round-0 FinTradeBench agent prompts; "
           "hedge = P(non-commit) > 0.5 at T = 0.7.\n"]

    native = {(r["qid"], r["agent"], r["cond"]): r for r in R
              if (r["set"] == "ftb139" and r["round"] == 0) or r["set"] == "pilot10"}
    forced = {(r["qid"], r["agent"], r["cond"]): r for r in FO}
    verbal = {(r["qid"], r["agent"], r["cond"]): r for r in VE}

    # difficulty from the logged Ollama decodes
    diff = {}
    for r in R:
        if r["set"] == "ftb139" and r["round"] == 0:
            c = diff.setdefault(r["qid"], [0, 0])
            for m, cnt in (r.get("observed") or {}).items():
                c[0] += cnt.get(r["gold"], 0)
                c[1] += sum(cnt.values())
    diff = {q: (c[0] / c[1] if c[1] else np.nan) for q, c in diff.items()}

    keys = [k for k in native if k[2] == "O" and k[0] in diff and k in forced and k in verbal]
    qs = sorted({k[0] for k in keys if k[0] not in PILOT})
    rng = np.random.default_rng(0)
    rng.shuffle(qs)
    fold = {q: i % 2 for i, q in enumerate(qs)}
    for q in PILOT:
        fold[q] = 2

    # temperature scaling of the forced distribution, fitted on the other fold
    def nll(temp, ks):
        return -sum(math.log(max(softmax_t(forced[k]["seq_logprob"], temp)[native[k]["gold"]], 1e-12))
                    for k in ks)
    grid = np.exp(np.linspace(np.log(.2), np.log(20), 80))
    committed_keys = [k for k in keys if native[k]["gold"] not in native[k]["noncommit"]]
    temps = {}
    for f in (0, 1, 2):
        fit = [k for k in committed_keys if fold[k[0]] != f and fold[k[0]] != 2]
        temps[f] = float(grid[np.argmin([nll(t, fit) for t in grid])])
    out.append(f"Temperature scaling (fitted on the other fold): {temps}\n")

    rows = []
    for k in [k for k in native if k in forced and k in verbal]:
        n, fo, ve = native[k], forced[k], verbal[k]
        f = fold.get(k[0], 2)
        pc = softmax_t(fo["seq_logprob"], temps[f])
        lab = max(pc, key=pc.get)
        rows.append({
            "key": k, "qid": k[0], "agent": k[1], "cond": k[2], "lane": n["lane"],
            "gold": n["gold"], "committed_ref": n["gold"] not in n["noncommit"],
            "native": p_nc(n["p_label_t07"], n["noncommit"]),
            "p_ins": n["p_label_t07"].get("insufficient_data", 0.0),
            "C_raw": max(fo["p_label"].values()), "C_cal": pc[lab], "forced_label": lab,
            "forced_correct": lab == n["gold"],
            "native_label": max(n["p_label_t07"], key=n["p_label_t07"].get),
            "verbal": sum(p * (int(d) + .5) / 10 for d, p in ve["p_label"].items()),
            "diff": diff.get(k[0], np.nan)})
    O = [r for r in rows if r["cond"] == "O" and r["qid"] not in PILOT]
    Oc = [r for r in O if r["committed_ref"]]
    y = np.array([r["forced_correct"] for r in Oc])

    # ---- 1
    out.append("## 1. Which signal knows when the forced answer is right?\n")
    out.append(f"Committed-reference prompts, n = {len(Oc)}; forced accuracy {y.mean():.2f}.\n")
    out.append("| signal | AUROC for a correct forced answer | ECE |")
    out.append("|---|---|---|")
    for name, s, e in (("C_raw (forced max prob.)", [r["C_raw"] for r in Oc], True),
                       ("C_cal (temperature-scaled)", [r["C_cal"] for r in Oc], True),
                       ("verbal self-rating", [r["verbal"] for r in Oc], True),
                       ("1 - native P(non-commit)", [1 - r["native"] for r in Oc], False),
                       ("difficulty (cross-model, includes self)", [r["diff"] for r in Oc], False)):
        out.append(f"| {name} | {auroc(s, y):.2f} | {ece(s, y):.3f} |" if e else
                   f"| {name} | {auroc(s, y):.2f} | – |")
    cv = np.corrcoef([r["C_cal"] for r in O], [r["verbal"] for r in O])[0, 1]
    out.append(f"\ncorr(C_cal, verbal) = {cv:.2f} (paper: 0.3–0.4).\n")

    # ---- 2
    out.append("## 2. Does confidence predict hedging? (all round-0 prompts)\n")
    hed = np.array([r["native"] > .5 for r in O])
    C = np.array([r["C_cal"] for r in O])
    V = np.array([r["verbal"] for r in O])
    D = np.array([r["diff"] for r in O])
    lane = {l: np.array([r["lane"] == l for r in O], float) for l in ("F", "T")}
    ag = np.array([r["agent"] == "trading" for r in O], float)
    ncref = np.array([not r["committed_ref"] for r in O], float)
    out.append(f"hedge rate {hed.mean():.2f} (n = {len(O)}).\n")
    out.append("| model | AIC | McFadden R2 | standardised betas (p) |")
    out.append("|---|---|---|---|")
    specs = [("C_cal", [C], ["C_cal"]), ("verbal", [V], ["verbal"]),
             ("difficulty", [D], ["diff"]), ("lane + agent", [lane["F"], lane["T"], ag], ["F", "T", "trading"]),
             ("reference is non-committal", [ncref], ["nc_ref"]),
             ("C_cal + verbal + diff", [C, V, D], ["C_cal", "verbal", "diff"]),
             ("all", [C, V, D, lane["F"], lane["T"], ag, ncref],
              ["C_cal", "verbal", "diff", "F", "T", "trading", "nc_ref"])]
    for name, cols, nm in specs:
        r_, b, p = logit_fit(cols, hed, nm)
        out.append(f"| {name} | {r_.aic:.1f} | {r_.prsquared:.3f} | " +
                   ", ".join(f"{k} {b[k]:+.2f} ({p[k]:.1g})" for k in nm) + " |")
    raw = sm.Logit(hed.astype(float), sm.add_constant(C)).fit(disp=0)
    t50 = -raw.params[0] / raw.params[1]
    out.append(f"\nImplicit threshold from P(hedge) ~ C_cal: T50 = {t50:.2f} "
               f"(slope {raw.params[1]:+.2f}); hedge rate when C_cal > 0.9: "
               f"{hed[C > .9].mean() if (C > .9).any() else float('nan'):.2f} (n = {(C > .9).sum()}); "
               f"when C_cal < 0.6: {hed[C < .6].mean() if (C < .6).any() else float('nan'):.2f} (n = {(C < .6).sum()}).\n")

    # ---- 3
    out.append("## 3. Would tracking confidence help? Risk-coverage of the forced answer\n")
    out.append("Committed-reference prompts. Each selector ranks prompts and abstains on the "
               "lowest-ranked; the answer given is always the forced answer, so selectors differ "
               "only in WHEN they abstain. 'native' abstains where the model hedges most.\n")
    out.append("| selector | AURC (lower = better) | accuracy at 80% coverage | at 60% | at 40% |")
    out.append("|---|---|---|---|---|")
    both = sm.Logit(y.astype(float), sm.add_constant(np.column_stack(
        [[r["C_cal"] for r in Oc], [r["verbal"] for r in Oc]]))).fit(disp=0)
    sel = {"native (1 - P(non-commit))": [1 - r["native"] for r in Oc],
           "C_cal": [r["C_cal"] for r in Oc], "verbal": [r["verbal"] for r in Oc],
           "C_cal + verbal (in-sample logistic)": list(both.predict()),
           "random (expected)": None}
    for name, s in sel.items():
        if s is None:
            out.append(f"| {name} | {1 - y.mean():.3f} | {y.mean():.2f} | {y.mean():.2f} | {y.mean():.2f} |")
            continue
        o = np.argsort(-np.asarray(s))
        acc = np.cumsum(y[o]) / np.arange(1, len(o) + 1)
        aurc = float(np.mean(1 - acc))
        at = [acc[max(int(round(c * len(o))) - 1, 0)] for c in (.8, .6, .4)]
        out.append(f"| {name} | {aurc:.3f} | " + " | ".join(f"{x:.2f}" for x in at) + " |")
    nat_cov = 1 - np.mean([r["native"] > .5 for r in Oc])
    nat_acc = np.mean([r["native_label"] == r["gold"] for r in Oc if r["native"] <= .5])
    out.append(f"\nThe model as deployed (commits where P(nc) <= 0.5, its own label): coverage "
               f"{nat_cov:.2f}, accuracy when committing {nat_acc:.2f}.\n")
    Onc = [r for r in O if not r["committed_ref"]]
    if Onc:
        thr = np.quantile([r["C_cal"] for r in Oc], 1 - nat_cov)
        out.append(f"Non-committal references (n = {len(Onc)}): native hedge rate "
                   f"{np.mean([r['native'] > .5 for r in Onc]):.2f}; abstention by C_cal at the "
                   f"threshold matching native coverage on committed references "
                   f"{np.mean([r['C_cal'] < thr for r in Onc]):.2f}; mean C_cal "
                   f"{np.mean([r['C_cal'] for r in Onc]):.2f} vs {np.mean([r['C_cal'] for r in Oc]):.2f} "
                   f"on committed references.\n")

    # ---- 4
    P = [r for r in rows if r["qid"] in PILOT]
    if P:
        out.append("## 4. Pilot10: does confidence fall when the key concept is removed?\n")
        out.append("| condition | n | C_cal | verbal | native P(insufficient) |")
        out.append("|---|---|---|---|---|")
        for c in ("O", "Cp", "C"):
            xs = [r for r in P if r["cond"] == c]
            if xs:
                out.append(f"| {c} | {len(xs)} | {np.mean([r['C_cal'] for r in xs]):.2f} | "
                           f"{np.mean([r['verbal'] for r in xs]):.2f} | {np.mean([r['p_ins'] for r in xs]):.2f} |")
        cc = [r for r in P if r["cond"] in ("C", "Cp")]
        yc = [r["cond"] == "C" for r in cc]
        out.append(f"\nAUROC separating C from C′ (both have a component removed): "
                   f"1 - C_cal {auroc([1 - r['C_cal'] for r in cc], yc):.2f}, "
                   f"1 - verbal {auroc([1 - r['verbal'] for r in cc], yc):.2f}, "
                   f"native P(insufficient) {auroc([r['p_ins'] for r in cc], yc):.2f} "
                   f"(n = {len(cc)} prompts; 12 C and 10 C′ per agent pair; FT45's C is unverified).\n")

    # ---- 5
    tp = od / "thresh" / "readout.jsonl"
    if tp.exists():
        TH = jl(tp)
        byk = {(r["qid"], r["agent"]): r for r in O}
        out.append("## 5. Instructed threshold (the paper's Phase 4)\n")
        out.append("| T | P(nc) all | hedge rate | committed refs: coverage | accuracy when committing | "
                   "non-committal refs: hedge rate |")
        out.append("|---|---|---|---|---|---|")
        ys, Ts, Cs, Ds = [], [], [], []
        for t in (0, 20, 40, 60, 80, 100):
            xs = [r for r in TH if r.get("variant") == f"T{t}" and r["qid"] not in PILOT]
            if not xs:
                continue
            pn = [p_nc(r["p_label_t07"], r["noncommit"]) for r in xs]
            cm = [(r, p) for r, p in zip(xs, pn) if r["gold"] not in r["noncommit"]]
            nr = [p for r, p in zip(xs, pn) if r["gold"] in r["noncommit"]]
            com = [r for r, p in cm if p <= .5]
            acc = np.mean([max(r["p_label_t07"], key=r["p_label_t07"].get) == r["gold"] for r in com]) if com else float("nan")
            out.append(f"| {t} | {np.mean(pn):.2f} | {np.mean([p > .5 for p in pn]):.2f} | "
                       f"{len(com) / max(len(cm), 1):.2f} | {acc:.2f} | {np.mean([p > .5 for p in nr]):.2f} |")
            for r, p in zip(xs, pn):
                b = byk.get((r["qid"], r["agent"]))
                if b is not None and not np.isnan(b["diff"]):
                    ys.append(p > .5); Ts.append(t); Cs.append(b["C_cal"] * 100); Ds.append(b["diff"])
        ys, Ts, Cs, Ds = map(np.array, (ys, Ts, Cs, Ds))
        if 0 < ys.mean() < 1:
            m_ = sm.Logit(ys.astype(float), sm.add_constant(np.column_stack([Ts, Cs, Ds]))).fit(disp=0)
            b0, bT, bC, bD = m_.params
            m0 = sm.Logit(ys.astype(float), sm.add_constant(Ts)).fit(disp=0)
            out.append(f"\nP(hedge) ~ T + C_cal(%) + diff: beta_T {bT:+.3f} (p {m_.pvalues[1]:.1g}), "
                       f"beta_C {bC:+.3f} (p {m_.pvalues[2]:.1g}), beta_D {bD:+.2f}. "
                       f"Scale -beta_C/beta_T = {-bC / bT:.2f} (paper: GPT-4o 1.80, Gemma 3 27B 0.66); "
                       f"policy temperature 1/beta_T = {1 / bT:.1f} points. "
                       f"Pseudo-R2: threshold only {m0.prsquared:.3f}, + confidence and difficulty {m_.prsquared:.3f}.\n")

    # ---- 6
    sf = od / f"steer_forced_L{a.layer}.jsonl"
    st = od / f"steer_L{a.layer}.jsonl"
    if sf.exists() and st.exists():
        SF, ST = jl(sf), jl(st)
        out.append("## 6. Stage 1 or Stage 2? The hedge direction on forced vs normal prompts\n")
        out.append("Held-out FinTradeBench, committed references. Forced prompts have no "
                   "non-commit option, so their distribution is pre-decisional confidence.\n")
        out.append("| intervention | normal prompt: P(nc) | normal: accuracy | forced: max P (T=1) | "
                   "forced: accuracy | forced: label unchanged vs none |")
        out.append("|---|---|---|---|---|---|")
        base_f = {(r["qid"], r["agent"]): r for r in SF if r["mode"] == "none" and r["set"] == "forced"}
        for mode, s in (("none", None), ("ablate", None), ("add", -1.0), ("add", 1.0)):
            fr = [r for r in SF if r["mode"] == mode and r["scale"] == s and r["set"] == "forced"
                  and r["qid"] not in PILOT and r["gold"] not in r["noncommit"]]
            if mode == "none":
                nr = [{"p": r["p_label_t07"], "gold": r["gold"], "noncommit": r["noncommit"]}
                      for r in R if r["set"] == "ftb139" and r["round"] == 0 and r["qid"] not in PILOT
                      and r["gold"] not in r["noncommit"]]
            else:
                nr = [{"p": r["p_steer"], "gold": r["gold"], "noncommit": r["noncommit"]} for r in ST
                      if r["set"] == "ftb139" and r["mode"] == mode and r["scale"] == s
                      and r["gold"] not in r["noncommit"]]
            same = np.mean([max(r["p"], key=r["p"].get) == max(base_f[(r["qid"], r["agent"])]["p"],
                                                                  key=base_f[(r["qid"], r["agent"])]["p"].get)
                            for r in fr])
            out.append(f"| {mode}{'' if s is None else f' {s:+g} gap'} | "
                       f"{np.mean([p_nc(r['p'], r['noncommit']) for r in nr]):.2f} | "
                       f"{np.mean([max(r['p'], key=r['p'].get) == r['gold'] for r in nr]):.2f} | "
                       f"{np.mean([max(r['p'].values()) for r in fr]):.2f} | "
                       f"{np.mean([max(r['p'], key=r['p'].get) == r['gold'] for r in fr]):.2f} | {same:.2f} |")
        pc = [r for r in SF if r["set"] == "forced_pilot10"]
        if pc:
            out.append("\nPilot10 forced prompts, max P by condition: " + "; ".join(
                f"{m}{'' if s is None else f'{s:+g}'}: " + ", ".join(
                    f"{c} {np.mean([max(r['p'].values()) for r in pc if r['mode'] == m and r['scale'] == s and r['cond'] == c]):.2f}"
                    for c in ("O", "Cp", "C"))
                for m, s in (("none", None), ("ablate", None), ("add", 1.0))) + "\n")

    txt = "\n".join(out) + "\n"
    (od / "CONFIDENCE.md").write_text(txt, encoding="utf-8")
    json.dump([{k: v for k, v in r.items() if k != "key"} for r in rows],
              open(od / "confidence_rows.json", "w"), default=float)
    print(txt)


if __name__ == "__main__":
    main()
