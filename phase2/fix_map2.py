#!/usr/bin/env python3
"""
fix_map2.py – step 1 (third pass): build page_map_v3.jsonl from page_map_v2.jsonl.

Usage:
    python fix_map2.py     (senv: pymupdf, pillow)

Inputs:
    out/page_map_v2.jsonl
    out/docling_raw.json        (text content for section-header checks)
    ../data/source.pdf

Outputs:
    out/page_map_v3.jsonl       corrected map
    out/fix2_report.json        machine-readable stats
    out/check2_pages/           annotated images for visual check

Changes applied
---------------
1. For every page, list large (>50×50 pt) PDF images via page.get_image_info().
   After step 2 (box extension) any image whose overlap with any picture or table
   region is still < 50 % of the image area becomes a new region:
     type="picture", source="pdf_image", placed in position order.

2. If a Docling picture region is smaller than the PDF image it most overlaps with
   (overlap/image_area ≥ 0.30), the picture box is extended to the union of both
   boxes.  Each change is reported.

3. A section_header directly above a table or picture (gap ≤ 20 pt, text has no
   leading number/letter prefix) is linked as caption_of that region.
   Also sets parent_id if it was null.

4. All region_ids and per-page orders are re-assigned from scratch in (page, t, l)
   order after all additions and extensions.
"""

import json
import pathlib
import re
import sys
from collections import defaultdict

V2_MAP    = pathlib.Path(__file__).parent / "out" / "page_map_v2.jsonl"
RAW_JSON  = pathlib.Path(__file__).parent / "out" / "docling_raw.json"
PDF_PATH  = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
OUT_MAP   = pathlib.Path(__file__).parent / "out" / "page_map_v3.jsonl"
OUT_REPORT= pathlib.Path(__file__).parent / "out" / "fix2_report.json"

# A section_header whose text begins with one of these patterns is a numbered
# section, not a table/picture title.
_NUMBERED = re.compile(
    r'^(?:'
    r'\d+[\s.:]'            # digit(s):   "1."  "2 "
    r'|[IVXivxLCDM]{1,6}[\s.:]'  # Roman:  "I."  "IV."
    r'|[a-zA-Z]\.[\s]'     # single letter: "a. "  "A. "
    r')',
)

# Fields written to output
_OUT_FIELDS = (
    "region_id", "docling_ref", "page", "order", "type",
    "l", "t", "r", "b",
    "parent_id", "caption_of", "words_inside",
    "source", "continues_from",
)
_OPTIONAL = {"words_inside", "continues_from"}


# ── geometry ─────────────────────────────────────────────────────────────────

def _overlap(al, at, ar, ab, bl, bt, br, bb) -> float:
    """Intersection area of two rectangles."""
    ix = max(0.0, min(ar, br) - max(al, bl))
    iy = max(0.0, min(ab, bb) - max(at, bt))
    return ix * iy


def _area(l, t, r, b) -> float:
    return max(0.0, r - l) * max(0.0, b - t)


# ── step 2: extend picture boxes to cover their underlying PDF image ─────────

def extend_picture_boxes(regions: list, pdf) -> list:
    """
    For each picture region, find the PDF image it most overlaps.
    If overlap/image_area ≥ 0.30 and the image extends outside the picture box,
    expand the picture box to the union.
    Returns a list of extension dicts for the report.
    """
    page_pics = defaultdict(list)
    for r in regions:
        if r["type"] == "picture":
            page_pics[r["page"]].append(r)

    extensions = []
    for pg_idx in range(pdf.page_count):
        page_no = pg_idx + 1
        pics = page_pics[page_no]
        if not pics:
            continue
        for img in pdf[pg_idx].get_image_info(hashes=False, xrefs=False):
            il, it, ir, ib = img["bbox"]
            img_area = _area(il, it, ir, ib)
            if img_area < 100:
                continue
            # best-matching picture region
            best = max(
                pics,
                key=lambda p: _overlap(il, it, ir, ib, p["l"], p["t"], p["r"], p["b"]),
            )
            ov = _overlap(il, it, ir, ib, best["l"], best["t"], best["r"], best["b"])
            if ov / img_area < 0.30:
                continue  # image doesn't belong to this picture region
            # check if image extends outside the picture box
            if (il < best["l"] - 1 or it < best["t"] - 1 or
                    ir > best["r"] + 1 or ib > best["b"] + 1):
                old = (best["l"], best["t"], best["r"], best["b"])
                best["l"] = round(min(il, best["l"]), 3)
                best["t"] = round(min(it, best["t"]), 3)
                best["r"] = round(max(ir, best["r"]), 3)
                best["b"] = round(max(ib, best["b"]), 3)
                extensions.append({
                    "page":       page_no,
                    "docling_ref": best.get("docling_ref"),
                    "old_box":    old,
                    "new_box":    (best["l"], best["t"], best["r"], best["b"]),
                    "img_box":    (round(il,2), round(it,2), round(ir,2), round(ib,2)),
                })
    return extensions


