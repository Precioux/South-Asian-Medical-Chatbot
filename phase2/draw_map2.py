#!/usr/bin/env python3
"""
draw_map2.py – visual check for page_map_v3.jsonl (Step 3).

Draws annotated page images for:
  - p169  (new pdf_image region for the pregnancy-causes table)
  - p341  (section_header linked as caption above a table)
  - 5 pages with new pdf_image regions: p38, p165, p16, p1, p385

Outputs:
    out/check2_pages/page_NNN.png   annotated images
    out/check2_report.json          per-page findings

Usage:
    python draw_map2.py      (senv: pymupdf, pillow)
"""

import json
import pathlib
import sys
from collections import defaultdict

import pymupdf
from PIL import Image, ImageDraw, ImageFont

MAP_FILE   = pathlib.Path(__file__).parent / "out" / "page_map_v3.jsonl"
PDF_PATH   = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
PAGES_DIR  = pathlib.Path(__file__).parent.parent / "pages"
OUT_DIR    = pathlib.Path(__file__).parent / "out" / "check2_pages"
OUT_REPORT = pathlib.Path(__file__).parent / "out" / "check2_report.json"

# Required pages from the step-3 task
CHECK_PAGES = [1, 16, 38, 165, 169, 341, 385]

DPI   = 200
SCALE = DPI / 72.0

_TYPE_COLOURS = {
    "text":               "#4A90E2",
    "section_header":     "#E25B4A",
    "list_item":          "#7EC8A0",
    "caption":            "#F5A623",
    "footnote":           "#9B59B6",
    "table":              "#E74C3C",
    "picture":            "#1ABC9C",
    "page_header":        "#95A5A6",
    "page_footer":        "#BDC3C7",
    "checkbox_unselected":"#D4AC0D",
    "document_index":     "#2ECC71",
    "formula":            "#E91E63",
}
_SOURCE_COLOUR = {
    "text_layer_gap": "#FF5722",
    "pdf_image":      "#FF00FF",   # magenta – easy to spot
}
_DEFAULT_COLOUR = "#888888"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def colour_for(r):
    src = r.get("source", "")
    if src in _SOURCE_COLOUR:
        return _hex_to_rgb(_SOURCE_COLOUR[src])
    return _hex_to_rgb(_TYPE_COLOURS.get(r["type"], _DEFAULT_COLOUR))


def _load_map(path):
    pages = defaultdict(list)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            pages[r["page"]].append(r)
    for regs in pages.values():
        regs.sort(key=lambda x: x["order"])
    return pages


def _pt_to_px(v):
    return int(round(v * SCALE))


def draw_page(page_no, regions, pdf):
    img_path = PAGES_DIR / f"page_{page_no:04d}.png"
    if img_path.exists():
        img = Image.open(img_path).convert("RGB")
    else:
        mat = pymupdf.Matrix(SCALE, SCALE)
        pix = pdf[page_no - 1].get_pixmap(matrix=mat, colorspace=pymupdf.csRGB)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

    img_w, img_h = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 11)
    except Exception:
        font = ImageFont.load_default()

    for r in regions:
        l  = max(0, _pt_to_px(r["l"]))
        t  = max(0, _pt_to_px(r["t"]))
        ri = min(img_w - 1, _pt_to_px(r["r"]))
        b  = min(img_h - 1, _pt_to_px(r["b"]))
        if ri <= l or b <= t:
            continue
        rgb     = colour_for(r)
        fill    = rgb + (30,)
        outline = rgb + (200,)
        # thicker border for pdf_image and section_header-as-caption
        width = 3 if r.get("source") == "pdf_image" else 2
        if r["type"] == "section_header" and r.get("caption_of") is not None:
            width = 3
        draw.rectangle([l, t, ri, b], fill=fill, outline=rgb, width=width)
        label = f"{r['order']}:{r['type'][:3]}"
        if r.get("source") == "pdf_image":
            label += "(img)"
        if r["type"] == "section_header" and r.get("caption_of") is not None:
            label += "(cap)"
        draw.text((l + 2, t + 1), label, fill=(0, 0, 0, 220), font=font)

    return img


def _check_page(page_no, regions, pdf):
    type_counts = defaultdict(int)
    for r in regions:
        key = r.get("source") if r.get("source") in ("pdf_image",) else r["type"]
        type_counts[key] += 1

    issues = []

    # Degenerate bboxes
    bad = [r["region_id"] for r in regions if r["t"] >= r["b"] or r["l"] >= r["r"]]
    if bad:
        issues.append(f"degenerate bboxes: {bad}")

    # Consecutive order
    orders = [r["order"] for r in regions]
    if orders != list(range(len(orders))):
        issues.append("order not consecutive")

    # caption_of must point to table or picture on same page
    id_to_type = {r["region_id"]: r["type"] for r in regions}
    for r in regions:
        co = r.get("caption_of")
        if co is not None and id_to_type.get(co) not in ("table", "picture"):
            issues.append(
                f"caption_of {co} → '{id_to_type.get(co)}' (not table/picture)"
            )

    img = draw_page(page_no, regions, pdf)
    out_path = OUT_DIR / f"page_{page_no:03d}.png"
    img.save(out_path)

    n_pdf_img = sum(1 for r in regions if r.get("source") == "pdf_image")
    n_sh_cap  = sum(1 for r in regions
                    if r["type"] == "section_header" and r.get("caption_of") is not None)
    return {
        "page":         page_no,
        "n_regions":    len(regions),
        "type_counts":  dict(type_counts),
        "n_pdf_image":  n_pdf_img,
        "n_sh_as_cap":  n_sh_cap,
        "issues":       issues,
        "image":        str(out_path),
    }


def main():
    if not MAP_FILE.exists():
        sys.exit(f"Missing: {MAP_FILE} — run fix_map2.py first")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    page_map = _load_map(MAP_FILE)
    pdf      = pymupdf.open(str(PDF_PATH))

    print(f"Checking {len(CHECK_PAGES)} pages: {CHECK_PAGES}")
    results  = []
    n_ok     = 0

    for pg in CHECK_PAGES:
        regs   = page_map.get(pg, [])
        result = _check_page(pg, regs, pdf)
        results.append(result)
        status = "OK" if not result["issues"] else "ISSUES"
        if not result["issues"]:
            n_ok += 1
        note = (f"  pdf_image={result['n_pdf_image']}"
                f"  sh_as_cap={result['n_sh_as_cap']}")
        print(f"  page {pg:4d}: {result['n_regions']:4d} regions, {status}{note}"
              f"{'  → ' + '; '.join(result['issues']) if result['issues'] else ''}")

    pdf.close()

    print(f"\nPages fully right: {n_ok}/{len(CHECK_PAGES)}")
    report = {
        "check_pages": CHECK_PAGES,
        "n_pages_ok":  n_ok,
        "per_page":    results,
    }
    OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Wrote {OUT_REPORT}")


if __name__ == "__main__":
    main()
