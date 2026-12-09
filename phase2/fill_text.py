#!/usr/bin/env python3
"""
fill_text.py – Step 2: fill every region in page_map_v3.jsonl from the PDF
text layer.

Usage:
    python fill_text.py           (senv: pymupdf)

Inputs:
    out/page_map_v3.jsonl
    ../data/source.pdf

Outputs:
    out/page_text_v1.jsonl        one line per region, in map order
    out/fill_text_report.json     stats and check results
    out/fill_text_check.html      visual check for 16 pages
"""

import base64
import json
import pathlib
import random
import sys
from collections import Counter, defaultdict

V3_MAP    = pathlib.Path(__file__).parent / "out" / "page_map_v3.jsonl"
PDF_PATH  = pathlib.Path(__file__).parent.parent / "data" / "source.pdf"
OUT_MAP   = pathlib.Path(__file__).parent / "out" / "page_text_v1.jsonl"
OUT_RPT   = pathlib.Path(__file__).parent / "out" / "fill_text_report.json"
OUT_HTML  = pathlib.Path(__file__).parent / "out" / "fill_text_check.html"
PAGES_DIR = pathlib.Path(__file__).parent.parent / "pages"

REQUIRED_PAGES = [86, 97, 115, 116, 169, 360]
RANDOM_SEED    = 42
N_RANDOM       = 10

TEXT_TYPES = {
    "text", "section_header", "list_item", "caption", "footnote",
    "page_header", "page_footer", "formula", "checkbox_unselected",
    "document_index",
}

# ── Symbol / Wingdings decode ─────────────────────────────────────────────────

_SYM = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖαβχδεφγηιϕκλμνοπθρστυϖωξψζ"
))
_SYM.update({
    "\x20": " ", "\x22": "∀", "\x24": "∃", "\x27": "∋", "\x2a": "∗",
    "\x2b": "+", "\x2d": "−", "\x3c": "<", "\x3d": "=", "\x3e": ">",
    "\x40": "≅", "\x5e": "⊥", "\x7e": "∼", "\x95": "•", "\xa2": "′",
    "\xa3": "≤", "\xa5": "∞", "\xab": "↔", "\xac": "←", "\xad": "↑",
    "\xae": "→", "\xaf": "↓", "\xb0": "°", "\xb1": "±", "\xb2": "″",
    "\xb3": "≥", "\xb4": "×", "\xb5": "∝", "\xb7": "•", "\xb8": "÷",
    "\xb9": "≠", "\xba": "≡", "\xbb": "≈", "\xbc": "…", "\xd6": "√",
    "\xd7": "⋅", "\xdb": "⇔", "\xde": "⇒", "\xdf": "⇓",
})
_WD3 = {"\x8b": "↑", "\x8c": "↓", "\x86": "←", "\x87": "→"}


def _decode(text: str, font: str) -> str:
    if not any(0xF000 <= ord(c) <= 0xF0FF for c in text):
        return text
    out = []
    for c in text:
        o = ord(c)
        if not 0xF000 <= o <= 0xF0FF:
            out.append(c)
            continue
        k = chr(o - 0xF000)
        if "Symbol" in font:
            out.append(_SYM.get(k, "•"))
        elif "Wingdings3" in font:
            out.append(_WD3.get(k, "•"))
        else:
            out.append(" " if k == " " else "•")
    return "".join(out)


