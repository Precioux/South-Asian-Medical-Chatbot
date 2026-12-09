#!/usr/bin/env python
"""Print the PDF text layer of one page (Symbol glyphs decoded), one line per text line, top to bottom.
Aid for locating text only: positions, cells and columns must be judged on the page image.
    ../miniconda3/envs/senv/bin/python out/accuracy_sample/model_review/tools/textlayer.py PAGE
"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(ROOT)
import pymupdf, build_unified as BU
p = int(sys.argv[1])
t = BU.ref_text(pymupdf.open(BU.PDF)[p - 1])
print(t if t.strip() else f"(page {p} has no text layer: scanned/image page)")
