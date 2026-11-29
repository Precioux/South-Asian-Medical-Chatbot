#!/bin/bash
# Full offline build on one GPU: chunk translation (km/lo/vi), then the Q&A bank (gen, judge, translate, build).
#   bash offline/run_all.sh [extra args for both scripts, e.g. --quant fp8]
#   REDO=added_content,numbers bash offline/run_all.sh --quant fp8   # also translate again chunks failing those checks
# Each step resumes from its cache in out/offline/. A step that crashes is retried (3 attempts); a step whose log
# has not changed for $STALL seconds is killed and retried (a hang). Progress: logs/offline_run.log
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
cd "$ROOT"
mkdir -p logs
STALL=${STALL:-1800}
MAIN=logs/offline_run.log
say() { echo "$(date '+%F %T') $*" | tee -a "$MAIN"; }

run() {
    local name=$1; shift
    for attempt in 1 2 3; do
        say "$name: attempt $attempt: $PY $*"
        "$PY" "$@" >> "logs/$name.log" 2>&1 &
        local pid=$!
        while kill -0 $pid 2>/dev/null; do
            sleep 60
            local age=$(( $(date +%s) - $(stat -c %Y "logs/$name.log") ))
            if [ "$age" -gt "$STALL" ]; then
                say "$name: log silent for ${age}s, killing $pid"
                pkill -TERM -P $pid; kill -TERM $pid; sleep 30; pkill -KILL -P $pid; kill -KILL $pid 2>/dev/null
            fi
        done
        wait $pid; local rc=$?
        if [ $rc -eq 0 ]; then say "$name: done"; return 0; fi
        say "$name: exit $rc; last error:"; grep -E "Error|Traceback" "logs/$name.log" | tail -3 | tee -a "$MAIN"
        sleep 60                                   # let the GPU memory free up
    done
    say "$name: failed 3 times, stopping"; return 1
}

say "start (args: $*)"
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader | tee -a "$MAIN"
run translate_full offline/translate_chunks.py "$@" ${REDO:+--redo "$REDO"} || exit 1
sed -n 3,7p out/offline/translate/report.md | tee -a "$MAIN"
run qa_full offline/generate_qa.py "$@" || exit 1
cat out/offline/qa/report.md | tee -a "$MAIN"
"$PY" offline/normalize_digits.py 2>&1 | tee -a "$MAIN"            # already 0-9 from the builds; this is the number check
say "all done"