def _decoded_words_with_stats(page):
    """
    Returns (words_list, sym_counts, sym_examples).
    words_list: list of (x0,y0,x1,y1,word,block,line,wn) with decoded text.
    sym_counts: Counter of decoded characters (key = decoded char, value = count).
    sym_examples: list of {page, before, after} for first 20 private-use hits.
    """
    words = page.get_text("words")
    # Build span font map for private-use chars
    spans_with_pu = [
        (s["bbox"], s["font"])
        for b in page.get_text("dict")["blocks"]
        for ln in b.get("lines", [])
        for s in ln["spans"]
        if any(0xF000 <= ord(c) <= 0xF0FF for c in s["text"])
    ]

    sym_counts = Counter()
    sym_examples = []
    out = []
    for w in words:
        x0, y0, x1, y1, word_raw = w[0], w[1], w[2], w[3], w[4]
        block_no, line_no, word_no = w[5], w[6], w[7]
        if any(0xF000 <= ord(c) <= 0xF0FF for c in word_raw):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            font = next(
                (f for bb, f in spans_with_pu
                 if bb[0]-1 <= cx <= bb[2]+1 and bb[1]-1 <= cy <= bb[3]+1),
                "Symbol"
            )
            decoded = _decode(word_raw, font)
            # Count decoded private-use chars
            for raw_c, dec_c in zip(word_raw, decoded):
                if 0xF000 <= ord(raw_c) <= 0xF0FF:
                    sym_counts[dec_c] += 1
            if len(sym_examples) < 20:
                sym_examples.append({"before": word_raw, "after": decoded})
            word_text = decoded
        else:
            word_text = word_raw
        out.append((x0, y0, x1, y1, word_text, block_no, line_no, word_no))
    return out, sym_counts, sym_examples


def _count_superscripts(page) -> int:
    count = 0
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            big = max(s["size"] for s in spans)
            base = max(s["origin"][1] for s in spans if s["size"] >= big - 0.5)
            for s in spans:
                raised = (
                    bool(s["flags"] & 1) or
                    (s["size"] < 0.85 * big and s["origin"][1] < base - 1.5)
                )
                if raised and s["text"].strip():
                    count += len(s["text"].strip())
    return count


# ── geometry ─────────────────────────────────────────────────────────────────

def _area(r) -> float:
    return max(0.0, r["r"] - r["l"]) * max(0.0, r["b"] - r["t"])


def _contains_center(r, cx, cy) -> bool:
    return r["l"] <= cx <= r["r"] and r["t"] <= cy <= r["b"]


# ── per-page processing ───────────────────────────────────────────────────────

def process_page(page_no, page_regions, pdf_page):
    """
    Assign text-layer words to regions; modify regions in place.
    Returns stats dict (sym_counts, sym_examples, super_count, unassigned).
    """
    page_w = pdf_page.rect.width
    page_h = pdf_page.rect.height
    page_area = page_w * page_h

    # Detect page-background picture regions (>90% page area, has words)
    raw_check = pdf_page.get_text("words")
    bg_candidates = set()
    for r in page_regions:
        if r["type"] == "picture":
            a = _area(r)
            if page_area > 0 and a / page_area > 0.90:
                # check for words inside (using raw un-decoded words is fine here)
                has_words = any(
                    r["l"] <= (w[0]+w[2])/2 <= r["r"] and
                    r["t"] <= (w[1]+w[3])/2 <= r["b"]
                    for w in raw_check
                )
                if has_words:
                    bg_candidates.add(r["region_id"])
                    r["_bg"] = True

    # Get decoded words
    all_words, sym_counts, sym_examples = _decoded_words_with_stats(pdf_page)
    super_count = _count_superscripts(pdf_page)

    # Assignable: exclude background pictures
    assignable = [r for r in page_regions if not r.get("_bg")]

    # Sort by area ascending so smallest comes first
    assignable_by_area = sorted(assignable, key=_area)

    # Assign each word to the smallest region containing its center
    word_region = {}
    unassigned = []
    for wi, w in enumerate(all_words):
        cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        best = None
        best_area = float("inf")
        for r in assignable_by_area:
            if _contains_center(r, cx, cy):
                a = _area(r)
                if a < best_area:
                    best_area = a
                    best = r
        if best is not None:
            word_region[wi] = best
        else:
            unassigned.append(w[4])

    # Group words per region
    region_words = defaultdict(list)
    for wi, r in word_region.items():
        region_words[r["region_id"]].append((all_words[wi][1], all_words[wi][0],
                                              all_words[wi][4]))
        # (y0, x0, word_text) for sorting

    # Sort each region's words: by (y0 rounded to 2pt grid, x0)
    for rid in region_words:
        region_words[rid].sort(key=lambda x: (round(x[0] / 2) * 2, x[1]))

    # Fill region fields
    for r in page_regions:
        rid = r["region_id"]
        rtype = r.get("type", "")
        words = region_words.get(rid, [])  # list of (y0, x0, word_text)

        if r.get("_bg"):
            r["type"] = "page_background"
            r["text"] = ""
            r["words_inside"] = 0
            del r["_bg"]

        elif rtype == "table":
            # Build words_inside with positions from all_words lookup
            tbl_words = []
            for wi, reg in word_region.items():
                if reg["region_id"] == rid:
                    w = all_words[wi]
                    tbl_words.append({
                        "x0": round(w[0], 2), "y0": round(w[1], 2),
                        "x1": round(w[2], 2), "y1": round(w[3], 2),
                        "text": w[4],
                    })
            tbl_words.sort(key=lambda x: (round(x["y0"]/2)*2, x["x0"]))
            r["text"] = ""
            r["words_inside"] = {"count": len(tbl_words), "words": tbl_words}

        elif rtype == "picture":
            joined = " ".join(wt for _, _, wt in words)
            r["text"] = ""
            r["picture_text"] = joined if joined else None
            r["words_inside"] = len(words)

        elif rtype in TEXT_TYPES:
            joined = " ".join(wt for _, _, wt in words)
            r["text"] = joined

        else:
            # page_header/footer already in TEXT_TYPES; anything else gets empty
            r["text"] = r.get("text", "")

    return {
        "page": page_no,
        "n_words": len(all_words),
        "n_assigned": len(word_region),
        "n_unassigned": len(unassigned),
        "unassigned_words": unassigned[:20],
        "sym_counts": dict(sym_counts),
        "sym_examples": sym_examples,
        "super_count": super_count,
        "bg_regions": list(bg_candidates),
    }