# ── step 1: add new regions for uncovered PDF images ────────────────────────

def add_pdf_image_regions(regions: list, pdf) -> list:
    """
    For every large PDF image (>50×50 pt) whose overlap with any picture or
    table region (after box extension) is < 50 % of the image area, add a new
    region: type='picture', source='pdf_image'.
    Returns the list of new region dicts.
    """
    page_pt = defaultdict(list)   # picture + table regions per page
    for r in regions:
        if r["type"] in ("picture", "table"):
            page_pt[r["page"]].append(r)

    new_regions = []
    summary = []
    for pg_idx in range(pdf.page_count):
        page_no = pg_idx + 1
        pt = page_pt[page_no]
        for img in pdf[pg_idx].get_image_info(hashes=False, xrefs=False):
            il, it, ir, ib = img["bbox"]
            w, h = ir - il, ib - it
            if w <= 50 or h <= 50:
                continue
            img_area = w * h
            max_ov = max(
                (_overlap(il, it, ir, ib, r["l"], r["t"], r["r"], r["b"]) for r in pt),
                default=0.0,
            )
            if max_ov / img_area >= 0.50:
                continue  # already covered
            new_regions.append({
                "docling_ref": None,
                "page":        page_no,
                "type":        "picture",
                "l": round(il, 3), "t": round(it, 3),
                "r": round(ir, 3), "b": round(ib, 3),
                "source":      "pdf_image",
                "_img_px":     (img["width"], img["height"]),
            })
            summary.append({
                "page":    page_no,
                "img_box": (round(il,2),round(it,2),round(ir,2),round(ib,2)),
                "img_px":  (img["width"], img["height"]),
                "coverage": round(max_ov / img_area, 3),
            })
    return new_regions, summary


# ── step 3: link section headers as captions ────────────────────────────────

def link_section_headers_as_captions(regions: list, ref_text: dict) -> list:
    """
    For each section_header with no caption_of, check if it is directly above
    (within 20 pt) a table or picture AND its text has no leading number/letter
    prefix.  If so, set caption_of and parent_id to that region's id.
    Returns a list of link dicts for the report.
    """
    page_map = defaultdict(list)
    for r in regions:
        page_map[r["page"]].append(r)

    added = []
    for r in regions:
        if r["type"] != "section_header" or r.get("caption_of") is not None:
            continue
        text = ref_text.get(r.get("docling_ref", ""), "").strip()
        if _NUMBERED.match(text):
            continue

        targets = [
            x for x in page_map[r["page"]]
            if x["type"] in ("table", "picture") and x["t"] >= r["b"] - 1
        ]
        if not targets:
            continue
        dist, tgt = min(((x["t"] - r["b"], x) for x in targets), key=lambda c: c[0])
        if dist > 20:
            continue

        r["caption_of"] = tgt["region_id"]
        if r.get("parent_id") is None:
            r["parent_id"] = tgt["region_id"]
        added.append({
            "sh_region_id":  r["region_id"],
            "tgt_region_id": tgt["region_id"],
            "tgt_type":      tgt["type"],
            "dist_pt":       round(dist, 1),
            "page":          r["page"],
            "text":          text[:80],
        })
    return added


# ── sort + re-id ─────────────────────────────────────────────────────────────

def sort_and_assign_ids(regions: list) -> None:
    regions.sort(key=lambda r: (r["page"], r["t"], r["l"]))
    page_ctr = defaultdict(int)
    for i, r in enumerate(regions):
        r["region_id"] = i
        r["order"]     = page_ctr[r["page"]]
        page_ctr[r["page"]] += 1


# ── update links after re-id ─────────────────────────────────────────────────

