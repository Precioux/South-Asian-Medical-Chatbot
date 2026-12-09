# wait until both jobs are terminal
while true; do s=$(runai list jobs 2>/dev/null | grep -E "p3a3-(paddle|mineru)"); n=$(echo "$s" | grep -cE "Succeeded|Completed|Failed|Error"); t=$(echo "$s" | grep -c p3a3); [ "$t" -gt 0 ] && [ "$n" -eq "$t" ] && break; sleep 30; done
echo "$s" | cut -c1-50; grep -hE "^done|JOB_DONE|Error|load_s" /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2/out/tables_3a3/logs/job_*.log | tail -60
