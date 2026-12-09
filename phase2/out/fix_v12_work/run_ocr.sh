#!/bin/bash
# tesseract 5.5.4 (ocrenv) word boxes of the pages that hold image tables; eng, --psm 6, 200 dpi page renders
T=/mnt/__STORAGE__/scratch/__USERNAME__/miniconda3/envs/ocrenv/bin/tesseract
export TESSDATA_PREFIX=/mnt/__STORAGE__/scratch/__USERNAME__/models/tessdata
cd /mnt/__STORAGE__/scratch/__USERNAME__/ml/phase2
for p in "$@"; do
  f=out/fix_v12_work/ocr/p$(printf %04d $p)
  [ -s $f.tsv ] || $T ../pages/page_$(printf %04d $p).png $f -l eng --psm 6 -c tessedit_create_tsv=1 >/dev/null 2>&1
done
