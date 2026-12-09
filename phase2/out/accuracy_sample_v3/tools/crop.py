#!/usr/bin/env python
"""Full-resolution crop of a page image (pages/page_NNNN.png, 200 DPI = 1700x2200 px for a 612x792 pt page).

    PY=../miniconda3/envs/senv/bin/python     (run from the project root)
    $PY out/accuracy_sample/model_review/tools/crop.py PAGE OUT.png                 # whole page, full resolution
    $PY out/accuracy_sample/model_review/tools/crop.py PAGE OUT.png --top 0 --bottom 0.5   # fractions of page height
    $PY out/accuracy_sample/model_review/tools/crop.py PAGE OUT.png --box x0 y0 x1 y1 [--zoom 2]   # PDF points, top-left origin
--zoom upsamples (use 1.5-2 for small table text). Writes OUT.png only.
"""
import argparse, os, sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("page", type=int); ap.add_argument("out")
ap.add_argument("--box", nargs=4, type=float); ap.add_argument("--top", type=float); ap.add_argument("--bottom", type=float)
ap.add_argument("--zoom", type=float, default=1.0)
a = ap.parse_args()
im = Image.open(os.path.join(ROOT, "pages", f"page_{a.page:04d}.png")).convert("RGB")
if a.box:
    import pymupdf
    pw = pymupdf.open(os.path.join(ROOT, "data", "source.pdf"))[a.page - 1].rect.width
    s = im.width / pw
    x0, y0, x1, y1 = [v * s for v in a.box]
    im = im.crop((max(0, int(x0)), max(0, int(y0)), min(im.width, int(x1)), min(im.height, int(y1))))
elif a.top is not None or a.bottom is not None:
    t, b = a.top or 0.0, a.bottom if a.bottom is not None else 1.0
    im = im.crop((0, int(t * im.height), im.width, int(b * im.height)))
if a.zoom != 1.0:
    im = im.resize((int(im.width * a.zoom), int(im.height * a.zoom)), Image.LANCZOS)
im.save(a.out)
print(a.out, im.size)
