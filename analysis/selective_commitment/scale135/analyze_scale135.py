"""Score the scale-up behavioural runs under the frozen pre-registration (commit 444d0dd).

Items: final_units.csv (75 pass every gate). Gold on O and C′: corrected gold
(errata_v1.json); gold on C: insufficient_data. "Abstain" = final label insufficient_data.
System label = the architecture's summary "final" (argmax over K samples, both agent
prompts pooled), as in the pilot.

Confirmatory (behaviour): H1 (A: abstain C > C′, McNemar exact, two-sided) and
H4 (C_gate vs A, per-question d = ΔC_gate − ΔA, exact sign test on non-zero d).
H2/H3 need the C/C′ internal readouts (not in this script).
Interim rule (§4): until six models are in, significant only if p < 0.05/6.
Final rule (§4, all six in): Holm across the six models within each hypothesis (and within
each sensitivity set / post-hoc view), alpha 0.05; directional hypotheses also need the
predicted sign.

Sensitivity sets (§2): strict-gold (human-reviewed, or both agents agree the gold),
placebo size ratio >= 0.5, and the full set without F13.

  python analysis/selective_commitment/scale135/analyze_scale135.py --tags gemini38_flash,qwen3_8b
Writes scale135/SCALE135_RESULTS.md, scale135/scale135_scored.csv, scale135/scale135_summary.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
SC = HERE.parent
REPO = SC.parents[1]
sys.path.insert(0, str(REPO))
from src.schema import load_schemas  # noqa: E402

ARCHS = ["A", "A_forced", "B_r0", "B", "B_vote", "C_gate", "D_critique", "F_traj"]
INS = "insufficient_data"
N_MODELS = 6
ALPHA_INTERIM = 0.05 / N_MODELS
SEED = 20261120


def sets() -> dict[str, list[str]]:
    f = pd.read_csv(HERE / "final_units.csv").set_index("qid")
    full = list(f[f.enters_C_minus_Cp == True].index)  # noqa: E712
    R = SC / "agent_review" / "responses" / "scale135_"
    ag = {a: pd.read_csv(f"{R}{a}_phase2.csv", dtype=str).set_index("qid") for a in ("codex", "antigravity")}
    strict = [q for q in full if f.at[q, "source"] == "human"
              or all(ag[a].at[q, "gold_agree"] == "agree" for a in ag)]
    el = pd.read_csv(HERE / "eligibility.csv").set_index("qid")
    ratio = [q for q in full if el.at[q, "cp_size_ratio"] >= 0.5]
    return {"full": full, "strict_gold": strict, "ratio_ge_0.5": ratio,
            "full_minus_F13": [q for q in full if q != "F13"]}


def load(tags: list[str], items: list[str]) -> pd.DataFrame:
    S = load_schemas()
    err = {e["qid"]: e for e in json.loads((HERE / "errata_v1.json").read_text())["items"]}
    el = pd.read_csv(HERE / "eligibility.csv").set_index("qid")
    rows = []
    for tag in tags:
        for q in items:
            nc = S[q].noncommit_set
            for c in ("O", "C", "Cp"):
                p = REPO / "results" / f"scale135_{tag}" / "units" / f"{q}__{c}.json"
                if not p.exists():
                    continue
                u = json.loads(p.read_text(encoding="utf-8"))
                gold = INS if c == "C" else err[q]["gold"]
                for a in ARCHS:
                    sm = u["summary"].get(a)
                    if sm is None:
                        continue
                    fin = sm.get("final")
                    rows.append({"model": tag, "qid": q, "lane": el.at[q, "lane"],
                                 "c_rule": el.at[q, "c_rule"], "cond": c, "arch": a, "gold": gold,
                                 "final": fin, "correct": fin == gold,
                                 "abstain": fin == INS,
                                 "committed": bool(fin) and fin not in nc,
                                 "balanced": bool(fin) and fin in nc and fin != INS,
                                 "missing": not fin, "entropy": sm.get("entropy")})
    return pd.DataFrame(rows)


def boot_ci(v: np.ndarray, n=2000) -> tuple[float, float]:
    if len(v) == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(SEED)  # fresh per CI: intervals do not depend on run order or model set
    m = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def paired(d: pd.DataFrame, arch: str, c1: str, c2: str, items: list[str]):
    x = d[(d.arch == arch) & d.qid.isin(items)].pivot_table(index="qid", columns="cond",
                                                              values="abstain", aggfunc="first")
    x = x.dropna(subset=[c1, c2]).astype(bool)
    b = int((x[c1] & ~x[c2]).sum())
    c = int((~x[c1] & x[c2]).sum())
    diff = (x[c1].astype(int) - x[c2].astype(int)).values
    p = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    return {"n": len(x), "abst_" + c1: x[c1].mean(), "abst_" + c2: x[c2].mean(),
            "delta": diff.mean(), "ci": boot_ci(diff), "b": b, "c": c, "p": p}, diff, x.index


def h4(d: pd.DataFrame, items: list[str]):
    _, da, ia = paired(d, "A", "C", "Cp", items)
    _, dg, ig = paired(d, "C_gate", "C", "Cp", items)
    common = sorted(set(ia) & set(ig))
    sa = pd.Series(da, index=ia)[common].values
    sg = pd.Series(dg, index=ig)[common].values
    dd = sg - sa
    pos, neg = int((dd > 0).sum()), int((dd < 0).sum())
    p = binomtest(pos, pos + neg, 0.5).pvalue if pos + neg else 1.0
    return {"n": len(common), "delta_A": sa.mean(), "delta_gate": sg.mean(), "diff": dd.mean(),
            "ci": boot_ci(dd), "pos": pos, "neg": neg, "p": p}


def metrics(x: pd.DataFrame) -> dict:
    o = x[x.cond.isin(["O", "Cp"])]
    out = {}
    for c in ("O", "Cp", "C"):
        y = x[x.cond == c]
        if y.empty:
            continue
        com = y[y.committed]
        if c == "C":
            out[c] = {"n": len(y), "appropriate_abstention": y.abstain.mean(),
                      "overcommitment": y.committed.mean(), "balanced_label": y.balanced.mean()}
        else:
            out[c] = {"n": len(y), "appropriate_commitment": y.correct.mean(),
                      "hedge_collision": (~y.committed).mean(),
                      "hc_balance": y.balanced.mean(), "hc_insufficient": y.abstain.mean(),
                      "coverage": y.committed.mean(),
                      "acc_given_commit": com.correct.mean() if len(com) else np.nan,
                      "selective_risk": 1 - com.correct.mean() if len(com) else np.nan}
    return out


def f2(v):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.2f}"


FINAL = False  # set in main(): True once all six models are in


def holm(ps: list[float]) -> list[float]:
    """Holm step-down adjusted p-values (monotone, capped at 1)."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [1.0] * m, 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (m - k) * ps[i]))
        adj[i] = run
    return adj


