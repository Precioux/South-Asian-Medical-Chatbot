#!/usr/bin/env python3
"""
fix_map.py – step 1 (corrected): build page_map_v2.jsonl from docling_raw.json.

Usage:
    python fix_map.py          (requires pymupdf; run under senv)

Inputs:
    out/docling_raw.json       raw DoclingDocument JSON (Docling 2.156.0 / schema 1.12.0)
    ../data/source.pdf         source PDF  (text layer read with PyMuPDF, positions only)

Outputs:
    out/page_map_v2.jsonl      corrected region map
    out/fix_report.json        machine-readable stats for the work log

Region record fields
--------------------
region_id      int    unique sequential id across the whole document (0-based)
docling_ref    str    item self_ref from docling_raw.json; null for gap regions
page           int    PDF page number (1-based)
order          int    reading order within the page (0-based, sorted by t then l)
type           str    docling label or "text"/"footnote" for text-layer gap regions
l, t, r, b     float  bbox in PDF points, top-left origin, (0,0) = top-left of page
parent_id      int|null  region_id of the enclosing table or picture (captions,
                          footnotes, and any text whose docling parent is a table/picture)
caption_of     int|null  region_id of the table or picture this region captions
words_inside   int|null  for picture regions only: count of PDF text-layer words
                          whose centre is inside this box (0 = image only)
source         str    "docling" | "text_layer_gap"
continues_from int|null  for gap text blocks at the top of a page: region_id of the
                          last text region on the previous page
"""

import json
import pathlib
import re
import sys
from collections import defaultdict

RAW_JSON   = pathlib.Path(__file__).parent / "out" / "docling_raw.json"
PDF_PATH   = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
OUT_MAP    = pathlib.Path(__file__).parent / "out" / "page_map_v2.jsonl"
OUT_REPORT = pathlib.Path(__file__).parent / "out" / "fix_report.json"

# Caption text pattern: "Table 2_", "Table-4", "Fig. 1", "Figure (1)", "Algorithm 3"
_CAP_RE = re.compile(
    r'(Table|Tab\.?|Figure|Fig\.?|Algorithm)\s*[-_.:( ]?\s*\d',
    re.IGNORECASE,
)

# Fields written to the output file
_OUT_FIELDS = (
    "region_id", "docling_ref", "page", "order", "type",
    "l", "t", "r", "b",
    "parent_id", "caption_of", "words_inside",
    "source", "continues_from",
)

# Optional fields: omitted when None
_OPTIONAL = {"words_inside", "continues_from"}


# ── coordinate conversion ────────────────────────────────────────────────────

def _to_topleft(bbox: dict, page_height: float) -> tuple:
    """Docling BOTTOMLEFT → top-left origin (y increases downward)."""
    l = round(bbox["l"], 3)
    r = round(bbox["r"], 3)
    t = round(page_height - bbox["t"], 3)   # new top  = height - old top
    b = round(page_height - bbox["b"], 3)   # new bottom = height - old bottom
    # guard: ensure t < b (rounding may flip equal values)
    if t > b:
        t, b = b, t
    return l, t, r, b


def _centre_inside(cx: float, cy: float,
                   l: float, t: float, r: float, b: float) -> bool:
    return l <= cx <= r and t <= cy <= b


# ── step 1: collect all docling items that have a position ──────────────────

def collect_docling_regions(doc: dict) -> list:
    """
    Returns a list of region dicts for every text, table, and picture item
    in the DoclingDocument that has at least one prov entry.

    Every item is included regardless of its parent (body, group, table, picture).
    Items whose docling parent is a table or picture carry _parent_ref so that
    parent_id can be resolved once region_ids are assigned.

    Internal processing fields (prefixed _) are stripped before writing output.
    """
    page_heights = {
        int(k): v["size"]["height"]
        for k, v in doc.get("pages", {}).items()
    }

    regions = []

    for collection, items in (
        ("tables",   doc.get("tables",   [])),
        ("pictures", doc.get("pictures", [])),
        ("texts",    doc.get("texts",    [])),
    ):
        for item in items:
            prov_list = item.get("prov", [])
            if not prov_list:
                continue
            prov = prov_list[0]           # one bbox per region
            pg   = prov["page_no"]
            ph   = page_heights.get(pg, 792.0)
            l, t, r, b = _to_topleft(prov["bbox"], ph)

            parent = item.get("parent") or {}
            parent_ref = parent.get("$ref") if isinstance(parent, dict) else None
            # only propagate the parent if it is a table or picture
            if parent_ref and not (
                parent_ref.startswith("#/tables/") or
                parent_ref.startswith("#/pictures/")
            ):
                parent_ref = None

            # For caption pattern-matching we need the text, but it must
            # never appear in the output.
            text = ""
            if collection == "texts":
                text = item.get("text") or item.get("orig") or ""

            regions.append({
                # output fields
                "docling_ref": item["self_ref"],
                "page":        pg,
                "type":        item.get("label", collection.rstrip("s")),
                "l": l, "t": t, "r": r, "b": b,
                "source":      "docling",
                # processing fields (stripped before writing)
                "_parent_ref": parent_ref,
                "_text":       text,
            })

    return regions, page_heights


