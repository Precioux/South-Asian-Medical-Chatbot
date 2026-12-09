#!/usr/bin/env python3
"""
fix_v1.py – produce page_text_v2.jsonl from v1 + v3.

Adds docling_ref, parent_id, caption_of, continues_from from page_map_v3.jsonl
(matched by region_id); keeps every other v1 field unchanged.
Runs field checks and picture / empty-text reports.

Usage: python fix_v1.py      (stdlib + pymupdf for page-image check)
"""

import json
import pathlib
import sys

V1    = pathlib.Path(__file__).parent / "out" / "page_text_v1.jsonl"
V3    = pathlib.Path(__file__).parent / "out" / "page_map_v3.jsonl"
V2    = pathlib.Path(__file__).parent / "out" / "page_text_v2.jsonl"
PDF   = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
PAGES = pathlib.Path(__file__).parent.parent / "pages"

ADDR_FIELDS = ("docling_ref", "parent_id", "caption_of", "continues_from")

# ── load ──────────────────────────────────────────────────────────────────────

print("Loading …")
with V1.open(encoding="utf-8") as f:
    v1 = [json.loads(l) for l in f]
with V3.open(encoding="utf-8") as f:
    v3 = [json.loads(l) for l in f]

v3_by_id = {r["region_id"]: r for r in v3}
v1_ids   = {r["region_id"] for r in v1}
v3_ids   = {r["region_id"] for r in v3}

print(f"  v1: {len(v1)} regions   v3: {len(v3)} regions")

# ── 1. build v2: add addressing fields from v3 ───────────────────────────────

v2 = []
for r in v1:
    rec = dict(r)                           # copy all v1 fields
    m   = v3_by_id[r["region_id"]]          # matching v3 record
    for k in ADDR_FIELDS:
        v = m.get(k)
        if v is not None:
            rec[k] = v
        elif k in rec and rec[k] is None:
            del rec[k]                      # drop explicit None (keep absent)
    v2.append(rec)

# ── write v2 ─────────────────────────────────────────────────────────────────

with V2.open("w", encoding="utf-8") as f:
    for rec in v2:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
print(f"Wrote {V2}")

# ── 2. checks ─────────────────────────────────────────────────────────────────

print("\n=== Checks ===")

# 2a. region_id sets match
only_v1 = v1_ids - v3_ids
only_v3 = v3_ids - v1_ids
print(f"region_id only in v1: {len(only_v1)}  only in v3: {len(only_v3)}")
assert not only_v1 and not only_v3, "region_id mismatch!"
print("  ✓ region_id sets identical")

# 2b. page and bbox identical
mismatch_pg  = []
mismatch_box = []
for rec in v2:
    m = v3_by_id[rec["region_id"]]
    if rec["page"] != m["page"]:
        mismatch_pg.append(rec["region_id"])
    for k in ("l", "t", "r", "b"):
        if abs(rec[k] - m[k]) > 0.001:
            mismatch_box.append((rec["region_id"], k, rec[k], m[k]))
print(f"page mismatch: {len(mismatch_pg)}  bbox mismatch: {len(mismatch_box)}")
if mismatch_pg:
    print("  BAD page:", mismatch_pg[:5])
if mismatch_box:
    print("  BAD box:", mismatch_box[:5])
if not mismatch_pg and not mismatch_box:
    print("  ✓ page and bbox identical with map")

# 2c. counts of non-empty addressing fields
v2_cap  = sum(1 for r in v2 if r.get("caption_of")    is not None)
v2_par  = sum(1 for r in v2 if r.get("parent_id")     is not None)
v2_cont = sum(1 for r in v2 if r.get("continues_from") is not None)
v2_dref = sum(1 for r in v2 if r.get("docling_ref")   is not None)
print(f"v2 caption_of={v2_cap}  parent_id={v2_par}  "
      f"continues_from={v2_cont}  docling_ref={v2_dref}")
expected = {"caption_of": 135, "parent_id": 579, "continues_from": 15,
            "docling_ref": 9336}
for k, exp in expected.items():
    got = {"caption_of": v2_cap, "parent_id": v2_par,
           "continues_from": v2_cont, "docling_ref": v2_dref}[k]
    mark = "✓" if got == exp else "✗"
    print(f"  {mark} {k}: got {got} expected {exp}")

