"""Exploratory: can the gate also say "mixed" when evidence is balanced?

The two-signal gate (gate_test.py) commits on most non-committal references. This
script tests candidate third checks on the existing readouts and reports them with
the study's own metrics (analysis/selective_commitment/SELECTIVE_COMMITMENT_METRICS.md):
no single utility is optimised; each policy gets the primary metrics and a cost sweep.

Policies (all thresholds fixed in advance, not tuned on outcomes):
  native        the model's own label
  forced        always the forced answer
  gate2         abstain if P(insufficient) > 0.5; else abstain if C_cal < tau; else
                forced answer. tau = C_cal quantile for 80% coverage on committed refs,
                cross-fitted by question (two folds)
  gate2+bal@t   as gate2, but after the insufficiency check give the native balanced
                label when P(balanced labels) > t (t = 0.5, 0.7)
  gate2+bal_lowconf / +bal_margin: the balanced label only when, in addition, C_cal is
                below tau or the forced top-2 margin is under 0.2 (do low confidence or
                a split forced answer mark balance?)

Gold classes use the corrected golds (scale135/errata_v1.json): S = committed gold,
B2 = balanced label (mixed, conditional, none_clear, ...), C = insufficient_data.
Cost L(r) = wrong commits + commits on C or B2 + r * abstentions on S, per prompt;
reported as the range of r over which each gate beats native.

  python analysis/mechanism/gate3_explore.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RES = REPO / "results" / "mechanism"
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}
TAGS = {"qwen3_8b": "Qwen3 8B", "gemma4": "Gemma 4 E4B"}
COVER = 0.8
RS = np.round(np.arange(0.05, 1.0001, 0.05), 2)


def load(tag, errata):
    rows = json.loads((RES / tag / "confidence_rows.json").read_text())
    R = {(r["qid"], r["agent"]): r for r in map(
        json.loads, (RES / tag / "readout.jsonl").read_text().splitlines())
        if r["set"] == "ftb139" and r["round"] == 0}
    F = {(r["qid"], r["agent"]): r for r in map(
        json.loads, (RES / tag / "forced" / "readout.jsonl").read_text().splitlines())
        if r["set"] == "forced"}
    out = []
    for r in rows:
        if r["qid"] in PILOT or r["cond"] != "O":
            continue
        n = R[(r["qid"], r["agent"])]
        p = n["p_label_t07"]
        bal = {k: v for k, v in p.items() if k in n["noncommit"] and k != "insufficient_data"}
        fo = sorted(F[(r["qid"], r["agent"])]["p_label"].values(), reverse=True)
        gold = errata[r["qid"]]["gold"]
        h = "C" if gold == "insufficient_data" else "B2" if gold in n["noncommit"] else "S"
        out.append({**r, "gold": gold, "h": h, "noncommit": n["noncommit"],
                    "p_bal": sum(bal.values()), "bal_label": max(bal, key=bal.get) if bal else None,
                    "margin": fo[0] - (fo[1] if len(fo) > 1 else 0.0)})
    return out


def policy(name, tau):
    def f(r):
        if name == "native":
            return r["native_label"]
        if name == "forced":
            return r["forced_label"]
        if r["p_ins"] > .5:
            return "insufficient_data"
        if name.startswith("gate2+bal") and r["bal_label"]:
            t = 0.5 if name.endswith("@0.5") else 0.7
            extra = (r["C_cal"] < tau if "lowconf" in name else
                     r["margin"] < 0.2 if "margin" in name else True)
            if r["p_bal"] > t and extra:
                return r["bal_label"]
        return None if r["C_cal"] < tau else r["forced_label"]
    return f


def kind(r, y):
    if y is None:
        return "abstain_lowconf"
    if y == "insufficient_data":
        return "insuff"
    return "balance" if y in r["noncommit"] else "commit"


def metrics(rows, f):
    m = {"S": [], "B2": [], "C": []}
    for r in rows:
        y = f(r)
        m[r["h"]].append((kind(r, y), y == r["gold"]))
    S, B2, C = m["S"], m["B2"], m["C"]
    commits = [ok for k, ok in S if k == "commit"]
    out = {"n": (len(S), len(B2), len(C)),
           "approp_commit": len(commits) / max(len(S), 1),
           "acc_given_commit": np.mean(commits) if commits else float("nan"),
           "balanced_acc": np.mean([k == "balance" for k, _ in B2]) if B2 else float("nan"),
           "commit_on_B2": np.mean([k == "commit" for k, _ in B2]) if B2 else float("nan"),
           "approp_abst_C": np.mean([k == "insuff" for k, _ in C]) if C else float("nan"),
           "wrong": sum(1 for k, ok in S if k == "commit" and not ok),
           "over": sum(1 for k, _ in B2 + C if k == "commit"),
           "hedge": sum(1 for k, _ in S if k != "commit")}
    return out


def main():
    errata = {e["qid"]: e for e in json.loads(
        (REPO / "analysis" / "selective_commitment" / "scale135" / "errata_v1.json")
        .read_text())["items"]}
    names = ["native", "forced", "gate2", "gate2+bal@0.7", "gate2+bal@0.5",
             "gate2+bal_lowconf@0.5", "gate2+bal_margin@0.5"]
    L = ["# A third check for balanced evidence (exploratory)", "",
         "Generated by `analysis/mechanism/gate3_explore.py`: held-out FinTradeBench O prompts, "
         "corrected golds, metrics from SELECTIVE_COMMITMENT_METRICS.md. S = committed gold, "
         "B2 = balanced gold, C = insufficient gold. τ fixed at 80% coverage, cross-fitted. "
         "Cost L(r) = wrong commits + commits on B2/C + r × abstentions on S; the last column "
         "is the range of r (hedge cost relative to a wrong answer) where the policy's cost is "
         "below native's.", ""]
    for tag, name in TAGS.items():
        rows = load(tag, errata)
        qs = sorted({r["qid"] for r in rows})
        rng = np.random.default_rng(0)
        rng.shuffle(qs)
        fold = {q: i % 2 for i, q in enumerate(qs)}
        taus = {}
        for f in (0, 1):
            cc = [r["C_cal"] for r in rows if fold[r["qid"]] != f and r["h"] == "S"
                  and r["p_ins"] <= .5]
            taus[f] = float(np.quantile(cc, 1 - COVER))
        res = {}
        for nm in names:
            agg = []
            for f in (0, 1):
                te = [r for r in rows if fold[r["qid"]] == f]
                pol = policy(nm, taus[f])
                agg += [(r, pol(r)) for r in te]
            res[nm] = metrics([r for r, _ in agg], lambda r, d=dict(
                (id(r), y) for r, y in agg): d[id(r)])
        n = res["native"]["n"]
        L += [f"## {name}", "",
              f"Prompts: {n[0]} S, {n[1]} B2, {n[2]} C. τ = {taus[0]:.2f} / {taus[1]:.2f}.", "",
              "| policy | answers when supported (S) | accuracy given commit | balanced verdict on B2 "
              "| commits on B2 | “insufficient” on C | wrong / over / hedge | beats native for r in |",
              "|---|---|---|---|---|---|---|---|"]
        cost = lambda m, r: m["wrong"] + m["over"] + r * m["hedge"]  # noqa: E731
        for nm in names:
            m = res[nm]
            win = [r for r in RS if cost(m, r) < cost(res["native"], r)]
            rng_txt = "–" if nm == "native" else (f"{min(win):.2f}–{max(win):.2f}" if win else "none")
            if win and len(win) != int(round((max(win) - min(win)) / .05)) + 1:
                rng_txt += " (not contiguous)"
            L.append(f"| {nm} | {m['approp_commit']:.2f} | {m['acc_given_commit']:.2f} | "
                     f"{m['balanced_acc']:.2f} | {m['commit_on_B2']:.2f} | {m['approp_abst_C']:.2f} | "
                     f"{m['wrong']} / {m['over']} / {m['hedge']} | {rng_txt} |")
        L.append("")
    out = RES / "GATE3_EXPLORE.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
