#!/bin/bash
# After the audit and the context ablation: embedder choice + search + threshold (offline/embed_eval.py, env emb).
cd "$(dirname "$0")/.."
E=/scratch/__USERNAME__/miniconda3/envs/emb/bin/python
while pgrep -f "bash offline/run_ablation.sh" >/dev/null || pgrep -f "bash offline/run_audit.sh" >/dev/null || pgrep -f "bash offline/run_all.sh" >/dev/null; do sleep 60; done
echo "$(date '+%F %T') embed: start" | tee -a logs/offline_run.log
HF_HUB_OFFLINE=1 "$E" offline/embed_eval.py >> logs/embed.log 2>&1 && echo "$(date '+%F %T') embed: done" | tee -a logs/offline_run.log \
    || echo "$(date '+%F %T') embed: FAILED (see logs/embed.log)" | tee -a logs/offline_run.log
