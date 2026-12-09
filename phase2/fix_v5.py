#!/usr/bin/env python3
"""fix_v5.py – page_text_v4 -> page_text_v5: keep hidden_under_picture only where the text is really invisible
(hidden_paint_order == "under"); drop both hidden fields from the 'over' and 'mixed' regions. Runs the step-2 checks."""
import json, sys, pathlib
from collections import Counter, defaultdict
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fix_text as F, pymupdf
H = F.HERE
V4, V5 = H/"out"/"page_text_v4.jsonl", H/"out"/"page_text_v5.jsonl"
load = lambda p: [json.loads(l) for l in p.open(encoding="utf-8")]
v4 = load(V4); v5 = []; dropped = []; kept = []
for r in v4:
    r = dict(r)
    if r.get("hidden_under_picture"):
        if r.get("hidden_paint_order") == "under": kept.append(r)
        else:
            dropped.append((r["page"], r["region_id"], r["hidden_paint_order"]))
            del r["hidden_under_picture"]; r.pop("hidden_paint_order", None)
    v5.append(r)
with V5.open("w", encoding="utf-8") as f:
    for r in v5: f.write(json.dumps(r, ensure_ascii=False)+"\n")
print("kept:", [(r["page"], r["region_id"], r["text"]) for r in kept])
print("dropped:", len(dropped), dict(Counter(d[2] for d in dropped)))
v4i = {r["region_id"]: r for r in v4}
hid = ("hidden_under_picture", "hidden_paint_order")
other_changed = [r["region_id"] for r in v5 if any(v4i[r["region_id"]].get(k) != r.get(k) for k in set(r)|set(v4i[r["region_id"]]) if k not in hid)]
print("regions with any other field changed vs v4:", len(other_changed), "; order of lines same:", [r["region_id"] for r in v5] == [r["region_id"] for r in v4])
by_page = defaultdict(list)
for r in v5: by_page[r["page"]].append(r)
pdf = pymupdf.open(str(F.PDF)); tm = td = 0
for pg, regs in sorted(by_page.items()):
    raw = F.api_words(pdf[pg-1]); ba = sorted([r for r in regs if r.get("type") != "page_background"], key=F._area)
    used = Counter(w[4] for w in raw if F._assign(w[:4], ba)); rc = Counter(w[4] for w in raw)
    tm += sum((rc-used).values()); td += sum((used-rc).values())
mp = {r["region_id"]: r for r in map(json.loads, F.MAP3.open())}
keys = ("page","l","t","r","b","docling_ref","parent_id","caption_of","continues_from")
print("coverage missing", tm, "dup", td, "| addressing identical", all(all(r.get(k)==mp[r["region_id"]].get(k) for k in keys) for r in v5),
      "| links valid", all(r.get(k) is None or r[k] in mp for r in v5 for k in keys[6:9]))
print("counts", {k: sum(1 for r in v5 if r.get(k) is not None) for k in ("caption_of","parent_id","continues_from","docling_ref")},
      "| hidden_under_picture", sum(1 for r in v5 if r.get("hidden_under_picture")), "| hidden_paint_order", sum(1 for r in v5 if "hidden_paint_order" in r))
