#!/bin/bash
# usage: submit.sh <jobname> <image> <script args...>   (login node). Runs as the user's uid + storage group:
# scratch/__USERNAME__ is not readable by others, so a job without these gets "Permission denied".
N=$1; I=$2; shift 2
runai submit --name "$N" -i "$I" --gpu 1 --cpu 8 --large-shm --node-pools h200 --pvc "__STORAGE__-scratch:/mnt/" \
  --run-as-uid __UID__ --run-as-gid __GID__ --supplemental-groups __GROUP_ID__ \
  -e NVIDIA_DRIVER_CAPABILITIES=compute,utility --command -- bash "$@"
