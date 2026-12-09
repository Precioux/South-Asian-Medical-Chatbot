#!/usr/bin/env python3
"""
draw_map.py – visual check: draw page_map_v2.jsonl on page images.

Usage:
    python draw_map.py          draws the 20 check pages and reports

Inputs:
    out/page_map_v2.jsonl
    ../pages/page_NNNN.png      200-DPI page renders (1 pt = 200/72 px ≈ 2.78 px)

Output:
    out/check_pages/page_NNN.png   annotated images

Report (stdout + out/check_report.json):
    per page: region count by type, any anomalies detected
    overall: pages fully OK / pages with issues
"""

import json
import pathlib
import random
import sys
from collections import defaultdict

import pymupdf
from PIL import Image, ImageDraw, ImageFont

MAP_FILE   = pathlib.Path(__file__).parent / "out" / "page_map_v2.jsonl"
PDF_PATH   = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
PAGES_DIR  = pathlib.Path(__file__).parent.parent / "pages"
OUT_DIR    = pathlib.Path(__file__).parent / "out" / "check_pages"
OUT_REPORT = pathlib.Path(__file__).parent / "out" / "check_report.json"

# Pages to check as specified
REQUIRED_PAGES = [86, 97, 115, 116, 220, 263, 317, 360, 421]
RANDOM_SEED    = 42
N_RANDOM       = 10

DPI   = 200          # page image DPI
SCALE = DPI / 72.0   # PDF points → pixels

# Colour palette: one colour per region type
_TYPE_COLOURS = {
    "text":               "#4A90E2",   # blue
    "section_header":     "#E25B4A",   # red
    "list_item":          "#7EC8A0",   # green
    "caption":            "#F5A623",   # orange
    "footnote":           "#9B59B6",   # purple
    "table":              "#E74C3C",   # strong red
    "picture":            "#1ABC9C",   # teal
    "page_header":        "#95A5A6",   # grey
    "page_footer":        "#BDC3C7",   # light grey
    "checkbox_unselected":"#D4AC0D",   # gold
    "document_index":     "#2ECC71",   # emerald
    "formula":            "#E91E63",   # pink
    "text_layer_gap":     "#FF5722",   # deep orange  (source field checked)
}
_DEFAULT_COLOUR = "#888888"


def _hex_to_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def colour_for(region: dict) -> tuple:
    if region.get("source") == "text_layer_gap":
        c = _TYPE_COLOURS["text_layer_gap"]
    else:
        c = _TYPE_COLOURS.get(region["type"], _DEFAULT_COLOUR)
    return _hex_to_rgb(c)


def _load_map(path: pathlib.Path) -> dict:
    """Return {page_no: [region, ...]} sorted by order."""
    pages = defaultdict(list)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            pages[r["page"]].append(r)
    for regs in pages.values():
        regs.sort(key=lambda r: r["order"])
    return pages


def _pt_to_px(v: float) -> int:
    return int(round(v * SCALE))


def draw_page(page_no: int, regions: list, pdf) -> Image.Image:
    """
    Load the 200-DPI PNG for page_no, draw coloured boxes with order labels,
    and return the annotated PIL image.
    """
    img_path = PAGES_DIR / f"page_{page_no:04d}.png"
    if not img_path.exists():
        # fall back: render with PyMuPDF
        mat = pymupdf.Matrix(SCALE, SCALE)
        pix = pdf[page_no - 1].get_pixmap(matrix=mat, colorspace=pymupdf.csRGB)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    else:
        img = Image.open(img_path).convert("RGB")

    img_h = img.height
    draw = ImageDraw.Draw(img, "RGBA")

    # Try to load a small font; fall back to default
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 11)
    except Exception:
        font = ImageFont.load_default()

    for r in regions:
        l  = _pt_to_px(r["l"])
        t  = _pt_to_px(r["t"])
        ri = _pt_to_px(r["r"])
        b  = _pt_to_px(r["b"])

        # Clamp to image bounds
        l  = max(0, l)
        t  = max(0, t)
        ri = min(img.width - 1, ri)
        b  = min(img_h - 1, b)

        if ri <= l or b <= t:
            continue

        rgb = colour_for(r)
        fill   = rgb + (30,)   # semi-transparent fill
        outline = rgb + (200,)

        draw.rectangle([l, t, ri, b], fill=fill, outline=rgb, width=2)
        label = f"{r['order']}:{r['type'][:3]}"
        draw.text((l + 2, t + 1), label, fill=(0, 0, 0, 220), font=font)

    return img


