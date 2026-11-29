#!/bin/bash
# Part 1: describe the 175 non-decorative Docling pictures with Qwen3-VL-8B on 1x H200 (runai).
# Usage:   bash jobs/job_images.sh [extra describe_images.py args, e.g. --limit 5]
# Watch:   runai logs describe-images -f        (per-batch ETA lines)
# Output:  out/image_descriptions.jsonl (+ out/image_descriptions_skipped.jsonl). Resumable: just resubmit.
# Then:    <env.python> merge_sources.py     (Part 2, CPU, login node)
source "$(dirname "$0")/env.sh"
SUBMIT=$(cfg submit_script) || exit 1
CROOT=$(cfg container_project_dir) || exit 1
bash "$SUBMIT" h200 describe-images \
    "$CROOT/scripts/describe_images.py $*" 1 8
