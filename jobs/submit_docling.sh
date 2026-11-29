#!/bin/bash
# Docling conversion as a runai training job on one H200 (writes output.json in the project root).
source "$(dirname "$0")/env.sh"
PVC=$(cfg runai_pvc) || exit 1
CROOT=$(cfg container_project_dir) || exit 1
runai delete job docling 2>/dev/null
runai submit --name docling -i __IMAGE__ --gpu 1 --cpu 16 --large-shm \
    --node-pools h200 --pvc "$PVC" \
    --command -- bash "$CROOT/jobs/run_docling.sh"
echo "Watch: runai logs docling -f"
