#!/usr/bin/env bash
# Scale-up behavioural runs: every architecture on all 84 candidates x O / C / C'
# (units of items later rejected in review are simply not scored).
#   MODELS="qwen3:8b" ~/bin/ftb-run scale135_qwen3_8b bash analysis/selective_commitment/scale135/run_queue.sh
# Resumable: finished units are skipped. Outputs: results/scale135_<tag>/units/.
# SEALED: not to be opened or analysed until PREREGISTRATION.md is frozen.
set -euo pipefail
cd "$(dirname "$0")/../../.."
ITEMS=$(python -c "import pandas as pd; d=pd.read_csv('analysis/selective_commitment/scale135/eligibility.csv'); print(','.join(d[d.eligible].qid))")
for m in ${MODELS:?set MODELS}; do
  echo "=== $m $(date)"
  python analysis/selective_commitment/pilot10/run_pilot10.py --model "$m" --k 10 \
    --items "$ITEMS" --evidence-dir analysis/selective_commitment/scale135/evidence --prefix scale135
done
echo "=== queue done $(date)"