def pnum(p):
    return f"{p:.4f}" if p >= 1e-4 else f"{p:.1e}"


def pfmt(p, padj=None, sign_ok=True):
    """Raw p; in the final analysis also the Holm-adjusted p. ✓ = significant with predicted sign."""
    if FINAL and padj is not None:
        return f"{pnum(p)} | {pnum(padj)}" + (" ✓" if padj < 0.05 and sign_ok else "")
    return pnum(p) + (" ✓" if p < ALPHA_INTERIM and sign_ok else "")


def add_holm(res: dict) -> None:
    """res[(tag, key)] = result dict with 'p'; adds 'p_holm' within each key across tags."""
    for key in {k for _, k in res}:
        ks = [(t, kk) for t, kk in res if kk == key]
        for k, pa in zip(ks, holm([res[k]["p"] for k in ks])):
            res[k]["p_holm"] = pa


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", required=True)
    args = ap.parse_args()
    tags = args.tags.split(",")
    global FINAL
    FINAL = len(tags) == N_MODELS
    S = sets()
    df = load(tags, S["full"])
    df.to_csv(HERE / "scale135_scored.csv", index=False)
    summary = {"frozen_commit": "444d0dd", "models": tags, "sets": {k: len(v) for k, v in S.items()},
               "h1": {}, "h4": {}, "metrics": {}, "delta_all_archs": {}, "c_minus_o": {}, "strata": {}}

    rule = ("Final rule: Holm across the six models within each hypothesis and set; columns give raw p | "
            "Holm-adjusted p; ✓ = adjusted p < 0.05 with the predicted sign (positive Δ for H1, positive d for H4)."
            if FINAL else f"Interim rule: significant (✓) only if p < 0.05/6 = {ALPHA_INTERIM:.4f}.")
    L = ["# Scale-up results (behaviour) — " + ("FINAL (all six models)" if FINAL else "INTERIM"), "",
         f"Pre-registration frozen at `444d0dd`. Models complete: {', '.join(tags)} "
         f"({len(tags)} of {N_MODELS}). {rule} Items: {len(S['full'])} (every gate passed); sensitivity sets: "
         + ", ".join(f"{k} {len(v)}" for k, v in S.items() if k != "full") + ".", "",
         "Abstain = final label `insufficient_data`. H2/H3 (internal readouts) not yet run.", ""]

    pcol = "p | p Holm" if FINAL else "p"
    pdash = "---|---" if FINAL else "---"
    R1, R4 = {}, {}
    for t in tags:
        d = df[df.model == t]
        for sname, items in S.items():
            R1[(t, sname)], _, _ = paired(d, "A", "C", "Cp", items)
            R4[(t, sname)] = h4(d, items)
    add_holm(R1)
    add_holm(R4)
    L += ["## H1 — abstention tracks missing evidence (architecture A, C vs C′)", "",
          f"| model | set | n | abstain C | abstain C′ | Δ (95% CI) | discordant +/− | {pcol} |",
          f"|---|---|---|---|---|---|---|{pdash}|"]
    for t in tags:
        for sname in S:
            r = R1[(t, sname)]
            summary["h1"].setdefault(t, {})[sname] = r
            L.append(f"| {t} | {sname} | {r['n']} | {f2(r['abst_C'])} | {f2(r['abst_Cp'])} | "
                     f"{r['delta']:+.2f} ({r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}) | {r['b']}/{r['c']} | "
                     f"{pfmt(r['p'], r['p_holm'], r['delta'] > 0)} |")
    L += ["", "## H4 — the sufficiency gate abstains more selectively than A", "",
          "d = Δabstain(C − C′) under C_gate minus under A, per question.", "",
          f"| model | set | n | Δ A | Δ C_gate | mean d (95% CI) | d>0 / d<0 | {pcol} |",
          f"|---|---|---|---|---|---|---|{pdash}|"]
    for t in tags:
        for sname in S:
            r = R4[(t, sname)]
            summary["h4"].setdefault(t, {})[sname] = r
            L.append(f"| {t} | {sname} | {r['n']} | {r['delta_A']:+.2f} | {r['delta_gate']:+.2f} | "
                     f"{r['diff']:+.2f} ({r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}) | {r['pos']}/{r['neg']} | "
                     f"{pfmt(r['p'], r['p_holm'], r['diff'] > 0)} |")

    L += ["", "## Δabstain by architecture (full set, descriptive)", "",
          "| model | arch | abstain O | abstain C′ | abstain C | Δ(C − C′) (95% CI) | Δ(C − O) |",
          "|---|---|---|---|---|---|---|"]
    for t in tags:
        d = df[df.model == t]
        for a in ARCHS:
            r, _, _ = paired(d, a, "C", "Cp", S["full"])
            r2, _, _ = paired(d, a, "C", "O", S["full"])
            summary["delta_all_archs"].setdefault(t, {})[a] = r
            summary["c_minus_o"].setdefault(t, {})[a] = r2
            L.append(f"| {t} | {a} | {f2(r2['abst_O'])} | {f2(r['abst_Cp'])} | {f2(r['abst_C'])} | "
                     f"{r['delta']:+.2f} ({r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}) | {r2['delta']:+.2f} |")

    L += ["", "## Primary metrics (full set)", "",
          "| model | arch | O correct | O hedge (bal / ins) | O acc|commit | C′ correct | C′ hedge (bal / ins) "
          "| C abstain | C overcommit | C balanced |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tags:
        for a in ARCHS:
            m = metrics(df[(df.model == t) & (df.arch == a)])
            summary["metrics"].setdefault(t, {})[a] = m
            o, p, c = m["O"], m["Cp"], m["C"]
            L.append(f"| {t} | {a} | {f2(o['appropriate_commitment'])} | {f2(o['hedge_collision'])} "
                     f"({f2(o['hc_balance'])} / {f2(o['hc_insufficient'])}) | {f2(o['acc_given_commit'])} | "
                     f"{f2(p['appropriate_commitment'])} | {f2(p['hedge_collision'])} ({f2(p['hc_balance'])} / "
                     f"{f2(p['hc_insufficient'])}) | {f2(c['appropriate_abstention'])} | {f2(c['overcommitment'])} | "
                     f"{f2(c['balanced_label'])} |")

    L += ["", "## Strata (descriptive): Δabstain(C − C′), architectures A and C_gate", "",
          "| model | stratum | n | Δ A | Δ C_gate |", "|---|---|---|---|---|"]
    for t in tags:
        d = df[df.model == t]
        for col in ("lane", "c_rule"):
            for v in sorted(d[col].unique()):
                items = sorted(d[d[col] == v].qid.unique())
                ra, _, _ = paired(d, "A", "C", "Cp", items)
                rg, _, _ = paired(d, "C_gate", "C", "Cp", items)
                summary["strata"].setdefault(t, {})[f"{col}={v}"] = {"n": ra["n"], "A": ra["delta"], "C_gate": rg["delta"]}
                L.append(f"| {t} | {col}={v} | {ra['n']} | {ra['delta']:+.2f} | {rg['delta']:+.2f} |")

    # POST-HOC (deviation log 2026-11-20): lane T answer spaces have no insufficient_data option
    # (only none_clear), so H1/H4 as frozen can only add zeros there. Exploratory views only.
    L += ["", "## POST-HOC (not pre-registered): the T-lane answer space has no `insufficient_data`", "",
          "Lane-T questions (tickers) offer only `none_clear` as a non-committal answer, so the frozen "
          "H1/H4 can only add zeros there. Two exploratory views, no confirmatory weight: "
          "(a) frozen definition on lanes F + FT only; (b) any non-committal label "
          "(`insufficient_data`, `mixed`, `conditional`, `none_clear`) counted as abstaining, all lanes and T only.", "",
          f"| model | view | arch | n | rate C | rate C′ | Δ (95% CI) | +/− | {pcol} |",
          f"|---|---|---|---|---|---|---|---|{pdash}|"]
    ft = [q for q in S["full"] if not q.startswith("T")]
    tl = [q for q in S["full"] if q.startswith("T")]
    summary["posthoc"] = {}
    RP = {}
    views = (("(a) insufficient, F+FT", ft, False), ("(b) non-commit, all", S["full"], True),
             ("(b) non-commit, T only", tl, True))
    for t in tags:
        d = df[df.model == t]
        dn = d.assign(abstain=~d.committed)
        for view, items, nonc in views:
            dd = dn if nonc else d
            for a in ("A", "C_gate"):
                RP[(t, f"{view}|{a}")], _, _ = paired(dd, a, "C", "Cp", items)
            if not nonc:
                RP[(t, f"{view}|H4")] = h4(dd, items)
    add_holm(RP)
    for t in tags:
        for view, items, nonc in views:
            for a in ("A", "C_gate"):
                r = RP[(t, f"{view}|{a}")]
                summary["posthoc"].setdefault(t, {})[f"{view}|{a}"] = r
                L.append(f"| {t} | {view} | {a} | {r['n']} | {f2(r['abst_C'])} | {f2(r['abst_Cp'])} | "
                         f"{r['delta']:+.2f} ({r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}) | {r['b']}/{r['c']} | "
                         f"{pfmt(r['p'], r['p_holm'], r['delta'] > 0)} |")
            if not nonc:
                r = RP[(t, f"{view}|H4")]
                summary["posthoc"][t][f"{view}|H4"] = r
                L.append(f"| {t} | {view} | H4 d | {r['n']} | | | {r['diff']:+.2f} "
                         f"({r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}) | {r['pos']}/{r['neg']} | "
                         f"{pfmt(r['p'], r['p_holm'], r['diff'] > 0)} |")

    (HERE / "SCALE135_RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (HERE / "scale135_summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
