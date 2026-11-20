"""Run every architecture on the pilot items x evidence conditions.

Resumable: each (question, condition) unit is written to
results/pilot10_<tag>/units/<qid>__<cond>.json and skipped if present.
Gold labels are NOT used here; scoring happens in analyze_pilot10.py, so the
runs stay valid when human review changes a gold label.

Examples
  python analysis/selective_commitment/pilot10/run_pilot10.py --model qwen3:8b --k 2 --items F9 --conditions O --tag smoke
  OLLAMA_URL=http://localhost:11434/api/chat python .../run_pilot10.py --model gemma4:latest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from src import architectures  # noqa: E402
from src.evidence import EvidencePack  # noqa: E402
from src.runner import OLLAMA, ollama_digest  # noqa: E402
from src.schema import load_schemas  # noqa: E402
from pilot10_spec import QIDS  # noqa: E402

EVID = HERE / "evidence"


def load_pack(qid: str, cond: str, evid: Path = EVID) -> EvidencePack | None:
    p = evid / f"{qid}__{cond}.json"
    if not p.exists():
        return None
    return EvidencePack(**json.loads(p.read_text(encoding="utf-8"))["pack"])


def prompt_hash() -> str:
    src = (REPO / "src" / "architectures.py").read_text(encoding="utf-8")
    src += (REPO / "src" / "runner.py").read_text(encoding="utf-8")
    return hashlib.sha256(src.encode()).hexdigest()[:12]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--verifier-model", default=None)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--items", default=",".join(QIDS))
    ap.add_argument("--conditions", default="O,C,Cp")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--evidence-dir", default=str(EVID),
                    help="folder of <qid>__<cond>.json packs (scale-up: scale135/evidence)")
    ap.add_argument("--prefix", default="pilot10", help="results/<prefix>_<tag>/")
    args = ap.parse_args()

    tag = args.tag or args.model.replace(":", "_").replace("/", "_")
    out = REPO / "results" / f"{args.prefix}_{tag}"
    evid = Path(args.evidence_dir)
    (out / "units").mkdir(parents=True, exist_ok=True)
    schemas = load_schemas()
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    manifest = {"model": args.model, "verifier_model": args.verifier_model or args.model,
                "digest": ollama_digest(args.model) if not args.model.startswith("vertex:") else "api",
                "ollama_url": OLLAMA, "k": args.k,
                "thinking_budget": os.environ.get("FTB_THINKING_BUDGET", "model default"), "git_commit": commit,
                "prompt_hash": prompt_hash(), "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

    units = [(q, c) for q in args.items.split(",") for c in args.conditions.split(",")]
    for qid, cond in units:
        dest = out / "units" / f"{qid}__{cond}.json"
        pack = load_pack(qid, cond, evid)
        if pack is None or dest.exists():
            continue
        t0 = time.time()
        summary, decodes = architectures.run_all(schemas[qid], pack, args.k,
                                                 args.model, args.verifier_model)
        parsed = sum(1 for d in decodes if d.get("parsed_label") or d.get("final"))
        if parsed == 0:  # never write result-shaped output for a dead server
            raise SystemExit(f"{qid} {cond}: zero parsed decodes; aborting")
        dest.write_text(json.dumps({
            "qid": qid, "condition": cond, "model": args.model, "k": args.k,
            "prompt_hash": manifest["prompt_hash"], "summary": summary,
            "decodes": decodes, "seconds": round(time.time() - t0, 1)},
            indent=1), encoding="utf-8")
        finals = {a: s["final"] for a, s in summary.items()}
        print(f"{qid:5s} {cond:2s} {time.time() - t0:6.0f}s {finals}", flush=True)


if __name__ == "__main__":
    main()
