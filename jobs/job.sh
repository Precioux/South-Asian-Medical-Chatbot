#!/bin/bash
# Full-PDF extraction with Qwen2-VL-72B (bf16) as runai training jobs on the h200 pool.
# There is no SLURM here, so this replaces sbatch: N jobs × G H200s, each doing every N-th page.
# Usage:   bash jobs/job.sh [num-shards=4] [gpus-per-shard=2] [extra extract_pages.py args]
# Logs:    tail -f logs/extraction_s*.log   (or runai logs pages-s0 -f)
# Finish:  <env.python> scripts/extract_pages.py --merge
source "$(dirname "$0")/env.sh"
SUBMIT=$(cfg submit_script) || exit 1
CROOT=$(cfg container_project_dir) || exit 1
N=${1:-4}
GPUS=${2:-2}
shift $(( $# < 2 ? $# : 2 ))
for ((i=0; i<N; i++)); do
    bash "$SUBMIT" h200 pages-s$i \
        "$CROOT/scripts/extract_pages.py --shard $i --num-shards $N $*" $GPUS 8
done