# ── step 2 & 3: sort and assign ids ─────────────────────────────────────────

def sort_and_assign_ids(regions: list) -> None:
    """
    Sort all regions by (page, t, l) — this naturally places captions and
    footnotes before or after their parent based on their physical position.
    Then assign region_id globally and order within each page.
    """
    regions.sort(key=lambda r: (r["page"], r["t"], r["l"]))
    page_ctr = defaultdict(int)
    for i, r in enumerate(regions):
        r["region_id"] = i
        r["order"]     = page_ctr[r["page"]]
        page_ctr[r["page"]] += 1


# ── step 4: resolve parent_id and caption_of from docling structure ─────────

def resolve_parent_ids(regions: list) -> None:
    """
    Convert _parent_ref (docling self_ref string) → parent_id (region_id int).
    For captions, also set caption_of = parent_id.
    """
    ref_to_id = {r["docling_ref"]: r["region_id"]
                 for r in regions if r.get("docling_ref")}
    for r in regions:
        pr = r.pop("_parent_ref", None)
        r["parent_id"]  = ref_to_id.get(pr) if pr else None
        r["caption_of"] = r["parent_id"] if r["type"] == "caption" else None


# ── step 5: link unlinked captions by text pattern + proximity ──────────────

def link_captions_by_pattern(regions: list) -> list:
    """
    For caption-type regions whose caption_of is still None, check whether
    the region's text matches a caption-like prefix (Table|Figure|Fig|Tab|Algorithm
    followed by a separator and a digit). If it does, link it to the nearest
    table or picture above or below on the same page.

    Returns a list of dicts describing each newly added link (for the report).
    """
    added = []

    page_map = defaultdict(list)
    for r in regions:
        page_map[r["page"]].append(r)

    for r in regions:
        if r["type"] != "caption" or r.get("caption_of") is not None:
            continue
        text = r.get("_text", "") or ""
        if not _CAP_RE.search(text):
            continue

        targets = [x for x in page_map[r["page"]]
                   if x["type"] in ("table", "picture")]
        if not targets:
            continue

        # nearest above (target.b ≤ r.t)
        above = [(r["t"] - x["b"], x) for x in targets if x["b"] <= r["t"] + 2]
        # nearest below (target.t ≥ r.b)
        below = [(x["t"] - r["b"], x) for x in targets if x["t"] >= r["b"] - 2]

        candidates = [(d, x, "above_caption") for d, x in above] + \
                     [(d, x, "below_caption") for d, x in below]
        if not candidates:
            continue

        dist, best, direction = min(candidates, key=lambda c: c[0])
        r["caption_of"] = best["region_id"]
        if r["parent_id"] is None:
            r["parent_id"] = best["region_id"]
        added.append({
            "caption_region_id": r["region_id"],
            "linked_to_id":      best["region_id"],
            "direction":         direction,
            "dist_pt":           round(dist, 1),
            "text_prefix":       text[:80],
        })

    return added


# ── step 6: picture word counts ──────────────────────────────────────────────

def add_picture_word_counts(regions: list, pdf) -> dict:
    """
    For every picture region, count how many PDF text-layer words have their
    centre inside its bbox.  Stores words_inside on the region.
    Returns {page_no: words_list} cache for reuse.
    """
    pic_pages = {r["page"] for r in regions if r["type"] == "picture"}
    words_cache = {}
    for pg in pic_pages:
        words_cache[pg] = pdf[pg - 1].get_text("words")

    pics_zero = []
    for r in regions:
        if r["type"] != "picture":
            continue
        words = words_cache.get(r["page"], [])
        count = sum(
            1 for w in words
            if _centre_inside(
                (w[0] + w[2]) / 2, (w[1] + w[3]) / 2,
                r["l"], r["t"], r["r"], r["b"],
            )
        )
        r["words_inside"] = count
        if count == 0:
            pics_zero.append(r)

    return words_cache, pics_zero


# ── step 7: find words in no region, group, add gap regions ─────────────────

