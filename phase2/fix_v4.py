#!/usr/bin/env python3
"""
fix_v4.py – page_text_v3.jsonl -> page_text_v4.jsonl.

1. Re-run the (fixed) superscript rule of fix_text.py on every page (from v2 words) and apply the
   resulting text to v3; list every new change; confirm nothing else in `text` changed.
2. Mark hidden_under_picture: true on text regions fully inside a raster image (fill-image in the
   PDF draw log) that are not children (parent_id) of a picture region. Paint order recorded in the report.
3. Re-run the step-2 checks.
Usage: python fix_v4.py   (senv)
"""
import json, pathlib, re, sys
from collections import Counter, defaultdict
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fix_text as F
import pymupdf

HERE = F.HERE
V2, V3, MAP3, PDF = F.V2, F.V3, F.MAP3, F.PDF
V4  = HERE / "out" / "page_text_v4.jsonl"
RPT = HERE / "out" / "fix_v4_report.json"
KNOWN = {3186, 3185}   # p158 "6- Treatment adj" + "ustment": found in a manual check, children of a Docling picture
TOL = 2.0   # pt, Docling boxes overhang the image by up to ~1.2 pt (p158)

def _strip(s):
    return None if s is None else s.replace("^", "").replace("_", "")

def load(p): return [json.loads(l) for l in p.open(encoding="utf-8")]

