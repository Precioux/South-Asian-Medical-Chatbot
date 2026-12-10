#!/bin/bash
# After offline/run_v2_chain.sh: steps that failed in it and their dependants (2026-12-10: gen_offtopic.py could not
# write because out/offline/search/ did not exist yet; offtopic-gate and flow need its output).
source "$(dirname "$0")/../jobs/env.sh"
PY=$(cfg offline_python) || exit 1
E=$(cfg emb_python) || exit 1
cd "$ROOT"; unset HF_TOKEN; export HF_HUB_OFFLINE=1
say() { echo "$(date '+%F %T') $*" | tee -a logs/offline_run.log; }
step() { local n=$1; shift; say "$n: start"; "$@" >> logs/chain_v2.log 2>&1 && say "$n: done" || { say "$n: FAILED"; return 1; }; }
while kill -0 "$1" 2>/dev/null; do sleep 30; done
# SEA-LION targeted repair of chunk translations still failing a rule check (the Claude review agents were stopped
# for token cost after 98 of 258), then rebuild + re-check
step translation-repair "$PY" offline/repair_translations.py --quant fp8
step translation-rebuild "$PY" offline/translate_chunks.py --report
step offtopic-gen-retry "$PY" offline/gen_offtopic.py --quant fp8 || exit 1
step offtopic-gate-retry "$E" offline/search_offtopic.py
step flow-retry "$E" offline/search_flow.py --gate ft_sec+clf
say "fixup finished"
