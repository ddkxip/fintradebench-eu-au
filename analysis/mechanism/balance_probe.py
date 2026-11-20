"""Exploratory: is "the evidence is genuinely balanced" readable from the residual stream?

On held-out FinTradeBench round-0 O prompts (non-pilot), corrected golds
(errata_v1.json): y = 1 if the gold is a balanced label (mixed, conditional, ...),
0 if committed (insufficient golds dropped). Two probes per layer, logistic regression,
5-fold cross-validation grouped by question:
  all      every prompt                     (is balance readable at all?)
  hedged   only prompts the model hedges on with a balanced label (the case the gate
           needs: tell a right "mixed" from a hedge)
AUC per layer is reported for every layer swept, not just the best, since picking the
best layer on the same folds is optimistic. A lane-only baseline AUC is given.

  python balance_probe.py --tag qwen3_8b      (on the workstation, ~/interp/mechanism)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
PILOT = {"F9", "FT32", "FT7", "FT14", "FT12", "FT41", "FT45", "F7", "FT25", "F40"}


def cv_auc(X, y, g, seed=0):
    p = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, g):
        if len(set(y[tr])) < 2:
            return float("nan")
        m = make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=2000))
        m.fit(X[tr], y[tr])
        p[te] = m.predict_proba(X[te])[:, 1]
    return roc_auc_score(y, p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--errata", default=str(HERE / "errata_v1.json"))
    ap.add_argument("--stride", type=int, default=2)
    a = ap.parse_args()
    od = HERE / "readouts" / a.tag
    errata = {e["qid"]: e for e in json.loads(Path(a.errata).read_text())["items"]}
    R = [json.loads(l) for l in (od / "readout.jsonl").read_text().splitlines()]
    X = np.load(od / "resid_last.npy", mmap_mode="r")
    rows = [r for r in R if r["set"] == "ftb139" and r["round"] == 0 and r["cond"] == "O"
            and r["qid"] not in PILOT and r["qid"] in errata
            and errata[r["qid"]]["gold"] != "insufficient_data"]
    y = np.array([errata[r["qid"]]["gold"] in r["noncommit"] for r in rows], dtype=int)
    g = np.array([r["qid"] for r in rows])
    lab = [max(r["p_label_t07"], key=r["p_label_t07"].get) for r in rows]
    hedged = np.array([lab[i] in rows[i]["noncommit"] and lab[i] != "insufficient_data"
                       for i in range(len(rows))])
    lane = np.array([[r["lane"] == "F", r["lane"] == "FT", r["agent"] == "trading"]
                     for r in rows], dtype=float)
    out = {"tag": a.tag, "n_all": int(len(y)), "pos_all": int(y.sum()),
           "n_hedged": int(hedged.sum()), "pos_hedged": int(y[hedged].sum()),
           "baseline_all": cv_auc(lane, y, g),
           "baseline_hedged": cv_auc(lane[hedged], y[hedged], g[hedged]), "layers": []}
    for li in range(2, X.shape[1], a.stride):
        Z = np.asarray(X[[r["idx"] for r in rows], li], dtype=np.float32)
        out["layers"].append({"layer": li, "all": cv_auc(Z, y, g),
                              "hedged": cv_auc(Z[hedged], y[hedged], g[hedged])})
        print(out["layers"][-1], flush=True)
    (od / "balance_probe.json").write_text(json.dumps(out, indent=1))
    print({k: v for k, v in out.items() if k != "layers"})


if __name__ == "__main__":
    main()