def remap_ids(regions: list, old_to_new: dict) -> None:
    """Update parent_id, caption_of, continues_from to new region_ids."""
    for r in regions:
        for field in ("parent_id", "caption_of", "continues_from"):
            v = r.get(field)
            if v is not None:
                r[field] = old_to_new.get(v, v)


# ── output ───────────────────────────────────────────────────────────────────

def write_map(regions: list, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for r in regions:
            rec = {k: r.get(k) for k in _OUT_FIELDS}
            rec = {k: v for k, v in rec.items()
                   if v is not None or k not in _OPTIONAL}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    for p in (V2_MAP, RAW_JSON, PDF_PATH):
        if not p.exists():
            sys.exit(f"Missing: {p}")

    print("Loading page_map_v2.jsonl …")
    with V2_MAP.open(encoding="utf-8") as fh:
        regions = [json.loads(line) for line in fh]
    n_v2 = len(regions)
    print(f"  {n_v2} regions in v2")

    print("Loading text content from docling_raw.json …")
    with RAW_JSON.open(encoding="utf-8") as fh:
        raw = json.load(fh)
    ref_text = {t["self_ref"]: (t.get("text") or t.get("orig") or "")
                for t in raw.get("texts", [])}

    import pymupdf
    pdf = pymupdf.open(str(PDF_PATH))

    # ── 2. extend picture boxes ──────────────────────────────────────────────
    print("Extending picture boxes to cover their PDF images …")
    extensions = extend_picture_boxes(regions, pdf)
    print(f"  {len(extensions)} picture boxes extended")
    for e in extensions[:10]:
        print(f"    p{e['page']} {e['docling_ref']}: "
              f"{tuple(round(x,1) for x in e['old_box'])} → "
              f"{tuple(round(x,1) for x in e['new_box'])}")

    # ── 1. add pdf_image regions ─────────────────────────────────────────────
    print("Finding uncovered large PDF images …")
    new_regions, img_summary = add_pdf_image_regions(regions, pdf)
    print(f"  {len(new_regions)} new pdf_image regions")
    for nr in new_regions:
        print(f"    p{nr['page']} box={nr['l'],nr['t'],nr['r'],nr['b']}")

    # save old region_id → new after re-sort (need to remap links)
    old_ids = {r["region_id"]: r for r in regions}

    # merge
    all_regions = regions + new_regions
    # clean temp field
    for r in all_regions:
        r.pop("_img_px", None)

    # ── re-sort and re-assign ids ────────────────────────────────────────────
    # First build old→new mapping candidate list (before sort)
    old_rid_map = {}   # old region_id → region object (for docling regions)
    for r in regions:
        if "region_id" in r:
            old_rid_map[r["region_id"]] = r

    sort_and_assign_ids(all_regions)

    # Build old→new id map
    old_to_new = {old_rid: r["region_id"]
                  for old_rid, r in old_rid_map.items()}
    remap_ids(all_regions, old_to_new)

    # ── 3. link section headers as captions ─────────────────────────────────
    print("Linking section headers as captions …")
    sh_links = link_section_headers_as_captions(all_regions, ref_text)
    print(f"  {len(sh_links)} section headers linked")
    for lk in sh_links[:20]:
        print(f"    p{lk['page']} sh#{lk['sh_region_id']} → "
              f"{lk['tgt_type']}#{lk['tgt_region_id']} "
              f"({lk['dist_pt']}pt): {lk['text']!r}")

    pdf.close()

    # ── write output ─────────────────────────────────────────────────────────
    write_map(all_regions, OUT_MAP)
    n_v3 = len(all_regions)
    print(f"\nWrote {OUT_MAP}  ({n_v3} regions)")

    # ── report ───────────────────────────────────────────────────────────────
    type_counts = defaultdict(int)
    for r in all_regions:
        key = r["source"] if r["source"] == "pdf_image" else r["type"]
        type_counts[key] += 1

    report = {
        "n_v2":               n_v2,
        "n_v3":               n_v3,
        "n_new_pdf_image":    len(new_regions),
        "n_extensions":       len(extensions),
        "n_sh_links":         len(sh_links),
        "extensions":         extensions,
        "new_pdf_image_regions": img_summary,
        "sh_links":           sh_links,
    }
    OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Wrote {OUT_REPORT}")


if __name__ == "__main__":
    main()
