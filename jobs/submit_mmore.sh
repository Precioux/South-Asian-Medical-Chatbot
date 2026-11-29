#!/bin/bash
# mmore process as a runai job on one H200 (writes out/mmore/).
# Uses an Ubuntu 22.04 image (not __IMAGE__): torch>=2.7 (needed by surya) needs glibc>=2.28.
source "$(dirname "$0")/env.sh"
PVC=$(cfg runai_pvc) || exit 1
CROOT=$(cfg container_project_dir) || exit 1
UID_=$(cfg runai_uid) || exit 1; GID_=$(cfg runai_gid) || exit 1; GROUPS_=$(cfg runai_groups) || exit 1
runai delete job mmore 2>/dev/null
runai submit --name mmore -i nvidia/cuda:12.8.1-base-ubuntu22.04 --gpu 1 --cpu 16 --large-shm \
    --run-as-uid "$UID_" --run-as-gid "$GID_" --supplemental-groups "$GROUPS_" \
    --node-pools h200 --pvc "$PVC" \
    --command -- bash "$CROOT/jobs/run_mmore.sh"
echo "Watch: runai logs mmore -f"
