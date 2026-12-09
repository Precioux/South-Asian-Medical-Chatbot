W=/mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2/out/tables_v1_work
# stop on the drafts being complete, or on a failed job
while [ "$(ls $W/mineru_raw | wc -l)" -lt 27 ]; do runai list jobs 2>/dev/null | grep p3b-mineru5 | grep -qE "Failed|Error|Succeeded|Completed" && break; sleep 20; done
runai list jobs 2>/dev/null | grep p3b-mineru5 | cut -c1-40; echo "drafts: $(ls $W/mineru_raw | wc -l)/27"; tr '\r' '\n' < $W/logs/job_mineru.log | tail -8 | cut -c1-200
