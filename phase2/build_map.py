#!/usr/bin/env python3
"""
Build the page-structure map from Docling's raw JSON output.

Usage:
    python build_map.py

Input:  out/docling_raw.json
Output: out/page_map.jsonl   one JSON object per line, one line per document region

Each record:
    page       int   PDF page number (1-based)
    order      int   position within the page in reading order (0-based)
    type       str   Docling label: text | section_header | list_item | caption |
                     footnote | formula | checkbox_unselected | table | picture |
                     page_header | page_footer | …
    l          float left edge, PDF points, top-left origin
    t          float top edge,  PDF points, top-left origin  (t < b)
    r          float right edge, PDF points, top-left origin
    b          float bottom edge, PDF points, top-left origin
    caption_of str|null  self_ref of the parent table or picture when this region
                         is a caption; null for all other region types

Reading order follows the depth-first traversal of the DoclingDocument body tree
(body → groups → texts / tables / pictures), which is the order Docling assigned.
Captions are emitted immediately after their parent table or picture.
Regions that have no prov (no position in the PDF) are skipped.
"""

import json
import pathlib
import sys

RAW_JSON = pathlib.Path(__file__).parent / "out" / "docling_raw.json"
OUT_MAP  = pathlib.Path(__file__).parent / "out" / "page_map.jsonl"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _bbox_topleft(bbox: dict, page_height: float) -> tuple[float, float, float, float]:
    """Convert a Docling bbox (BOTTOMLEFT origin) to top-left origin."""
    l = bbox["l"]
    r = bbox["r"]
    # In BOTTOMLEFT: t > b (t is the higher y from the bottom).
    # In TOPLEFT:    new_t = page_height - old_t  (smaller value)
    #                new_b = page_height - old_b  (larger value)
    t = page_height - bbox["t"]
    b = page_height - bbox["b"]
    return round(l, 3), round(t, 3), round(r, 3), round(b, 3)


def _resolve(ref: str, lookup: dict) -> dict | None:
    """Resolve a $ref string like '#/texts/42' to its item dict."""
    return lookup.get(ref)


# ---------------------------------------------------------------------------
# tree walk: yields (item, caption_of) in document reading order
# ---------------------------------------------------------------------------

def _walk(node_ref: str, lookup: dict, caption_parent: str | None = None):
    """
    Depth-first walk of the document tree starting at node_ref.

    Yields (item_dict, caption_of_ref):
      - item_dict     : the item (text / table / picture / group)
      - caption_of_ref: self_ref of the parent table/picture when item is a
                        caption; None otherwise
    """
    item = _resolve(node_ref, lookup)
    if item is None:
        return

    collection = node_ref.split("/")[1] if node_ref.startswith("#/") else ""

    if collection == "groups":
        # Groups are containers: recurse into their children.
        for child_ref_obj in item.get("children", []):
            yield from _walk(child_ref_obj["$ref"], lookup)

    elif collection == "tables":
        yield item, None
        for cap_ref_obj in item.get("captions", []):
            yield from _walk(cap_ref_obj["$ref"], lookup, caption_parent=node_ref)
        for fn_ref_obj in item.get("footnotes", []):
            yield from _walk(fn_ref_obj["$ref"], lookup)

    elif collection == "pictures":
        yield item, None
        for cap_ref_obj in item.get("captions", []):
            yield from _walk(cap_ref_obj["$ref"], lookup, caption_parent=node_ref)

    elif collection == "texts":
        yield item, caption_parent

    # key_value_items, form_items, etc. are skipped (no bbox in this doc)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> None:
    if not RAW_JSON.exists():
        sys.exit(f"Raw Docling JSON not found: {RAW_JSON}\nRun run_docling.py first.")

    print(f"Loading {RAW_JSON} …")
    with RAW_JSON.open(encoding="utf-8") as fh:
        doc = json.load(fh)

    schema = doc.get("schema_name", "?")
    version = doc.get("version", "?")
    print(f"  schema={schema}  version={version}")

    # Page heights keyed by page number (int).
    page_heights: dict[int, float] = {
        int(k): v["size"]["height"]
        for k, v in doc.get("pages", {}).items()
    }

    # Build a flat lookup: self_ref -> item dict for every collection.
    lookup: dict[str, dict] = {}
    for collection in ("texts", "tables", "pictures", "groups",
                       "key_value_items", "form_items"):
        for item in doc.get(collection, []):
            lookup[item["self_ref"]] = item

    # Walk the body tree in document reading order.
    # Per-page counters to assign within-page order.
    page_order: dict[int, int] = {}
    records: list[dict] = []

    body_children = doc.get("body", {}).get("children", [])

    for child_ref_obj in body_children:
        for item, caption_of in _walk(child_ref_obj["$ref"], lookup):
            prov_list = item.get("prov", [])
            if not prov_list:
                continue  # no position → skip

            prov = prov_list[0]  # take the first (and usually only) provenance
            pg = prov["page_no"]
            ph = page_heights.get(pg, 792.0)
            l, t, r, b = _bbox_topleft(prov["bbox"], ph)

            order = page_order.get(pg, 0)
            page_order[pg] = order + 1

            records.append({
                "page":       pg,
                "order":      order,
                "type":       item.get("label", "unknown"),
                "l":          l,
                "t":          t,
                "r":          r,
                "b":          b,
                "caption_of": caption_of,
            })

    # Write JSONL
    OUT_MAP.parent.mkdir(parents=True, exist_ok=True)
    with OUT_MAP.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Summary
    n_pages  = len(page_order)
    n_caps   = sum(1 for r in records if r["caption_of"] is not None)
    types    = {}
    for r in records:
        types[r["type"]] = types.get(r["type"], 0) + 1

    print(f"Wrote {len(records)} regions across {n_pages} pages → {OUT_MAP}")
    print(f"  captions linked to parent: {n_caps}")
    print("  region types:")
    for lbl, cnt in sorted(types.items(), key=lambda x: -x[1]):
        print(f"    {lbl:<30s} {cnt:>6}")


if __name__ == "__main__":
    main()
