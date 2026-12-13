cd /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2
export USE_TF=0; unset HF_TOKEN; PY=/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/senv/bin/python
S=out/test_v6/scripts; T=out/test_v6
for n in t02 t03 t03b t04 t04b t05_positions t06a_inregion_order t06c_pageorder t06d_cont t09 t12 t12b; do
 PYTHONPATH=out/test_v1/libs $PY $S/$n.py > $T/$n.log 2>&1; echo $n done $? >> $T/run_a.status
done