def _check_page(page_no: int, regions: list, pdf) -> dict:
    """
    Examine the region data for a page and produce a findings dict.
    Also renders and saves the annotated image.
    """
    type_counts = defaultdict(int)
    for r in regions:
        type_counts[r["type"]] += 1

    issues = []

    # Check bboxes are sane (t < b, l < r)
    bad_bbox = [r["region_id"] for r in regions if r["t"] >= r["b"] or r["l"] >= r["r"]]
    if bad_bbox:
        issues.append(f"degenerate bboxes: region_ids {bad_bbox}")

    # Check order is 0-based consecutive
    orders = [r["order"] for r in regions]
    if orders != list(range(len(orders))):
        issues.append("order not consecutive")

    # Check no missing page_footer (every page should have at least one, except first few)
    if page_no > 8 and type_counts.get("page_footer", 0) == 0:
        issues.append("no page_footer")

    # Check caption_of points to a table or picture region on the same page
    id_to_type = {r["region_id"]: r["type"] for r in regions}
    for r in regions:
        co = r.get("caption_of")
        if co is not None:
            target_type = id_to_type.get(co)
            if target_type not in ("table", "picture"):
                issues.append(
                    f"caption_of {co} points to '{target_type}' (not table/picture)"
                )

    # Draw + save
    img = draw_page(page_no, regions, pdf)
    out_path = OUT_DIR / f"page_{page_no:03d}.png"
    img.save(out_path)

    return {
        "page":        page_no,
        "n_regions":   len(regions),
        "type_counts": dict(type_counts),
        "issues":      issues,
        "image":       str(out_path),
    }


def main() -> None:
    if not MAP_FILE.exists():
        sys.exit(f"Missing: {MAP_FILE}  — run fix_map.py first")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    page_map = _load_map(MAP_FILE)
    all_pages = sorted(page_map.keys())

    rng = random.Random(RANDOM_SEED)
    exclude = set(REQUIRED_PAGES)
    pool    = [p for p in all_pages if p not in exclude]
    random_pages = sorted(rng.sample(pool, min(N_RANDOM, len(pool))))
    check_pages  = sorted(set(REQUIRED_PAGES) | set(random_pages))

    print(f"Checking {len(check_pages)} pages: {check_pages}")

    import pymupdf as _fitz
    pdf = _fitz.open(str(PDF_PATH))

    results      = []
    n_ok         = 0
    pages_ok     = []
    pages_issues = []

    for pg in check_pages:
        regs   = page_map.get(pg, [])
        result = _check_page(pg, regs, pdf)
        results.append(result)
        status = "OK" if not result["issues"] else "ISSUES"
        if not result["issues"]:
            n_ok += 1
            pages_ok.append(pg)
        else:
            pages_issues.append(pg)
        print(f"  page {pg:4d}: {result['n_regions']:4d} regions, {status}"
              f"{'  → ' + '; '.join(result['issues']) if result['issues'] else ''}")

    pdf.close()

    print(f"\nPages fully right (no issues): {n_ok}/{len(check_pages)}")
    if pages_issues:
        print(f"Pages with issues: {pages_issues}")

    report = {
        "check_pages":    check_pages,
        "required_pages": REQUIRED_PAGES,
        "random_pages":   random_pages,
        "n_pages_ok":     n_ok,
        "pages_ok":       pages_ok,
        "pages_issues":   pages_issues,
        "per_page":       results,
    }
    OUT_REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {OUT_REPORT}")


if __name__ == "__main__":
    main()