def main():
    v2, v3 = load(V2), load(V3)
    v2_by = defaultdict(list)
    for r in v2: v2_by[r["page"]].append(r)
    v3_by_id = {r["region_id"]: r for r in v3}
    v4 = [dict(r) for r in v3]
    v4_by_id = {r["region_id"]: r for r in v4}
    by_page = defaultdict(list)
    for r in v4: by_page[r["page"]].append(r)

    pdf = pymupdf.open(str(PDF))

    # ---- 1. superscript rule on the whole document
    F.REJECTED.clear()
    new_changes = []; other_text_changes = []
    for i in range(pdf.page_count):
        pg = i + 1; regs = v2_by.get(pg, [])
        if not regs or not pdf[i].get_text("words"): continue
        new_texts, _, _ = F.process_page(pg, regs, pdf[i])
        for rid, t in new_texts.items():
            old3 = v3_by_id[rid]["text"]
            if t == old3: continue
            ow, nw = old3.split(" "), t.split(" ")
            if len(ow) != len(nw) or any(a != b and a.replace("^","").replace("_","") != b.replace("^","").replace("_","") for a, b in zip(ow, nw)) \
               or any(a != b and ("^" in a or "_" in a) for a, b in zip(ow, nw)):
                # a change that is not a pure marker insertion on a word that had none
                other_text_changes.append({"page": pg, "region_id": rid, "v3": old3[:100], "new": t[:100]})
                continue
            for a, b in zip(ow, nw):
                if a != b:
                    new_changes.append({"page": pg, "region_id": rid, "before": a, "after": b})
            v4_by_id[rid]["text"] = t
    print(f"new superscript changes: {len(new_changes)}; text changes that are NOT pure marker insertions: {len(other_text_changes)}")
    for c in new_changes: print("  ", c["page"], repr(c["before"]), "->", repr(c["after"]))
    print("rejected augmentations (marker found, base text differs):", len(F.REJECTED), F.REJECTED[:10])

    # ---- 2. hidden text under raster images
    hidden = []
    for pg, regs in by_page.items():
        page = pdf[pg - 1]
        log = page.get_bboxlog()
        imgs = [(k, b) for k, (t, b) in enumerate(log) if t == "fill-image"]
        if not imgs: continue
        texts = [(k, b) for k, (t, b) in enumerate(log) if t == "fill-text"]
        rid_type = {r["region_id"]: r["type"] for r in regs}
        for r in regs:
            if r["type"] not in F.TEXT_TYPES or not (r.get("text") or "").strip(): continue
            known = r["region_id"] in KNOWN
            if rid_type.get(r.get("parent_id")) == "picture" and not known: continue
            cov = [(k, b) for k, b in imgs
                   if b[0]-TOL <= r["l"] and b[1]-TOL <= r["t"] and b[2]+TOL >= r["r"] and b[3]+TOL >= r["b"]]
            if known and not cov:
                cov = [(k, b) for k, b in imgs if b[0] < r["r"] and b[2] > r["l"] and b[1] < r["b"] and b[3] > r["t"]]
            if not cov: continue
            ops = [k for k, b in texts
                   if r["l"]-1 <= (b[0]+b[2])/2 <= r["r"]+1 and r["t"]-1 <= (b[1]+b[3])/2 <= r["b"]+1]
            ik = min(k for k, _ in cov)
            if not ops: paint = "no text op"
            elif max(ops) < ik: paint = "painted before image (under)"
            elif min(ops) > max(k for k, _ in cov): paint = "painted after image (on top)"
            else: paint = "mixed"
            hidden.append({"page": pg, "region_id": r["region_id"], "type": r["type"],
                           "text": r["text"][:80], "image_bbox": [round(v, 1) for v in cov[0][1]], "paint": paint, "named_case": known})
            v4_by_id[r["region_id"]]["hidden_under_picture"] = True
            v4_by_id[r["region_id"]]["hidden_paint_order"] = {"painted before image (under)": "under", "painted after image (on top)": "over"}.get(paint, paint)
    print(f"hidden_under_picture: {len(hidden)} regions on {len({h['page'] for h in hidden})} pages; paint: {dict(Counter(h['paint'] for h in hidden))}")
    for h in hidden: print("  ", h["page"], h["region_id"], h["type"], repr(h["text"]), h["paint"])

    # ---- write
    with V4.open("w", encoding="utf-8") as f:
        for r in v4: f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # ---- 3. checks (v4)
    tmiss = tdup = 0; fails = []
    for pg, regs in sorted(by_page.items()):
        raw = F.api_words(pdf[pg - 1])
        by_area = sorted([r for r in regs if r.get("type") != "page_background"], key=F._area)
        used = Counter(w[4] for w in raw if F._assign(w[:4], by_area))
        rc = Counter(w[4] for w in raw)
        m = sum((rc - used).values()); d = sum((used - rc).values()); tmiss += m; tdup += d
        if m or d: fails.append(pg)
    mp = {r["region_id"]: r for r in map(json.loads, MAP3.open())}
    keys = ("page", "l", "t", "r", "b", "docling_ref", "parent_id", "caption_of", "continues_from")
    addr_ok = all(r["region_id"] in mp and all(r.get(k) == mp[r["region_id"]].get(k) for k in keys) for r in v4)
    links_ok = all(r.get(k) is None or r[k] in mp for r in v4 for k in ("parent_id", "caption_of", "continues_from"))
    cnt = {k: sum(1 for r in v4 if r.get(k) is not None) for k in ("caption_of", "parent_id", "continues_from", "docling_ref")}
    # only text (new markers) and the new hidden flag differ from v3
    only = all(all(v3_by_id[r["region_id"]].get(k) == r.get(k) for k in set(r) | set(v3_by_id[r["region_id"]]) if k not in ("text", "hidden_under_picture", "hidden_paint_order")) for r in v4)
    text_diff_only_markers = all(_strip(r.get("text")) == _strip(v3_by_id[r["region_id"]].get("text")) for r in v4)
    n_text_diff = sum(1 for r in v4 if r["text"] != v3_by_id[r["region_id"]]["text"])
    print(f"coverage missing={tmiss} dup={tdup} fail_pages={fails}; addressing identical={addr_ok}; links valid={links_ok}")
    print(f"counts={cnt}; only text+hidden flag differ from v3={only}; text diffs vs v3: {n_text_diff} regions, markers only={text_diff_only_markers}")

    RPT.write_text(json.dumps({
        "new_superscript_changes": new_changes, "non_marker_text_changes": other_text_changes,
        "rejected_augmentations": F.REJECTED, "hidden_under_picture": hidden,
        "checks": {"missing": tmiss, "dup": tdup, "fail_pages": fails, "addressing_identical": addr_ok,
                   "links_valid": links_ok, "counts": cnt, "only_text_and_hidden_flag_differ": only,
                   "text_diffs_vs_v3": n_text_diff, "text_diffs_markers_only": text_diff_only_markers}},
        indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
