#!/usr/bin/env python3
"""
fix_text.py – produce page_text_v3.jsonl from v2.

Fixes applied to the `text` field of text-type regions:
  1. Superscripts marked ^chars, subscripts _chars (rawdict span flags/size/baseline),
     applied to the existing words-API words (word boundaries and region assignment unchanged).
  2. Chars found by rawdict but covered by no words-API word are grouped into words
     and added to the region that contains them (pdftotext is not available).
  3. Annotated reading-order images for the 44 pages + auto-flagged pages.

Usage: python fix_text.py   (senv)
"""

import json, pathlib, sys, re
from collections import Counter, defaultdict

HERE = pathlib.Path(__file__).parent
V2   = HERE / "out" / "page_text_v2.jsonl"
V3   = HERE / "out" / "page_text_v3.jsonl"
MAP3 = HERE / "out" / "page_map_v3.jsonl"
PDF  = HERE.parent / "data" / "source.pdf"
RPT  = HERE / "out" / "fix_text_report.json"
ODIR = HERE / "out" / "order_check"
PAGES_DIR = HERE.parent / "pages"

TEXT_TYPES = {
    "text","section_header","list_item","caption","footnote",
    "page_header","page_footer","formula","checkbox_unselected","document_index",
}
CHECK_PAGES_SPEC = [
    3,16,31,50,56,57,93,95,96,110,114,115,157,158,175,207,
    257,277,284,287,295,296,297,322,325,335,336,337,340,341,
]

# Pages where XY-cut order was judged better than (t,l) order after looking at old/new images
XYCUT_PAGES = [158, 299, 336, 340, 353, 355]

_SYM = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖαβχδεφγηιϕκλμνοπθρστυϖωξψζ"
))
_SYM.update({
    "\x20":" ","\x22":"∀","\x24":"∃","\x27":"∋","\x2a":"∗","\x2b":"+","\x2d":"−",
    "\x3c":"<","\x3d":"=","\x3e":">","\x40":"≅","\x5e":"⊥","\x7e":"∼","\x95":"•",
    "\xa2":"′","\xa3":"≤","\xa5":"∞","\xab":"↔","\xac":"←","\xad":"↑","\xae":"→",
    "\xaf":"↓","\xb0":"°","\xb1":"±","\xb2":"″","\xb3":"≥","\xb4":"×","\xb5":"∝",
    "\xb7":"•","\xb8":"÷","\xb9":"≠","\xba":"≡","\xbb":"≈","\xbc":"…","\xd6":"√",
    "\xd7":"⋅","\xdb":"⇔","\xde":"⇒","\xdf":"⇓",
})
_WD3 = {"\x8b":"↑","\x8c":"↓","\x86":"←","\x87":"→"}

def _decode(text, font):
    if not any(0xF000<=ord(c)<=0xF0FF for c in text):
        return text
    out=[]
    for c in text:
        o=ord(c)
        if not 0xF000<=o<=0xF0FF:
            out.append(c); continue
        k=chr(o-0xF000)
        if "Symbol" in font: out.append(_SYM.get(k,"•"))
        elif "Wingdings3" in font: out.append(_WD3.get(k,"•"))
        else: out.append(" " if k==" " else "•")
    return "".join(out)


def rawdict_chars(page):
    """[(cx, cy, char, is_super, is_sub, bbox)] for every char, decoded."""
    result = []
    for b in page.get_text("rawdict", flags=0)["blocks"]:
        for ln in b.get("lines", []):
            spans = ln["spans"]
            sizes = [s["size"] for s in spans if s.get("chars")]
            if not sizes:
                continue
            big = max(sizes)
            bases = [ch["origin"][1] for s in spans if s["size"] >= big-0.5
                     for ch in s.get("chars", [])]
            base = max(bases) if bases else 0
            for s in spans:
                for ch in s.get("chars", []):
                    c = _decode(ch["c"], s["font"])
                    bb = ch["bbox"]
                    is_super = bool(s["flags"] & 1) or (
                        s["size"] < 0.85*big and ch["origin"][1] < base-1.5)
                    is_sub = (not is_super) and (
                        s["size"] < 0.85*big and ch["origin"][1] > base+1.5)
                    result.append(((bb[0]+bb[2])/2, (bb[1]+bb[3])/2, c, is_super, is_sub, bb))
    return result


