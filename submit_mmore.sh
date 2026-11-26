#!/bin/bash
# mmore process as a runai job on one H200 (writes out/mmore/).
# Uses an Ubuntu 22.04 image (not __IMAGE__): torch>=2.7 (needed by surya) needs glibc>=2.28.
runai delete job mmore 2>/dev/null
runai submit --name mmore -i nvidia/cuda:12.8.1-base-ubuntu22.04 --gpu 1 --cpu 16 --large-shm \
    --run-as-uid __UID__ --run-as-gid __GID__ --supplemental-groups __GROUP_ID__ \
    --node-pools h200 --pvc "__STORAGE__-scratch:/mnt/" \
    --command -- bash /mnt/__USERNAME__/ml/run_mmore.sh
echo "Watch: runai logs mmore -f"
