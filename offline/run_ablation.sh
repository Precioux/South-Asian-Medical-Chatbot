#!/bin/bash
# After offline/run_audit.sh: the context ablation for the report (GPU, ~10 min).
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
cd "$ROOT"
while pgrep -f "bash offline/run_audit.sh" >/dev/null || pgrep -f "bash offline/run_all.sh" >/dev/null; do sleep 60; done
echo "$(date '+%F %T') ablation: start" | tee -a logs/offline_run.log
"$PY" offline/ablation_context.py --quant fp8 >> logs/ablation.log 2>&1 && echo "$(date '+%F %T') ablation: done" | tee -a logs/offline_run.log \
    || echo "$(date '+%F %T') ablation: FAILED" | tee -a logs/offline_run.log