def _mark(chars):
    """chars: [(c,is_s,is_sb)] -> text with ^ / _ at state changes."""
    out = ""; prev = "n"
    for c, s, sb in chars:
        st = "s" if s else ("b" if sb else "n")
        if st != prev:
            if st == "s": out += "^"
            elif st == "b": out += "_"
            prev = st
        out += c
    return out


REJECTED = []   # (word, rawdict chars) where a super/subscript char was found but the characters differ

def augment_word(bbox, text, chars):
    """Insert ^ / _ into a words-API word. Aligns on the non-whitespace chars only: the word may hold
    U+2009 / U+202F where rawdict reports a plain space, so whitespace is copied from the word itself."""
    x0,y0,x1,y1 = bbox[0]-1, bbox[1]-1, bbox[2]+1, bbox[3]+1
    inside = [c for c in chars if x0<=c[0]<=x1 and y0<=c[1]<=y1 and c[2].strip()]
    if not inside or not any(c[3] or c[4] for c in inside):
        return text
    inside.sort(key=lambda c: c[5][0])
    if "".join(c[2] for c in inside) != "".join(ch for ch in text if ch.strip()):
        REJECTED.append((text, "".join(c[2] for c in inside)))
        return text
    out = ""; prev = "n"; k = 0
    for ch in text:
        if not ch.strip():
            out += ch; continue
        c = inside[k]; k += 1
        st = "s" if c[3] else ("b" if c[4] else "n")
        if st != prev:
            if st == "s": out += "^"
            elif st == "b": out += "_"
            prev = st
        out += ch
    return out


def _area(r):
    return max(0.,r["r"]-r["l"])*max(0.,r["b"]-r["t"])

def _contains(r, cx, cy):
    return r["l"]<=cx<=r["r"] and r["t"]<=cy<=r["b"]

def _assign(bbox, by_area):
    cx,cy=(bbox[0]+bbox[2])/2,(bbox[1]+bbox[3])/2
    best=None; ba=float("inf")
    for r in by_area:
        if _contains(r,cx,cy):
            a=_area(r)
            if a<ba: ba=a; best=r
    return best


def api_words(page):
    words = page.get_text("words")
    pu = [(s["bbox"], s["font"]) for b in page.get_text("dict")["blocks"]
          for ln in b.get("lines",[]) for s in ln["spans"]
          if any(0xF000<=ord(c)<=0xF0FF for c in s["text"])]
    out = []
    for w in words:
        x0,y0,x1,y1,wt = w[:5]
        if any(0xF000<=ord(c)<=0xF0FF for c in wt):
            cx,cy=(x0+x1)/2,(y0+y1)/2
            font=next((f for bb,f in pu if bb[0]-1<=cx<=bb[2]+1 and bb[1]-1<=cy<=bb[3]+1),"Symbol")
            wt=_decode(wt,font)
        out.append((x0,y0,x1,y1,wt))
    return out


def find_missing_words(chars, orig_words):
    """Group rawdict chars covered by no words-API word into words."""
    unc = [c for c in chars if c[2].strip() and not any(
        ow[0]-1<=c[0]<=ow[2]+1 and ow[1]-1<=c[1]<=ow[3]+1 for ow in orig_words)]
    if not unc:
        return []
    unc.sort(key=lambda c: (round(c[1]/3), c[0]))
    groups=[]; cur=[]
    for c in unc:
        if cur and (abs(c[1]-cur[-1][1])>4 or c[5][0]-cur[-1][5][2]>2):
            groups.append(cur); cur=[]
        cur.append(c)
    if cur: groups.append(cur)
    res=[]
    for g in groups:
        bbs=[c[5] for c in g]
        t=_mark([(c[2],c[3],c[4]) for c in g]).strip()
        if t:
            res.append((min(b[0] for b in bbs),min(b[1] for b in bbs),
                        max(b[2] for b in bbs),max(b[3] for b in bbs),t))
    return res