# ── output ────────────────────────────────────────────────────────────────────

_OUT_FIELDS = (
    "region_id", "page", "order", "type",
    "l", "t", "r", "b",
    "text", "words_inside", "picture_text",
    "parent_id", "caption_of", "continues_from", "source",
)


def _make_record(r):
    rec = {}
    for k in _OUT_FIELDS:
        v = r.get(k)
        # skip None / empty string for optional fields
        if k in ("parent_id", "caption_of", "continues_from") and v is None:
            continue
        if k == "picture_text" and not v:
            continue
        if k == "words_inside" and v is None:
            continue
        rec[k] = v
    return rec


# ── visual check HTML ─────────────────────────────────────────────────────────

def _page_img_b64(page_no, pdf):
    img_path = PAGES_DIR / f"page_{page_no:04d}.png"
    if img_path.exists():
        # Downsample to ~100 DPI for HTML
        from PIL import Image
        import io
        img = Image.open(img_path)
        w, h = img.size
        # original is 200 DPI; resize to 50% for HTML
        img = img.resize((w // 2, h // 2), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return base64.b64encode(buf.getvalue()).decode()
    else:
        mat = __import__("pymupdf").Matrix(100/72, 100/72)
        pix = pdf[page_no-1].get_pixmap(matrix=mat, colorspace=__import__("pymupdf").csRGB)
        return base64.b64encode(pix.tobytes("png")).decode()


def build_check_html(check_pages, page_region_map, pdf):
    rows_html = []
    for pg in check_pages:
        b64 = _page_img_b64(pg, pdf)
        regs = page_region_map.get(pg, [])
        row_items = []
        for r in regs:
            rtype = r.get("type", "")
            if rtype in TEXT_TYPES:
                txt = r.get("text") or ""
            elif rtype == "picture":
                txt = r.get("picture_text") or f"[picture, {r.get('words_inside',0)} words]"
            elif rtype == "table":
                wi = r.get("words_inside")
                n = wi["count"] if isinstance(wi, dict) else (wi or 0)
                txt = f"[table, {n} words]"
            else:
                txt = ""
            txt_disp = txt[:200].replace("&", "&amp;").replace("<", "&lt;")
            row_items.append(
                f"<tr><td>{r['order']}</td>"
                f"<td style='white-space:nowrap'>{rtype}</td>"
                f"<td style='max-width:380px;word-break:break-word'>{txt_disp}</td></tr>"
            )
        rows_html.append(f"""
<div style="page-break-inside:avoid;margin-bottom:40px">
  <h2>Page {pg}</h2>
  <div style="display:flex;gap:12px;align-items:flex-start">
    <img src="data:image/png;base64,{b64}"
         style="width:380px;flex-shrink:0;border:1px solid #ccc"/>
    <div style="overflow-y:auto;max-height:900px">
    <table border="1" cellpadding="3"
           style="font-size:11px;border-collapse:collapse">
      <tr><th>ord</th><th>type</th><th>text (≤200 chars)</th></tr>
      {"".join(row_items)}
    </table>
    </div>
  </div>
</div>""")
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<title>fill_text visual check</title>
<style>
body{{font-family:sans-serif;margin:16px;font-size:12px}}
table{{border-collapse:collapse}}
td,th{{padding:2px 5px;border:1px solid #aaa;vertical-align:top}}
</style>
</head><body>
<h1>fill_text.py visual check — {len(check_pages)} pages</h1>
{"".join(rows_html)}
</body></html>"""


# ── check: word-coverage per page ─────────────────────────────────────────────

def check_coverage(page_no, page_regions, pdf_page):
    """
    Re-run word assignment and compare raw word tokens directly (no split()).
    Returns (n_missing, n_dup, missing_examples, dup_examples).
    """
    all_words, _, _ = _decoded_words_with_stats(pdf_page)
    raw_ctr = Counter(w[4] for w in all_words)

    # Re-run assignment (same logic as process_page, but just count tokens)
    page_area = pdf_page.rect.width * pdf_page.rect.height
    assignable = [
        r for r in page_regions
        if not (r.get("type") == "page_background")
    ]
    assignable_by_area = sorted(assignable, key=_area)

    used = []
    for wi, w in enumerate(all_words):
        cx, cy = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
        best = None
        best_area = float("inf")
        for r in assignable_by_area:
            if _contains_center(r, cx, cy):
                a = _area(r)
                if a < best_area:
                    best_area = a
                    best = r
        if best is not None:
            used.append(w[4])
        # else: unassigned (not counted)

    used_ctr = Counter(used)
    missing  = raw_ctr - used_ctr
    extra    = used_ctr - raw_ctr
    return (
        sum(missing.values()),
        sum(extra.values()),
        list(missing.keys())[:10],
        list(extra.keys())[:10],
    )


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    for p in (V3_MAP, PDF_PATH):
        if not p.exists():
            sys.exit(f"Missing: {p}")

    print("Loading page_map_v3.jsonl …")
    with V3_MAP.open(encoding="utf-8") as fh:
        regions = [json.loads(line) for line in fh]
    print(f"  {len(regions)} regions")

    page_region_map = defaultdict(list)
    for r in regions:
        page_region_map[r["page"]].append(r)

    import pymupdf
    pdf = pymupdf.open(str(PDF_PATH))
    print(f"  PDF: {pdf.page_count} pages")

    all_page_stats = []
    total_sym_counts = Counter()
    total_sym_examples = []  # first 10 across all pages
    total_super = 0
    pages_with_text = set()
    bg_pages = []

    print("Processing pages …")
    for pg_idx in range(pdf.page_count):
        page_no = pg_idx + 1
        pdf_page = pdf[pg_idx]
        regs = page_region_map.get(page_no, [])

        if not pdf_page.get_text("words"):
            continue
        pages_with_text.add(page_no)

        stats = process_page(page_no, regs, pdf_page)
        all_page_stats.append(stats)
        total_sym_counts += Counter(stats["sym_counts"])
        if len(total_sym_examples) < 10:
            for ex in stats["sym_examples"]:
                if len(total_sym_examples) < 10:
                    total_sym_examples.append({"page": page_no, **ex})
        total_super += stats["super_count"]
        if stats["bg_regions"]:
            bg_pages.append(page_no)

        if page_no % 50 == 0:
            print(f"  … page {page_no}")

    print("  Done processing.")

    # ── write page_text_v1.jsonl ──────────────────────────────────────────────
    print("Writing page_text_v1.jsonl …")
    with OUT_MAP.open("w", encoding="utf-8") as fh:
        for r in regions:
            rec = _make_record(r)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"  Wrote {OUT_MAP}")

    # ── coverage check ────────────────────────────────────────────────────────
    print("Running coverage checks …")
    check_fails = []
    total_missing = 0
    total_dup = 0
    for page_no in sorted(pages_with_text):
        pdf_page = pdf[page_no - 1]
        regs = page_region_map.get(page_no, [])
        nm, nd, miss_ex, dup_ex = check_coverage(page_no, regs, pdf_page)
        total_missing += nm
        total_dup += nd
        if nm or nd:
            check_fails.append({
                "page": page_no, "missing": nm, "dup": nd,
                "missing_examples": miss_ex, "dup_examples": dup_ex,
            })
    print(f"  missing={total_missing}  dup={total_dup}  fail_pages={len(check_fails)}")

    # ── stats ─────────────────────────────────────────────────────────────────
    empty_by_type = defaultdict(int)
    words_by_type = defaultdict(int)
    n_filled = 0
    for r in regions:
        rtype = r.get("type", "")
        if rtype in TEXT_TYPES:
            t = r.get("text") or ""
            wc = len(t.split()) if t else 0
            words_by_type[rtype] += wc
            if t.strip():
                n_filled += 1
            else:
                empty_by_type[rtype] += 1

    # ── visual check HTML ─────────────────────────────────────────────────────
    all_pgs = sorted(page_region_map.keys())
    rng = random.Random(RANDOM_SEED)
    exclude = set(REQUIRED_PAGES)
    pool = [p for p in all_pgs if p not in exclude]
    random_pages = sorted(rng.sample(pool, min(N_RANDOM, len(pool))))
    check_pages  = sorted(set(REQUIRED_PAGES) | set(random_pages))

    print(f"Building HTML for pages {check_pages} …")
    page_check_map = {
        pg: sorted(page_region_map[pg], key=lambda r: r["order"])
        for pg in check_pages
    }
    html = build_check_html(check_pages, page_check_map, pdf)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"  Wrote {OUT_HTML}")

    pdf.close()

    # ── report ────────────────────────────────────────────────────────────────
    report = {
        "n_regions":          len(regions),
        "n_regions_filled":   n_filled,
        "n_pages_text_layer": len(pages_with_text),
        "background_pages":   bg_pages,
        "sym_counts":         dict(sorted(total_sym_counts.items(), key=lambda x: -x[1])[:30]),
        "sym_total":          sum(total_sym_counts.values()),
        "sym_examples":       total_sym_examples,
        "superscripts_total": total_super,
        "words_by_type":      dict(sorted(words_by_type.items(), key=lambda x: -x[1])),
        "empty_by_type":      dict(empty_by_type),
        "check": {
            "total_missing": total_missing,
            "total_dup":     total_dup,
            "n_pages_fail":  len(check_fails),
            "fail_pages":    check_fails[:30],
        },
        "visual_check_pages": check_pages,
        "required_pages":     REQUIRED_PAGES,
        "random_pages":       random_pages,
    }
    OUT_RPT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT_RPT}")

    print(f"\n=== Summary ===")
    print(f"Regions total:  {len(regions)}")
    print(f"Text filled:    {n_filled}")
    print(f"BG pages:       {bg_pages}")
    print(f"Sym decoded:    {sum(total_sym_counts.values())} total, "
          f"{len(total_sym_counts)} distinct")
    print(f"Superscripts:   {total_super} chars")
    print(f"Coverage check: missing={total_missing} dup={total_dup} "
          f"fail_pages={len(check_fails)}")
    if check_fails:
        for f in check_fails[:5]:
            print(f"  p{f['page']}: miss={f['missing']} dup={f['dup']} "
                  f"ex={f['missing_examples'][:3]}")
    print(f"Empty by type:  {dict(empty_by_type)}")
    print(f"Words by type:  {dict(list(sorted(words_by_type.items(), key=lambda x:-x[1]))[:8])}")


if __name__ == "__main__":
    main()
