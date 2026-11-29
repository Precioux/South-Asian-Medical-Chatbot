#!/bin/bash
# Launch N parallel Qwen2-VL-72B table-extraction shards on runai H200 nodes.
# Usage: bash jobs/submit_extract.sh [num-shards=4] [gpus-per-shard=2] [extra args for extract_tables.py]
# bf16 72B is ~146 GB of weights -> 2 x H200 (141 GB each) per shard.
# When all shards finish: python scripts/merge_tables.py
source "$(dirname "$0")/env.sh"
SUBMIT=$(cfg submit_script) || exit 1
CROOT=$(cfg container_project_dir) || exit 1
N=${1:-4}
GPUS=${2:-2}
shift $(( $# < 2 ? $# : 2 ))
EXTRA="$*"
for ((i=0; i<N; i++)); do
    bash "$SUBMIT" h200 tables-s$i \
        "$CROOT/scripts/extract_tables.py --shard $i --num-shards $N $EXTRA" $GPUS 8
done
echo "Watch: runai logs tables-s0 -f   |   all: runai list jobs"