def process_page(page_no, regs, pdf_page):
    by_area = sorted([r for r in regs if r.get("type")!="page_background"], key=_area)
    orig = api_words(pdf_page)
    chars = rawdict_chars(pdf_page)
    aug = [(w[0],w[1],w[2],w[3],augment_word(w[:4],w[4],chars)) for w in orig]
    extra = find_missing_words(chars, orig)

    tokens = defaultdict(list)
    for w in aug:
        r=_assign(w[:4],by_area)
        if r: tokens[r["region_id"]].append((w[1], w[0], w[4]))
    added=[]
    for w in extra:
        r=_assign(w[:4],by_area)
        if r and r.get("type") in TEXT_TYPES and w[4].strip("\ufffd"):
            tokens[r["region_id"]].append((w[1], w[0], w[4]))
            added.append({"page":page_no,"word":w[4],
                          "word_bbox":[round(v,2) for v in w[:4]],
                          "region_id":r["region_id"]})

    new_texts={}; changes=[]
    for r in regs:
        if r.get("type") not in TEXT_TYPES: continue
        rid=r["region_id"]; old=r.get("text","") or ""
        toks=sorted(tokens.get(rid,[]), key=lambda t:(round(t[0]/2)*2, t[1]))
        new=" ".join(t for _,_,t in toks)
        if new==old: continue
        new_texts[rid]=new
        old_words=set(old.split())
        for nw in new.split():
            if ("^" in nw or "_" in nw) and nw.replace("^","").replace("_","") in old_words:
                kind=("power_of_ten" if re.search(r'\^[0-9]',nw) and re.search(r'10\^',nw) else
                      "footnote_mark" if re.search(r'\^[a-zA-Z*†‡§]+$',nw) else
                      "subscript" if "_" in nw else "other")
                changes.append({"page":page_no,"region_id":rid,
                                "before":nw.replace("^","").replace("_",""),
                                "after":nw,"kind":kind})
    return new_texts, changes, added


_COL = {"text":"#4A90E2","section_header":"#E25B4A","list_item":"#7EC8A0","caption":"#F5A623",
        "footnote":"#9B59B6","table":"#E74C3C","picture":"#1ABC9C","page_header":"#95A5A6",
        "page_footer":"#BDC3C7","checkbox_unselected":"#D4AC0D","page_background":"#AAAAAA",
        "document_index":"#2ECC71","formula":"#E91E63"}

def _rgb(h):
    h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))

def order_mismatch_pages(by_page):
    bad=[]
    for pg,rs in by_page.items():
        rs=sorted(rs,key=lambda r:r["order"])
        if len(rs)<3: continue
        tl=sorted(range(len(rs)),key=lambda i:(rs[i]["t"],rs[i]["l"]))
        if sum(1 for i,j in enumerate(tl) if abs(i-j)>1)>=2: bad.append(pg)
    return sorted(bad)

def draw_order_page(page_no, regs, pdf):
    from PIL import Image, ImageDraw, ImageFont
    S=200/72
    p=PAGES_DIR/f"page_{page_no:04d}.png"
    if p.exists():
        img=Image.open(p).convert("RGB")
    else:
        import pymupdf
        pix=pdf[page_no-1].get_pixmap(matrix=pymupdf.Matrix(S,S),colorspace=pymupdf.csRGB)
        img=Image.frombytes("RGB",[pix.width,pix.height],pix.samples)
    d=ImageDraw.Draw(img,"RGBA")
    try: f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",14)
    except Exception: f=ImageFont.load_default()
    for r in sorted(regs,key=lambda x:x["order"]):
        l=max(0,int(r["l"]*S)); t=max(0,int(r["t"]*S))
        ri=min(img.width-1,int(r["r"]*S)); b=min(img.height-1,int(r["b"]*S))
        if ri<=l or b<=t: continue
        c=_rgb(_COL.get(r.get("type",""),"#888888"))
        d.rectangle([l,t,ri,b],fill=c+(25,),outline=c,width=2)
        d.text((l+2,t+1),f"{r['order']}",fill=(0,0,0,255),font=f)
    return img


