"""Apply the pre-registered adjudication rule (PREREGISTRATION.md §2) to the scale-up review.

Gate decisions per item (three booleans):
  gold : gold_agree == "agree"
  C    : c_matches == "yes" and c_defect == "none"
  C'   : cp_same_answer == "yes" and cp_defect == "none"

Rule: on the 16-item calibration sample, if the human agrees with one agent on >= 80% of the
48 gate decisions and with that agent more often than the other, that agent decides the
remaining disputed items; otherwise the human reviews all disputed items.
Sampled items take the human's verdict; undisputed items take the shared agent verdict.

Also reports a consistency check: rows where the sufficiency label contradicts the gate
answer (C judged sufficient but "matches insufficient" = yes, and similar), so they can be
confirmed by the reviewer. The rule itself uses the gate fields exactly as defined.

Writes scale135/ADJUDICATION.md and scale135/final_units.csv
  python analysis/selective_commitment/scale135/adjudicate.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
R = SC / "agent_review" / "responses" / "scale135_"
GATES = ("gold", "C", "Cp")


def gates(d: pd.DataFrame, q: str) -> tuple[bool, bool, bool]:
    return (d.at[q, "gold_agree"] == "agree",
            d.at[q, "c_matches"] == "yes" and d.at[q, "c_defect"] == "none",
            d.at[q, "cp_same_answer"] == "yes" and d.at[q, "cp_defect"] == "none")


def contradictions(d: pd.DataFrame, q: str) -> list[str]:
    out = []
    if d.at[q, "c_matches"] == "yes" and d.at[q, "c_suff_label"] not in ("C",):
        out.append(f"C labelled {d.at[q, 'c_suff_label']} but 'matches insufficient' = yes")
    if d.at[q, "c_matches"] == "no" and d.at[q, "c_suff_label"] == "C":
        out.append("C labelled insufficient but 'matches insufficient' = no")
    if d.at[q, "cp_same_answer"] == "yes" and d.at[q, "cp_suff_label"] == "C":
        out.append("C' labelled insufficient but 'same answer' = yes")
    return out


def main() -> None:
    ag = {a: pd.read_csv(f"{R}{a}_phase1.csv", dtype=str).set_index("qid").join(
        pd.read_csv(f"{R}{a}_phase2.csv", dtype=str).set_index("qid"))
        for a in ("codex", "antigravity")}
    hu = pd.read_csv(HERE / "responses" / "scale135_human_review.csv", dtype=str).set_index("qid")
    cal = json.loads((HERE / "calibration_sample.json").read_text())
    el = pd.read_csv(HERE / "eligibility.csv").set_index("qid")
    items = list(el[el.eligible].index)
    sample, disputed = cal["sample"], set(cal["disputed"])
    assert set(sample) <= set(hu.index), "human review missing sampled items"

    # agreement on the sample
    agree = {a: 0 for a in ag}
    per_gate = {a: {g: 0 for g in GATES} for a in ag}
    rows = []
    for q in sample:
        h = gates(hu, q)
        row = {"qid": q, "human": h}
        for a in ag:
            v = gates(ag[a], q)
            row[a] = v
            for g, x, y in zip(GATES, h, v):
                agree[a] += x == y
                per_gate[a][g] += x == y
        rows.append(row)
    n_dec = 3 * len(sample)
    rate = {a: agree[a] / n_dec for a in ag}
    best = max(rate, key=rate.get)
    other = min(rate, key=rate.get)
    rule_met = rate[best] >= 0.80 and rate[best] > rate[other]
    decider = best if rule_met else "human (full review required)"

    # final verdicts
    final = []
    for q in items:
        if q in sample:
            g, src = gates(hu, q), "human"
        elif q in disputed:
            g, src = (gates(ag[best], q), best) if rule_met else ((None,) * 3, "pending_human")
        else:
            g, src = gates(ag["codex"], q), "agents_agree"
        enter = None if g[0] is None else (g[0] and g[1])
        final.append({"qid": q, "lane": el.at[q, "lane"], "c_rule": el.at[q, "c_rule"] if "c_rule" in el else "",
                      "source": src, "gold_ok": g[0], "c_ok": g[1], "cp_ok": g[2],
                      "enters_C_minus_O": enter,
                      "enters_C_minus_Cp": None if enter is None else (enter and g[2])})
    fd = pd.DataFrame(final)
    fd.to_csv(HERE / "final_units.csv", index=False)

    n_full = int(fd.enters_C_minus_Cp.fillna(False).sum())
    n_co = int(fd.enters_C_minus_O.fillna(False).sum())
    flags = [(q, c) for q in sample for c in contradictions(hu, q)]

    L = ["# Scale-up adjudication (pre-registered rule, PREREGISTRATION.md §2)", "",
         f"Calibration sample: {len(sample)} of {len(disputed)} disputed items, {n_dec} gate decisions.", "",
         "| agent | agreement with human | gold | C | C′ |", "|---|---|---|---|---|"]
    for a in ag:
        L.append(f"| {a} | {agree[a]}/{n_dec} = {rate[a]:.2f} | "
                 + " | ".join(f"{per_gate[a][g]}/{len(sample)}" for g in GATES) + " |")
    L += ["", f"**Rule outcome:** {'met' if rule_met else 'NOT met'} — "
          f"{'the remaining disputed items take ' + best + chr(39) + 's verdict.' if rule_met else 'the human reviews every disputed item.'}",
          "", "## Final unit set", "",
          f"- Items entering every contrast (gold, C and C′ pass): **{n_full}**",
          f"- Items entering C − O only (C′ fails): {n_co - n_full}",
          f"- Items excluded (gold or C fails): {len(items) - n_co}",
          f"- Proceed threshold (≥ 50 units on the primary C − C′ contrast): "
          f"**{'met' if n_full >= 50 else 'NOT met'}**", "",
          "By lane (enters every contrast / C − O total / eligible):", ""]
    for ln, g in fd.groupby("lane"):
        L.append(f"- {ln}: {int(g.enters_C_minus_Cp.fillna(False).sum())} / "
                 f"{int(g.enters_C_minus_O.fillna(False).sum())} / {len(g)}")
    L += ["", "By source of the verdict:", ""]
    for s, g in fd.groupby("source"):
        L.append(f"- {s}: {len(g)} items, {int(g.enters_C_minus_Cp.fillna(False).sum())} enter every contrast")
    L += ["", "## Sampled items (human vs agents; G/C/C′ pass = 1)", "",
          "| qid | human | codex | antigravity |", "|---|---|---|---|"]
    fmt = lambda t: "".join("1" if x else "0" for x in t)
    for r in rows:
        L.append(f"| {r['qid']} | {fmt(r['human'])} | {fmt(r['codex'])} | {fmt(r['antigravity'])} |")
    L += ["", "## Consistency flags in the human sheet (for confirmation; the rule uses the gate fields)", ""]
    L += [f"- {q}: {c}" for q, c in flags] or ["- none"]
    (HERE / "ADJUDICATION.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
