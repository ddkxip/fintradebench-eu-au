"""Merge the NA reviews into one decision per question (a proposal; nothing is overwritten).

Rule: on the 28 focus items the human decides (they were the items where the two agents'
actions differed, or both found the reference reading NA as information); on the other 23
the two agents agreed and their shared decision stands. Every row records who decided.

Writes na_review/NA_DECISIONS.csv and na_review/NA_REVIEW_RESULTS.md. The schema golds and
reference answers are NOT changed: relabels are proposals for a versioned errata layer.

  python analysis/selective_commitment/na_review/na_decisions.py
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SC = HERE.parent
RES = SC.parents[1] / "results" / "mechanism"


def main():
    items = {i["qid"]: i for i in json.loads((HERE / "na_items.json").read_text(encoding="utf-8"))}
    h = pd.read_csv(HERE / "responses" / "na_human_review.csv", dtype=str).set_index("qid")
    h = h[h.status == "done"]
    ag = {a: pd.read_csv(SC / "agent_review" / "responses" / f"na_{a}_phase1.csv", dtype=str)
          .set_index("qid").join(pd.read_csv(SC / "agent_review" / "responses" /
                                             f"na_{a}_phase2.csv", dtype=str).set_index("qid"))
          for a in ("codex", "antigravity")}
    rows = []
    for q, it in items.items():
        c, g = ag["codex"].loc[q], ag["antigravity"].loc[q]
        if q in h.index:
            src, d = "human", h.loc[q]
            act, alt, need, refna = d.action, d.gold_alt, d.na_needed, d.ref_uses_na
        else:
            assert c.action == g.action, q  # non-focus items are agent-agreed by construction
            src, act = "agents_agree", c.action
            alt = c.gold_alt if act == "relabel_gold" and c.gold_alt == g.gold_alt else ""
            need = c.na_needed if c.na_needed == g.na_needed else "split"
            refna = c.ref_uses_na if c.ref_uses_na == g.ref_uses_na else "split"
        rows.append({"qid": q, "decided_by": src, "action": act, "gold": it["gold"],
                     "proposed_gold": alt if act == "relabel_gold" else "",
                     "to_noncommittal": act == "relabel_gold" and alt in it["noncommit"],
                     "na_needed": need, "reference_treats_na": refna,
                     "na_columns": ";".join(sorted({x["column"] for x in it["na"]}))})
    D = pd.DataFrame(rows)
    D.to_csv(HERE / "NA_DECISIONS.csv", index=False)

    # hedging on these items in the open models, by decision
    hed = {}
    for tag in ("qwen3_8b", "gemma4"):
        R = [json.loads(l) for l in (RES / tag / "readout.jsonl").read_text().splitlines()]
        r0 = [r for r in R if r["set"] == "ftb139" and r["round"] == 0]
        pnc = lambda r: sum(v for k, v in r["p_label_t07"].items() if k in r["noncommit"])  # noqa: E731
        grp = {"relabelled to non-committal": set(D.qid[D.to_noncommittal]),
               "gold kept or relabelled to another committed answer": set(D.qid[~D.to_noncommittal]),
               "no golden indicator NA": {r["qid"] for r in r0} - set(D.qid)}
        hed[tag] = {k: (np.mean([pnc(r) > .5 for r in r0 if r["qid"] in v]),
                        sum(r["qid"] in v for r in r0)) for k, v in grp.items()}

    L = ["# NA-indicator review: results (2026-11-13)", "",
         f"{len(D)} questions where a golden indicator is NA in the evidence. Reviewers: human "
         f"(the {sum(D.decided_by == 'human')} focus items) plus Codex and Antigravity "
         f"(all {len(D)}). Agreement: `agent_review/AGREEMENT_na.md`. Decisions: "
         "`NA_DECISIONS.csv`; these are proposals and no gold or reference has been changed.", "",
         "## Decisions", "",
         "| action | n | decided by human | by agreed agents |", "|---|---|---|---|"]
    for a, n in Counter(D.action).most_common():
        s = D[D.action == a]
        L.append(f"| {a} | {n} | {sum(s.decided_by == 'human')} | {sum(s.decided_by == 'agents_agree')} |")
    L += ["", "Relabels proposed:", ""]
    for _, r in D[D.action == "relabel_gold"].iterrows():
        L.append(f"- {r.qid}: `{r.gold}` → `{r.proposed_gold}` ({r.decided_by})")
    L += ["", f"Is the missing indicator needed? {dict(Counter(D.na_needed))}.",
          f"How the reference treats the NA: {dict(Counter(D.reference_treats_na))}.",
          "References that read the NA as information (to be corrected in the reference text): "
          + ", ".join(D.qid[D.reference_treats_na == 'infers_from_NA']) + ".", "",
          "## What it means for the hedging results", "",
          "| open model: hedge rate (P(nc) > 0.5, round 0) | relabelled to non-committal | "
          "gold kept / committed relabel | no golden indicator NA |", "|---|---|---|---|"]
    for tag, d in hed.items():
        L.append(f"| {tag} | " + " | ".join(f"{m:.2f} (n={n})" for m, n in d.values()) + " |")
    (HERE / "NA_REVIEW_RESULTS.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    import numpy as np
    main()