# 2d. every link points to an existing region_id
all_ids = {r["region_id"] for r in v2}
bad_links = []
for r in v2:
    for k in ("parent_id", "caption_of", "continues_from"):
        v = r.get(k)
        if v is not None and v not in all_ids:
            bad_links.append((r["region_id"], k, v))
print(f"Bad links (point to non-existent region_id): {len(bad_links)}")
if bad_links:
    print("  EXAMPLES:", bad_links[:5])
else:
    print("  ✓ all links valid")

# ── 3. pictures: words and nesting ───────────────────────────────────────────

print("\n=== Pictures ===")
pics = [r for r in v2 if r.get("type") == "picture"]
print(f"Total pictures: {len(pics)}")
pics_with_words = [r for r in pics if isinstance(r.get("words_inside"), int) and r["words_inside"] > 0]
print(f"Pictures with words_inside > 0: {len(pics_with_words)}")

# Build parent_id index: parent_id → list of child regions
children_of = {}
for r in v2:
    pid = r.get("parent_id")
    if pid is not None:
        children_of.setdefault(pid, []).append(r)

for p in pics_with_words:
    rid = p["region_id"]
    children = children_of.get(rid, [])
    child_text_types = [c["type"] for c in children if c.get("type") not in ("caption",)]
    pt = p.get("picture_text") or ""
    if children:
        print(f"  p{p['page']} rid={rid}: {p['words_inside']} words, "
              f"{len(children)} child regions ({child_text_types[:5]}) → words in children ✓")
    else:
        if pt:
            print(f"  p{p['page']} rid={rid}: {p['words_inside']} words, "
                  f"no children, picture_text={pt[:60]!r} ✓")
        else:
            print(f"  p{p['page']} rid={rid}: {p['words_inside']} words, "
                  f"no children, picture_text MISSING → needs fill")

# ── 4. 7 empty text regions ───────────────────────────────────────────────────

print("\n=== 7 empty text regions ===")
TEXT_TYPES = {
    "text", "section_header", "list_item", "caption", "footnote",
    "page_header", "page_footer", "formula", "checkbox_unselected",
    "document_index",
}
empty = [r for r in v2 if r.get("type") in TEXT_TYPES and not (r.get("text") or "").strip()]
print(f"Count: {len(empty)}")
for r in empty:
    w = round(r["r"] - r["l"], 1)
    h = round(r["b"] - r["t"], 1)
    print(f"  p{r['page']} rid={r['region_id']} order={r['order']} "
          f"type={r['type']} bbox=({r['l']:.1f},{r['t']:.1f},{r['r']:.1f},{r['b']:.1f}) "
          f"size={w}×{h}pt docling_ref={r.get('docling_ref')}")

# Check the page image for p409 tiny boxes
print()
print("Checking p409 small boxes …")
import pymupdf
pdf = pymupdf.open(str(PDF))
p409 = pdf[408]
empty_p409 = [r for r in empty if r["page"] == 409]
for r in empty_p409:
    # Get words from PyMuPDF near the bbox
    words = p409.get_text("words")
    nearby = [w for w in words
              if abs((w[0]+w[2])/2 - (r["l"]+r["r"])/2) < 20
              and abs((w[1]+w[3])/2 - (r["t"]+r["b"])/2) < 20]
    print(f"  rid={r['region_id']} bbox=({r['l']:.1f},{r['t']:.1f},{r['r']:.1f},{r['b']:.1f}) "
          f"nearby_words={[w[4] for w in nearby]}")

# Check p1 zero-width boxes
print("Checking p1 zero-width boxes …")
p1 = pdf[0]
empty_p1 = [r for r in empty if r["page"] == 1]
for r in empty_p1:
    # Zero-width: nothing can be "inside" but check what's nearby
    nearby = [w for w in p1.get_text("words")
              if abs((w[0]+w[2])/2 - r["l"]) < 15
              and r["t"] <= (w[1]+w[3])/2 <= r["b"]]
    print(f"  rid={r['region_id']} l=r={r['l']:.1f} t={r['t']:.1f} b={r['b']:.1f} "
          f"nearby_words={[w[4] for w in nearby[:5]]}")

pdf.close()
print("\nDone.")
