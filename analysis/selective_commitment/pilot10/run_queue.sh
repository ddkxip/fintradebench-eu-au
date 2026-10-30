#!/usr/bin/env bash
# Run the pilot on several models in sequence (workstation, inside tmux via ftb-run).
#   ~/bin/ftb-run pilot10 bash analysis/selective_commitment/pilot10/run_queue.sh
# Each model's run is resumable; re-running the queue skips finished units.
set -euo pipefail
cd "$(dirname "$0")/../../.."
MODELS=${MODELS:-"gemma4:latest qwen3.6:27b-q8_0 gemma4:31b-it-q8_0 llama3.3:70b"}
for m in $MODELS; do
  echo "=== $m $(date)"
  python analysis/selective_commitment/pilot10/run_pilot10.py --model "$m" --k 10
done
echo "=== queue done $(date)"
