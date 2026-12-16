#!/usr/bin/env python3
"""Build the data packs that the phone keeps for offline use, one per language.

    python scripts/build_offline_pack.py            # web/offline/pack-<lang>.json + web/offline/index.json

A pack holds everything the offline search needs on the phone, in one language: every stored wording of every served
bank item (the 64 held-back items are left out), its stored answer (and the English answer), its answer group, its
section and its guideline passage (in the language and in English), plus the weak-match threshold. The phone builds
its letters-only search index from it (web/js/offline-engine.js). About 3-10 MB per language (0.7-1.6 MB compressed
in transit).

With the bank's BGE-M3 vectors on this computer (data/dense), each pack also gets web/offline/vec-<lang>.bin: one
vector per wording, in the pack's order, int8 + a scale (about 17 MB per language). With the search model on the phone
(scripts/build_phone_model.py), the phone embeds the question and matches it against these vectors.

Section flow (0.8.3): the pack carries the team's weights (FLOW) and, when the answer and passage vectors exist
(scripts/embed_offline.py --extra), web/offline/vecx-<lang>.bin: one vector per item's answer, then one per passage,
in the pack's order (about 6.5 MB per language). The phone then offers 3 sections first, then the closest stored
questions inside the picked section (web/js/offline-engine.js, sectionSearch).
"""
import hashlib, json, os, sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from service.engine import wordings  # noqa: E402
from service import phone as PH  # noqa: E402

LANGS = ("en", "km", "lo", "vi")
OUT = os.path.join(HERE, "web", "offline")


def build_pack(bank, chunks, sections, lang, groups, weak=None, skip=None, version=""):
    """bank: served items; groups: qa_id -> answer group; skip: qa_id -> wordings to leave out (tests)."""
    skip = skip or {}
    items = [r for r in bank if r["question"].get(lang)]
    used = {r["chunk_id"] for r in items}
    cl = [c for c in chunks if c["chunk_id"] in used]
    ck = {c["chunk_id"]: k for k, c in enumerate(cl)}
    out_items = []
    for r in items:
        w = wordings(r, lang, skip.get(r["qa_id"], ()))
        flagged = 1 if (lang != "en" and r.get("checks", {}).get(lang)) else 0   # translation flagged by the team
        out_items.append([r["qa_id"], r["section"], ck[r["chunk_id"]], int(groups[r["qa_id"]]), w,
                          r["answer"].get(lang) or r["answer"]["en"], r["answer"]["en"] if lang != "en" else None,
                          flagged])
    out_chunks = []
    for c in cl:
        out_chunks.append([c["chunk_id"], c["citation"].get(lang) or c["citation"]["en"], c["printed_pages"],
                           c["text"].get(lang) or c["text"]["en"], c["text"]["en"] if lang != "en" else None,
                           c["section"], 1 if c.get("numbers_verified", True) else 0])
    secs = {str(n): (s["title"].get(lang) or s["title"]["en"]) for n, s in sorted(sections.items())}
    chapters = {str(n): s.get("chapter", "") for n, s in sorted(sections.items())}
    from service.offline import FLOW, N_QUESTIONS, N_SECTIONS
    return {"v": version, "lang": lang, "weak": weak, "sections": secs, "chapters": chapters, "items": out_items,
            "chunks": out_chunks, "flow": dict(FLOW.get(lang, FLOW["en"]), sections=N_SECTIONS, questions=N_QUESTIONS),
            "format": "items: [qa_id, section, chunk, answer group, wordings, answer, English answer, translation "
                      "flagged]; chunks: [chunk_id, citation, pages, text, English text, section, numbers verified]"}


def pack_wordings(P):
    """The pack's wordings in the phone's order (item by item)."""
    return [w for it in P["items"] for w in it[4]]


def pack_vectors(P, store, encoder=None):
    """(int8, scale) for the pack's wordings, or None. Wordings without a stored vector are embedded with `encoder`
    (the phone's compressed model) when there is one."""
    ws = pack_wordings(P)
    miss = [w for w in dict.fromkeys(ws) if store is None or not store.has(w)]
    extra = {}
    if miss:
        if encoder is None:
            return None, len(miss)
        extra = dict(zip(miss, encoder(miss)))
    V = np.stack([extra[w] if w in extra else store.vec([w])[0] for w in ws]) if ws else np.zeros((0, 1024), np.float32)
    return PH.q8(V), len(miss)


def pack_extra_texts(P):
    """Answers (item order), then passages (pack order): the texts of vecx-<lang>.bin."""
    return [it[5] for it in P["items"]] + [c[3] for c in P["chunks"]]


