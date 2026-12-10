#!/bin/bash
# Final order (2026-12-10, 16:10): expert validation first (what matters most), then the rest.
# Replaces the tail of run_v2_tail2.sh (stopped during the audit; audit.py resumes from out/offline/audit/*.jsonl)
# and run_v2_compare3.sh.
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=$(cfg emb_python) || exit 1
BT=/scratch/__USERNAME__/miniconda3/envs/bt/bin/python
cd "$ROOT"; unset HF_TOKEN; export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
step() { local n=$1; shift; say "$n: start"; "$@" >> logs/chain_v2.log 2>&1 && say "$n: done" || { say "$n: FAILED"; return 1; }; }
V1="env SEARCH_DIR=$ROOT/out/offline/search_v1_design SEARCH_QA=$ROOT/out/offline_v1/qa_bank.clean.jsonl SEARCH_CHUNKS=$ROOT/out/offline_v1/chunks_256.translated.jsonl"
# 1. expert validation (resumed 16:40 after adding SEA-LION query translations; waits for the running v1-search-ft-all)
while kill -0 "$1" 2>/dev/null; do sleep 20; done
say "v1-search-ft-all: done (waited)"
step v1-search-split $V1 "$E" offline/search_eval.py --stages split_eval --model ft-all
step v1-search-report $V1 "$E" offline/search_eval.py --stages report
step expert-translate "$PY" offline/translate_expert.py --quant fp8
step expert-retrieve "$E" offline/validate_expert.py --tag v2
step v1-expert-retrieve "$E" offline/validate_expert.py --tag v1 --bank out/offline_v1/qa_bank.clean.jsonl \
     --chunks out/offline_v1/chunks_256.translated.jsonl --search-dir out/offline/search_v1_design
step expert-judge "$PY" offline/judge_expert.py --quant fp8 --tags v2,v1
say "expert validation finished"
# 2. the rest
step audit "$PY" offline/audit.py --quant fp8 --bank out/offline/qa_bank.clean.jsonl --stages bt
[ -x "$BT" ] && step comet "$BT" offline/comet_scores.py
step audit-report "$PY" offline/audit.py --bank out/offline/qa_bank.clean.jsonl --stages report
step checker-test "$PY" offline/test_checkers.py --quant fp8
step rerank-experiments "$E" offline/rerank_experiments.py --finetune
step audit-cosine "$E" offline/audit_cosine.py
step audit-cosine-v1 "$E" offline/audit_cosine.py --audit-dir out/offline_v1/audit --checker none
say "final finished"