def find_and_fill_gaps(docling_regions: list, pdf, words_cache: dict) -> tuple:
    """
    For every page that has a text layer, find words whose centre is inside
    no existing region.  Group uncovered words by PyMuPDF block_no (which
    already reflects natural line/paragraph grouping in the PDF text layer).
    Add a new region for each such block.

    Gap block classification:
      - directly below a table or picture (gap block top within 40 pt of its
        bottom): type = "footnote", parent_id = that table/picture.
      - at the very top of the page (above all body regions): type = "text",
        _at_top = True  (continues_from resolved later).
      - otherwise: type = "text".

    Returns:
      gap_regions       list of new region dicts
      no_text_pages     list of page numbers with no text layer
      cov_before        {page: {"total": n, "covered": n}}
      cov_after         {page: {"total": n, "covered": n}}
    """
    page_regs = defaultdict(list)
    for r in docling_regions:
        page_regs[r["page"]].append(r)

    no_text_pages = []
    gap_regions   = []
    cov_before    = {}
    cov_after     = {}

    for pg_idx in range(pdf.page_count):
        page_no = pg_idx + 1
        # use cached words when available (picture-word-count pass already fetched them)
        if page_no in words_cache:
            words = words_cache[page_no]
        else:
            words = pdf[pg_idx].get_text("words")

        if not words:
            no_text_pages.append(page_no)
            continue

        regs = page_regs[page_no]

        # ── coverage before ──────────────────────────────────────────────────
        uncovered = []
        n_covered = 0
        for w in words:
            cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
            if any(_centre_inside(cx, cy, r["l"], r["t"], r["r"], r["b"])
                   for r in regs):
                n_covered += 1
            else:
                uncovered.append(w)

        cov_before[page_no] = {"total": len(words), "covered": n_covered}

        if not uncovered:
            cov_after[page_no] = {"total": len(words), "covered": len(words)}
            continue

        # ── group uncovered words by block_no ────────────────────────────────
        blocks: dict[int, list] = defaultdict(list)
        for w in uncovered:
            blocks[int(w[5])].append(w)

        # reference objects for classification
        tables_pics = [r for r in regs if r["type"] in ("table", "picture")]
        body_regs   = [r for r in regs
                       if r["type"] not in ("page_header", "page_footer")]
        body_top    = min((r["t"] for r in body_regs), default=9999.0)

        for _bn, bwords in sorted(blocks.items()):
            bl = round(min(w[0] for w in bwords), 3)
            bt = round(min(w[1] for w in bwords), 3)
            br = round(max(w[2] for w in bwords), 3)
            bb = round(max(w[3] for w in bwords), 3)

            gap_type    = "text"
            parent_ref  = None
            at_top      = False

            # directly below a table or picture?
            for r in tables_pics:
                gap_top_rel = bt - r["b"]
                if -2 <= gap_top_rel <= 40:    # small tolerance for rounding
                    gap_type   = "footnote"
                    parent_ref = r["docling_ref"]
                    break

            # at the top of the page, before all body regions?
            if gap_type == "text" and body_regs and bt < body_top - 5:
                at_top = True

            gap_regions.append({
                "docling_ref": None,
                "page":        page_no,
                "type":        gap_type,
                "l": bl, "t": bt, "r": br, "b": bb,
                "source":      "text_layer_gap",
                "_parent_ref": parent_ref,
                "_text":       None,
                "_at_top":     at_top,
            })

        # after adding gap regions every word is covered
        cov_after[page_no] = {"total": len(words), "covered": len(words)}

    return gap_regions, no_text_pages, cov_before, cov_after


# ── step 8: resolve continues_from ──────────────────────────────────────────

def resolve_continues_from(regions: list) -> None:
    """
    For gap text blocks that are at the top of a page (_at_top = True),
    set continues_from = region_id of the last text/list_item region on the
    previous page (by order).  Strips _at_top from all regions.
    """
    # last text-type region on each page, by order
    last_text: dict[int, int] = {}   # page → region_id
    for r in regions:
        if r["type"] in ("text", "list_item", "section_header") \
                and r.get("source") == "docling":
            pg = r["page"]
            if pg not in last_text or r["order"] > regions[last_text[pg]]["order"]:
                last_text[pg] = r["region_id"]

    for r in regions:
        at_top = r.pop("_at_top", False)
        if at_top and r.get("source") == "text_layer_gap" and r["type"] == "text":
            r["continues_from"] = last_text.get(r["page"] - 1)


# ── output helper ────────────────────────────────────────────────────────────

