#!/usr/bin/env python3
"""
Run Docling on the guideline PDF and save the raw DoclingDocument JSON.

Usage:
    python run_docling.py

Input:  ../data/source.pdf
Output: out/docling_raw.json   (DoclingDocument v2 JSON, written atomically)

Docling is run with the default PDF pipeline (no OCR models loaded; the PDF
has a real text layer on nearly all pages).  The output is written to a .part
file first and renamed into place, so a failed run never leaves a corrupt file.
"""

import json
import pathlib
import sys
import time

PDF = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
OUT_DIR = pathlib.Path(__file__).parent / "out"
OUT_FILE = OUT_DIR / "docling_raw.json"
OUT_PART = OUT_DIR / "docling_raw.json.part"


def main() -> None:
    if not PDF.exists():
        sys.exit(f"PDF not found: {PDF}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if OUT_FILE.exists():
        print(f"Raw output already exists: {OUT_FILE} — delete it to re-run.")
        return

    print(f"Running Docling on {PDF} …")
    t0 = time.time()

    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.datamodel.base_models import InputFormat

    # Text-layer PDF: disable OCR to keep the native text and run fast.
    opts = PdfPipelineOptions()
    opts.do_ocr = False
    opts.do_table_structure = True

    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
    )

    result = converter.convert(str(PDF))
    doc = result.document

    elapsed = time.time() - t0
    print(f"Conversion finished in {elapsed:.1f}s")

    raw = doc.export_to_dict()
    OUT_PART.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    OUT_PART.rename(OUT_FILE)

    # Quick sanity counts
    n_texts = len(raw.get("texts", []))
    n_tables = len(raw.get("tables", []))
    n_pictures = len(raw.get("pictures", []))
    n_pages = len(raw.get("pages", {}))
    print(
        f"Saved {OUT_FILE}  "
        f"({n_pages} pages, {n_texts} texts, {n_tables} tables, {n_pictures} pictures)"
    )


if __name__ == "__main__":
    main()