def pack_extra_vectors(P, store, encoder=None):
    """(int8, scale) for the pack's answers and passages, or None. Texts without a stored vector are embedded with
    `encoder` (the phone's compressed model) when there is one."""
    ts = pack_extra_texts(P)
    miss = [t for t in dict.fromkeys(ts) if store is None or not store.has(t)]
    extra = {}
    if miss:
        if encoder is None:
            return None, len(miss)
        extra = dict(zip(miss, encoder(miss)))
    V = np.stack([extra[t] if t in extra else store.vec([t])[0] for t in ts])
    return PH.q8(V), len(miss)


def main():
    import pickle
    from service.offline import answer_groups
    idx = os.path.join(HERE, "data", "index_en.pkl")
    if not os.path.exists(idx):
        sys.exit("build the index first: python -m service.server")
    svc = pickle.load(open(idx, "rb"))
    bank = svc.E.bank                                   # served items (quarantined ones are not in it)
    groups = answer_groups(bank)
    thp = os.path.join(HERE, "data", "offline_thresholds.json")
    th = json.load(open(thp)) if os.path.exists(thp) else {}
    src = json.load(open(os.path.join(HERE, "data", "corpus", "source.json")))
    os.makedirs(OUT, exist_ok=True)
    index = {"langs": {}}
    from service.offline import Store, extra_store_dir, lang_store_dir
    enc = None
    for f in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if (f.startswith("vec-") or f.startswith("vecx-")) and f.endswith(".bin"):
            os.remove(os.path.join(OUT, f))
    for lang in LANGS:
        P = build_pack(bank, svc.chunks, svc.sections, lang, groups, weak=th.get(lang, {}).get("words"),
                       version=src.get("commit", ""))
        d = lang_store_dir(os.path.join(HERE, "data"), lang)
        store = Store(d) if Store.exists(d) else None
        if store is not None and enc is None and PH.encoder_available():
            enc = PH.OnnxEncoder()
        qv, nmiss = pack_vectors(P, store, enc) if store is not None else (None, 0)
        if qv is not None:
            I, sc = qv
            b = PH.vec_bytes(I, sc)
            vh = hashlib.sha1(b).hexdigest()[:12]
            open(os.path.join(OUT, f"vec-{lang}.bin"), "wb").write(b)
            P["vec"] = {"file": f"vec-{lang}.bin", "n": int(I.shape[0]), "dim": int(I.shape[1]), "v": vh, "bytes": len(b)}
            tl = th.get(lang, {})
            P["weak_model"] = tl.get("phone", tl.get("model"))
            print(f"{lang}: vectors for {I.shape[0]} wordings ({len(b) / 1e6:.1f} MB)"
                  + (f", {nmiss} embedded now with the phone's model" if nmiss else ""))
        if qv is not None:
            xd = extra_store_dir(os.path.join(HERE, "data"), lang)
            xstore = Store(xd) if Store.exists(xd) else None
            xv, xmiss = pack_extra_vectors(P, xstore, enc) if xstore is not None else (None, 0)
            if xv is not None:
                I, sc = xv
                b = PH.vec_bytes(I, sc)
                vh = hashlib.sha1(b).hexdigest()[:12]
                open(os.path.join(OUT, f"vecx-{lang}.bin"), "wb").write(b)
                P["vecx"] = {"file": f"vecx-{lang}.bin", "n_items": len(P["items"]), "n_chunks": len(P["chunks"]),
                             "dim": int(I.shape[1]), "v": vh, "bytes": len(b)}
                print(f"{lang}: answer + passage vectors ({len(b) / 1e6:.1f} MB)"
                      + (f", {xmiss} embedded now with the phone's model" if xmiss else ""))
            else:
                print(f"{lang}: no answer/passage vectors (scripts/embed_offline.py --extra): sections from wordings only")
        elif store is None:
            print(f"{lang}: no BGE-M3 vectors on this computer (scripts/embed_offline.py): letters-only pack")
        else:
            print(f"{lang}: {nmiss} wordings have no vector and the phone model is not here: letters-only pack")
        s = json.dumps(P, ensure_ascii=False, separators=(",", ":"))
        h = hashlib.sha1(s.encode("utf-8")).hexdigest()[:12]
        P["v"] = h
        s = json.dumps(P, ensure_ascii=False, separators=(",", ":"))
        open(os.path.join(OUT, f"pack-{lang}.json"), "w", encoding="utf-8").write(s)
        index["langs"][lang] = {"file": f"pack-{lang}.json", "v": h, "bytes": len(s.encode("utf-8")) +
                                (P["vec"]["bytes"] if P.get("vec") else 0) + (P["vecx"]["bytes"] if P.get("vecx") else 0),
                                "items": len(P["items"]), "chunks": len(P["chunks"]), "vectors": bool(P.get("vec"))}
        print(f"{lang}: {len(P['items'])} items, {len(P['chunks'])} passages, {len(s.encode('utf-8')) / 1e6:.1f} MB, v {h}")
    index["corpus"] = src
    json.dump(index, open(os.path.join(OUT, "index.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