def write_map(regions: list, path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for r in regions:
            rec = {}
            for k in _OUT_FIELDS:
                v = r.get(k)
                if v is None and k in _OPTIONAL:
                    continue
                rec[k] = v
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    for p in (RAW_JSON, PDF_PATH):
        if not p.exists():
            sys.exit(f"Missing: {p}")

    print("Loading docling_raw.json …")
    with RAW_JSON.open(encoding="utf-8") as fh:
        doc = json.load(fh)

    # ── 1. collect all docling items with positions ──────────────────────────
    docling_regions, page_heights = collect_docling_regions(doc)
    n_docling = len(docling_regions)
    print(f"  {n_docling} items with prov in raw output")

    import pymupdf
    print("Opening PDF …")
    pdf = pymupdf.open(str(PDF_PATH))

    # ── 2. picture word counts (also builds words_cache) ────────────────────
    print("Computing picture word counts …")
    words_cache, pics_zero = add_picture_word_counts(docling_regions, pdf)
    print(f"  {len(pics_zero)} pictures with 0 words (image-only)")

    # ── 3. coverage gaps ─────────────────────────────────────────────────────
    print("Finding coverage gaps …")
    gap_regions, no_text_pages, cov_before, cov_after = find_and_fill_gaps(
        docling_regions, pdf, words_cache
    )
    # fill words_cache for the remaining pages (gap search reads all pages)
    print(f"  Pages without text layer: {no_text_pages}")
    print(f"  Gap regions added: {len(gap_regions)}")

    pdf.close()

    # ── 4. merge + sort + assign ids ────────────────────────────────────────
    all_regions = docling_regions + gap_regions
    sort_and_assign_ids(all_regions)
    n_total = len(all_regions)
    print(f"  Total regions: {n_total}  (docling {n_docling} + gap {len(gap_regions)})")

    # ── 5. resolve parent_id / caption_of from docling structure ────────────
    resolve_parent_ids(all_regions)

    # ── 6. link unlinked captions by text pattern ────────────────────────────
    added_links = link_captions_by_pattern(all_regions)
    n_linked_docling = sum(
        1 for r in all_regions
        if r["type"] == "caption" and r.get("caption_of") is not None
           and r.get("source") == "docling"
    )
    print(f"  Captions linked by Docling: {n_linked_docling}")
    print(f"  Captions linked by pattern: {len(added_links)}")
    for lk in added_links:
        print(f"    #{lk['caption_region_id']} → #{lk['linked_to_id']}"
              f" ({lk['direction']}, {lk['dist_pt']} pt): {lk['text_prefix']!r}")

    # ── 7. resolve continues_from ────────────────────────────────────────────
    resolve_continues_from(all_regions)

    # ── 8. strip internal processing fields ─────────────────────────────────
    for r in all_regions:
        r.pop("_parent_ref", None)
        r.pop("_text", None)
        r.pop("_at_top", None)

    # ── 9. write output ──────────────────────────────────────────────────────
    write_map(all_regions, OUT_MAP)
    print(f"\nWrote {OUT_MAP}  ({n_total} regions)")

    # ── 10. coverage summary ─────────────────────────────────────────────────
    total_w = sum(v["total"]   for v in cov_before.values())
    cov_b   = sum(v["covered"] for v in cov_before.values())
    cov_a   = sum(v["total"]   for v in cov_after.values())   # = 100% per page
    print(f"\nWord coverage (pages with text layer):")
    print(f"  before gap fill: {cov_b}/{total_w} = {100*cov_b/total_w:.1f}%")
    print(f"  after  gap fill: {cov_a}/{total_w} = {100*cov_a/total_w:.1f}%")

    # pages with <100% before
    uncov_pages = [(pg, v) for pg, v in cov_before.items() if v["covered"] < v["total"]]
    print(f"  pages with gaps: {len(uncov_pages)}")

    # ── 11. report ───────────────────────────────────────────────────────────
    type_counts = defaultdict(int)
    for r in all_regions:
        type_counts[r["type"]] += 1

    report = {
        "n_docling_with_prov": n_docling,
        "n_gap_regions":       len(gap_regions),
        "n_total_regions":     n_total,
        "no_text_layer_pages": no_text_pages,
        "type_counts":         dict(sorted(type_counts.items(), key=lambda x: -x[1])),
        "captions_linked_docling": n_linked_docling,
        "captions_linked_pattern": len(added_links),
        "added_caption_links": added_links,
        "pictures_zero_words": [
            {"region_id": r["region_id"], "page": r["page"]}
            for r in pics_zero
        ],
        "coverage_before": {str(k): v for k, v in cov_before.items()},
        "coverage_after":  {str(k): v for k, v in cov_after.items()},
        "coverage_summary": {
            "total_words":     total_w,
            "covered_before":  cov_b,
            "covered_after":   cov_a,
            "pct_before":      round(100 * cov_b / total_w, 2) if total_w else 0,
            "pct_after":       round(100 * cov_a / total_w, 2) if total_w else 0,
        },
    }
    OUT_REPORT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Wrote {OUT_REPORT}")


if __name__ == "__main__":
    main()