def main():
    for p in (V2,PDF,MAP3):
        if not p.exists(): sys.exit(f"Missing: {p}")
    ODIR.mkdir(parents=True,exist_ok=True)
    v2=[json.loads(l) for l in V2.open(encoding="utf-8")]
    v3=[dict(r) for r in v2]
    by_id={r["region_id"]:r for r in v3}
    by_page=defaultdict(list)
    for r in v3: by_page[r["page"]].append(r)

    import pymupdf
    pdf=pymupdf.open(str(PDF))
    sup=[]; miss=[]; nchg=0
    for i in range(pdf.page_count):
        pg=i+1; regs=by_page.get(pg,[])
        if not regs or not pdf[i].get_text("words"): continue
        nt,sc,ma=process_page(pg,regs,pdf[i])
        sup+=sc; miss+=ma
        for rid,t in nt.items(): by_id[rid]["text"]=t; nchg+=1
    print(f"{nchg} regions changed, {len(sup)} super/sub, {len(miss)} missing words")

    from xycut import xy_order
    order_changes=[]
    for pg in XYCUT_PAGES:
        rs=sorted(by_page[pg],key=lambda r:r["order"])
        old=[r["region_id"] for r in rs]; new=xy_order(rs)
        for k,rid in enumerate(new): by_id[rid]["order"]=k
        order_changes.append({"page":pg,"regions":len(rs),"moved":sum(a!=b for a,b in zip(old,new))})
    v3.sort(key=lambda r:(r["page"],r["order"]))
    print("order changes:",order_changes)
    mism=order_mismatch_pages(by_page)
    check=sorted(set(CHECK_PAGES_SPEC)|set(mism))
    for pg in check:
        rs=sorted(by_page[pg],key=lambda r:r["order"])
        draw_order_page(pg,rs,pdf).save(ODIR/f"page_{pg:03d}.png")
    print(f"order images: {len(check)} pages (auto-flagged {len(mism)}) -> {ODIR}")
    pdf.close()

    with V3.open("w",encoding="utf-8") as f:
        for r in v3: f.write(json.dumps(r,ensure_ascii=False)+"\n")

    # checks: every words-API word used once; addressing fields identical to map
    pdf=pymupdf.open(str(PDF)); tmiss=tdup=0; fails=[]
    for pg,regs in sorted(by_page.items()):
        raw=api_words(pdf[pg-1])
        by_area=sorted([r for r in regs if r.get("type")!="page_background"],key=_area)
        used=Counter(w[4] for w in raw if _assign(w[:4],by_area))
        rc=Counter(w[4] for w in raw)
        m=sum((rc-used).values()); d=sum((used-rc).values())
        tmiss+=m; tdup+=d
        if m or d: fails.append({"page":pg,"missing":m,"dup":d})
    pdf.close()
    mp={r["region_id"]:r for r in map(json.loads,MAP3.open())}
    keys=("page","l","t","r","b","docling_ref","parent_id","caption_of","continues_from")
    addr_ok=all(r["region_id"] in mp and all(r.get(k)==mp[r["region_id"]].get(k) for k in keys) for r in v3)
    ids=set(mp)
    links_ok=all(r.get(k) is None or r[k] in ids for r in v3 for k in ("parent_id","caption_of","continues_from"))
    cnt={k:sum(1 for r in v3 if r.get(k) is not None) for k in ("caption_of","parent_id","continues_from","docling_ref")}
    mcnt={k:sum(1 for r in mp.values() if r.get(k) is not None) for k in cnt}
    v2i={r["region_id"]:r for r in v2}
    nontext_same=all(v2i[b["region_id"]].get(k)==b.get(k) for b in v3 for k in set(b)|set(v2i[b["region_id"]]) if k not in ("text","order"))
    orders_ok=all(sorted(r["order"] for r in rs)==list(range(len(rs))) for rs in by_page.values())
    print(f"coverage missing={tmiss} dup={tdup}; addressing identical={addr_ok}; links valid={links_ok}")
    print(f"counts v3={cnt} map={mcnt}; only text+order changed={nontext_same}; orders consecutive={orders_ok}")
    kinds=Counter(c["kind"] for c in sup)
    print("super/sub by kind:",dict(kinds))
    for m in miss: print("  added",m)

    RPT.write_text(json.dumps({
        "n_text_changed":nchg,
        "super_sub":{"total":len(sup),"by_kind":dict(kinds),"detail":sup},
        "missing_words":{"total":len(miss),"detail":miss},
        "order_check":{"pages":check,"auto_flagged":mism},
        "checks":{"missing":tmiss,"dup":tdup,"fail_pages":fails,"addressing_identical":addr_ok,
                  "links_valid":links_ok,"counts_v3":cnt,"counts_map":mcnt,"only_text_and_order_changed":nontext_same,"orders_consecutive":orders_ok},
        "order_changes":order_changes,
    },indent=1,ensure_ascii=False))

if __name__=="__main__":
    main()
