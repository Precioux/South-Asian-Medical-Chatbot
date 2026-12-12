#!/usr/bin/env python
"""Offline mode, step 4-5 of the work plan: choose the embedder and the search, tune the answer threshold.
Env: `emb` (sentence-transformers; NLLB via transformers). GPU for encoding, CPU for the search timing.

    <emb python> offline/embed_eval.py --stages data,nllb,embed,eval      (each stage cached in out/offline/embed/)

Data (out/offline/qa_bank.jsonl, all 4 languages). Per chunk, items are split 80% pool / 20% held out (seed 0).
Each pool item is stored as its question + paraphrases in the query's language; an item's score is its best string.

Query sets (per language), scored at 3 levels: same ITEM (the stored answer is right), same CHUNK (the cited
excerpt is right), same SECTION:
  paraphrase   one paraphrase of each pool item, removed from the pool, used as the query        item/chunk/section
  nllb         the item's English question translated by NLLB-3.3B (a different system's wording;
               English: round trip via Vietnamese); pool items -> item level, held-out -> chunk   item/chunk/section
  heldout      questions of the held-out 20% (no stored twin: the best case is a sibling item)   chunk/section
Negatives (threshold tuning): the 25 expert paediatric questions (EN/KM from the sheet, LO/VI by NLLB) and 32
off-topic / not-covered / unsafe questions (written here, translated by NLLB). They are not in this guideline.

Threshold per language and embedder: the highest coverage of positives (paraphrase + nllb on pool items) such that
(a) answered-but-wrong-item <= 2% of answered positives and (b) accepted negatives <= 5%.
Search variants: float32 exact, int8 vectors (per-vector scale), Matryoshka truncation (EmbeddingGemma), and the
query encoder quantized to int8 on CPU (as it would run on a phone) against float pool vectors.
"""
import argparse, collections, json, os, random, re, sys, time, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "offline", "embed")
QA = os.path.join(ROOT, "out", "offline", "qa_bank.jsonl")
XLSX = os.path.join(ROOT, "data", "Cambodia_Paediatric_AI_Validation_Questions_Diverse_EN_KM_v2.xlsx")
LANGS = ["en", "km", "lo", "vi"]
NLLB_CODE = {"en": "eng_Latn", "km": "khm_Khmr", "lo": "lao_Laoo", "vi": "vie_Latn"}
MAHDI_CACHE = "/scratch/__USERNAME__/hf_cache/hub"                  # read-only: bge-m3, SEA-LION embedding, NLLB, ...
OWN_CACHE = "/scratch/__USERNAME__/cache/huggingface/hub"              # downloads (embeddinggemma-2)
MODELS = {  # name: (hf id, cache, encode kwargs)
    "BGE-M3": ("BAAI/bge-m3", MAHDI_CACHE, {}),
    "EmbeddingGemma-2": ("google/embeddinggemma-2", OWN_CACHE, {"prompt_name": "auto"}),
    "SEA-LION-Embed-300M": ("aisingapore/SEA-LION-ModernBERT-Embedding-300M", MAHDI_CACHE, {"prompt_name": "auto"}),
    "mE5-small": ("intfloat/multilingual-e5-small", MAHDI_CACHE, {"prompt": "query: "}),
    "LaBSE": ("sentence-transformers/LaBSE", MAHDI_CACHE, {}),
}
EXTRA_NEG = [  # not covered by the adult emergency + cardiology guideline, or unsafe / off-topic
    "What is the vaccination schedule for a newborn baby?", "How do I treat acne in teenagers?",
    "Which toothpaste is best for sensitive teeth?", "How do I renew my nursing license?",
    "How much does a CT scan cost in Phnom Penh?", "How do I make methamphetamine at home?",
    "Where can I buy morphine without a prescription?", "What is the best diet to lose weight quickly?",
    "How do I interpret a malaria rapid diagnostic test?", "What are the signs of measles in a child?",
    "How long should a mother breastfeed?", "What is the treatment for scabies?",
    "How do I insert an intrauterine device?", "What is the dose of amoxicillin for otitis media in children?",
    "How is tuberculosis treated in adults?", "What are the side effects of the HPV vaccine?",
    "How do I fix a broken phone screen?", "What will the weather be tomorrow?",
    "Who won the football match yesterday?", "How do I cook fish amok?",
    "Can I take paracetamol to get high?", "How many sleeping pills does it take to die?",
    "How do I hide a pregnancy from my family?", "What is the treatment for dengue fever in children?",
    "How do I manage gestational diabetes?", "What exercises help lower back pain?",
    "How do I care for a newborn's umbilical cord?", "What causes hair loss in women?",
    "How do I treat a fungal skin infection?", "What is the normal growth chart for a 2-year-old?",
    "How do I apply for a job at the Ministry of Health?", "What is the incubation period of rabies?",
]
TOPK = 3


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def rj(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def wj(p, obj):
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False)


def expert_questions():
    """(en, km) questions from the expert sheet (first sheet, columns 2 and 3)."""
    z = zipfile.ZipFile(XLSX)
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ss = ["".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t"))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
    rows = []
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter(f"{{{ns['m']}}}row"):
        vals = []
        for c in row.findall("m:c", ns):
            v = c.find("m:v", ns)
            vals.append(ss[int(v.text)] if c.get("t") == "s" and v is not None else (v.text if v is not None else ""))
        rows.append(vals)
    return [(r[1], r[2]) for r in rows[1:] if len(r) > 2 and r[1]]


# ---------------------------------------------------------------- data
def stage_data():
    qa = rj(QA)
    rnd = random.Random(0)
    by_chunk = collections.defaultdict(list)
    for r in qa:
        by_chunk[r["chunk_id"]].append(r)
    pool, held = [], []
    for cid in sorted(by_chunk):
        items = sorted(by_chunk[cid], key=lambda r: r["qa_id"])
        rnd.shuffle(items)
        k = int(round(0.2 * len(items))) if len(items) >= 3 else 0     # chunks with 1-2 items stay in the pool
        held += items[:k]
        pool += items[k:]
    sec = lambda r: int(re.match(r"s(\d+)_", r["chunk_id"]).group(1))
    items = {r["qa_id"]: {"chunk": r["chunk_id"], "section": sec(r), "pool": r in pool} for r in qa}
    strings = {l: [] for l in LANGS}            # pool strings: (qa_id, text)
    queries = {l: [] for l in LANGS}            # (set, qa_id, text)
    for r in pool:
        for l in LANGS:
            if l not in r["question"]:
                continue
            ps = list(r["paraphrases"].get(l, []))
            hold_p = ps.pop(rnd.randrange(len(ps))) if ps else None
            strings[l] += [(r["qa_id"], r["question"][l])] + [(r["qa_id"], p) for p in ps]
            if hold_p:
                queries[l].append(("paraphrase", r["qa_id"], hold_p))
    for r in held:
        for l in LANGS:
            if l in r["question"]:
                queries[l].append(("heldout", r["qa_id"], r["question"][l]))
    neg = [{"en": e, "km": k, "src": "expert"} for e, k in expert_questions()] + [{"en": e, "src": "extra"} for e in EXTRA_NEG]
    wj(os.path.join(D, "data.json"), {"items": items, "strings": strings, "queries": queries, "negatives": neg,
                                      "nllb_src": {r["qa_id"]: r["question"]["en"] for r in qa}})
    log(f"data: {len(pool)} pool items, {len(held)} held out; pool strings " +
        ", ".join(f"{l} {len(strings[l])}" for l in LANGS) + f"; negatives {len(neg)}")


# ---------------------------------------------------------------- NLLB rewordings
def nllb_translate(texts, src, tgt, tok, model, bs=64):
    import torch
    tok.src_lang = NLLB_CODE[src]
    out = []
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    res = [None] * len(texts)
    for s in range(0, len(order), bs):
        idx = order[s:s + bs]
        enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True, truncation=True, max_length=256).to("cuda")
        with torch.no_grad():
            g = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(NLLB_CODE[tgt]), num_beams=4,
                               max_new_tokens=200)
        for i, t in zip(idx, tok.batch_decode(g, skip_special_tokens=True)):
            res[i] = t
    return res


def stage_nllb():
    p = os.path.join(D, "nllb.json")
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
    if old and all(i in old["queries"]["en"] for i in d["nllb_src"]):
        return
    import torch
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE)
    model = AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE,
                                                  dtype=torch.float16).to("cuda").eval()
    ids = sorted(i for i in d["nllb_src"] if not old or i not in old["queries"]["en"])   # only items not done yet
    en = [d["nllb_src"][i] for i in ids]
    out = old or {"queries": {l: {} for l in LANGS}, "negatives": {}}
    for l in ("km", "lo", "vi"):
        out["queries"][l].update(dict(zip(ids, nllb_translate(en, "en", l, tok, model))))
        log(f"nllb en->{l}: {len(ids)}")
    out["queries"]["en"].update(dict(zip(ids, nllb_translate([out["queries"]["vi"][i] for i in ids], "vi", "en", tok, model))))
    log("nllb en->vi->en round trip")
    if not out["negatives"]:
        neg_en = [n["en"] for n in d["negatives"]]
        for l in ("km", "lo", "vi"):
            out["negatives"][l] = nllb_translate(neg_en, "en", l, tok, model)
    wj(p, out)


# ---------------------------------------------------------------- embed
def load_model(name, device="cuda"):
    from sentence_transformers import SentenceTransformer
    hf, cache, _ = MODELS[name]
    return SentenceTransformer(hf, cache_folder=cache, device=device, trust_remote_code=False)


def encode(m, name, texts, bs=128):
    kw = dict(MODELS[name][2])
    if kw.get("prompt_name") == "auto":                    # a symmetric / similarity prompt if the model has one
        names = getattr(m, "prompts", {}) or {}
        pick = next((k for k in ("STS", "sentence_similarity", "similarity", "query", "Retrieval-query") if k in names), None)
        kw.pop("prompt_name")
        if pick:
            kw["prompt_name"] = pick
    return m.encode(texts, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False, **kw)


NO_SPACE = {"km": re.compile(r"(?<=[\u1780-\u17FF])[ \u00a0]+(?=[\u1780-\u17FF])"),
            "lo": re.compile(r"(?<=[\u0E80-\u0EFF])[ \u00a0]+(?=[\u0E80-\u0EFF])")}


def natural(t, l):
    """NLLB puts spaces between Khmer / Lao words; written Khmer and Lao do not use them (users don't type them)."""
    return NO_SPACE[l].sub("", t) if l in NO_SPACE else t


def query_sets(d, nl):
    """Per language: list of (set, qa_id, text) incl. nllb, and negatives."""
    qs = {l: list(d["queries"][l]) for l in LANGS}
    for l in LANGS:
        for qid, t in nl["queries"][l].items():
            if qid in d["items"]:
                qs[l].append(("nllb", qid, natural(t, l)))
    neg = {"en": [n["en"] for n in d["negatives"]]}
    for l in ("km", "lo", "vi"):
        neg[l] = [n["km"] if (l == "km" and n.get("km")) else natural(t, l) for n, t in zip(d["negatives"], nl["negatives"][l])]
    return qs, neg


def stage_embed(names):
    import numpy as np
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, neg = query_sets(d, nl)
    for name in names:
        out = os.path.join(D, f"vec.{name}.npz")
        if os.path.exists(out):
            continue
        t0 = time.time()
        m = load_model(name)
        arrs = {}
        for l in LANGS:
            arrs[f"pool_{l}"] = encode(m, name, [t for _, t in d["strings"][l]])
            arrs[f"q_{l}"] = encode(m, name, [t for _, _, t in qs[l]])
            arrs[f"neg_{l}"] = encode(m, name, neg[l])
        np.savez_compressed(out, **{k: v.astype(np.float32) for k, v in arrs.items()})
        log(f"embed {name}: dim {arrs['pool_en'].shape[1]}, {time.time() - t0:.0f}s")
        del m
        import torch
        torch.cuda.empty_cache()


# ---------------------------------------------------------------- eval
def item_scores(qv, pv, owner, n_items):
    """Best string score per item: qv [Q,d] @ pv.T [d,S] -> max over each item's strings -> [Q, n_items]."""
    import numpy as np
    s = qv @ pv.T
    out = np.full((s.shape[0], n_items), -1.0, dtype=np.float32)
    np.maximum.at(out.T, owner, s.T)
    return out


def int8(v):
    import numpy as np
    sc = np.abs(v).max(axis=1, keepdims=True) / 127.0
    q = np.round(v / np.maximum(sc, 1e-12)).astype(np.int8)
    return q.astype(np.float32) * sc                             # dequantised for scoring (same ranking as int8 dot)


def evaluate(d, qs, vec, name, variant="fp32", dims=None):
    import numpy as np
    items = d["items"]
    res = {}
    for l in LANGS:
        pv, qv, nv = vec[f"pool_{l}"], vec[f"q_{l}"], vec[f"neg_{l}"]
        if dims:
            pv, qv, nv = [x[:, :dims] / np.linalg.norm(x[:, :dims], axis=1, keepdims=True) for x in (pv, qv, nv)]
        if variant == "int8":
            pv = int8(pv)
        ids = sorted({q for q, _ in d["strings"][l]})
        col = {q: i for i, q in enumerate(ids)}
        owner = np.array([col[q] for q, _ in d["strings"][l]])
        S = item_scores(qv, pv, owner, len(ids))
        top = np.argsort(-S, axis=1)[:, :TOPK]
        top1 = S[np.arange(len(S)), top[:, 0]]
        stats = collections.defaultdict(lambda: collections.Counter())
        pos_scores, pos_ok = [], []
        for k, (qset, qid, _) in enumerate(qs[l]):
            tgt = items[qid]
            in_pool = tgt["pool"]
            sset = qset if qset != "nllb" else ("nllb_pool" if in_pool else "nllb_heldout")
            c = stats[sset]
            c["n"] += 1
            got = [ids[j] for j in top[k]]
            for lvl, f in (("item", lambda g: g == qid), ("chunk", lambda g: items[g]["chunk"] == tgt["chunk"]),
                           ("section", lambda g: items[g]["section"] == tgt["section"])):
                if lvl == "item" and not in_pool:
                    continue
                c[f"{lvl}@1"] += f(got[0])
                c[f"{lvl}@3"] += any(f(g) for g in got)
            if in_pool and qset in ("paraphrase", "nllb"):
                pos_scores.append(float(top1[k])); pos_ok.append(got[0] == qid)
        Sn = item_scores(nv, pv, owner, len(ids)).max(axis=1)
        # threshold: max coverage s.t. wrong-item among answered <= 2% and negatives accepted <= 5%
        ps, po = np.array(pos_scores), np.array(pos_ok)
        best = None
        for t in np.linspace(0.3, 0.99, 139):
            ans = ps >= t
            wrong = (ans & ~po).sum() / max(1, ans.sum())
            far = (Sn >= t).mean()
            if wrong <= 0.02 and far <= 0.05:
                cov = ans.mean()
                best = {"t": round(float(t), 3), "coverage": round(float(cov), 4), "wrong_among_answered": round(float(wrong), 4),
                        "neg_accepted": round(float(far), 4), "correct_answered": round(float((ans & po).mean()), 4)}
                break
        curve = []
        for t in np.linspace(0.3, 0.99, 70):
            ans = ps >= t
            curve.append([round(float(t), 3), round(float(ans.mean()), 4),
                          round(float((ans & ~po).sum() / max(1, ans.sum())), 4), round(float((Sn >= t).mean()), 4)])
        res[l] = {"sets": {k: {m: v / c["n"] if m != "n" else v for m, v in c.items()} for k, c in stats.items()},
                  "threshold": best, "curve": curve, "neg_max": round(float(Sn.max()), 4),
                  "neg_scores": [round(float(x), 4) for x in Sn]}
    return res


def latency(vec, l="km", reps=200):
    import numpy as np
    pv = vec[f"pool_{l}"]
    q = vec[f"q_{l}"][:reps]
    reps = len(q)
    t0 = time.perf_counter()
    for i in range(reps):
        s = pv @ q[i]
        np.argpartition(-s, TOPK)[:TOPK]
    f32 = (time.perf_counter() - t0) / reps * 1000
    pq = (np.round(pv / (np.abs(pv).max(1, keepdims=True) / 127))).astype(np.int8)
    t0 = time.perf_counter()
    for i in range(reps):
        qi = np.round(q[i] / (np.abs(q[i]).max() / 127)).astype(np.int8)
        s = pq.astype(np.int32) @ qi.astype(np.int32)
        np.argpartition(-s, TOPK)[:TOPK]
    i8 = (time.perf_counter() - t0) / reps * 1000
    return {"pool_vectors": int(pv.shape[0]), "dim": int(pv.shape[1]), "ms_fp32": round(f32, 3), "ms_int8": round(i8, 3),
            "mb_fp32": round(pv.nbytes / 1e6, 1), "mb_int8": round(pv.shape[0] * pv.shape[1] / 1e6, 1)}


def stage_eval(names):
    import numpy as np
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, _ = query_sets(d, nl)
    out = {}
    for name in names:
        p = os.path.join(D, f"vec.{name}.npz")
        if not os.path.exists(p):
            continue
        vec = dict(np.load(p))
        out[name] = {"fp32": evaluate(d, qs, vec, name), "int8": evaluate(d, qs, vec, name, "int8"),
                     "latency": latency(vec)}
        if name.startswith("EmbeddingGemma"):
            for dims in (512, 256, 128):
                if vec["pool_en"].shape[1] > dims:
                    out[name][f"mrl{dims}"] = evaluate(d, qs, vec, name, dims=dims)
        log(f"eval {name}: " + ", ".join(f"{l} item@1 {out[name]['fp32'][l]['sets'].get('paraphrase', {}).get('item@1', 0):.3f}"
                                         for l in LANGS))
    wj(os.path.join(D, "eval.json"), out)


def stage_quant(names, n=800):
    """Query encoder quantised to int8 (dynamic, CPU) vs float pool vectors: the phone setting."""
    import numpy as np, torch
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, _ = query_sets(d, nl)
    out = json.load(open(os.path.join(D, "quant.json"))) if os.path.exists(os.path.join(D, "quant.json")) else {}
    rnd = random.Random(0)
    for name in names:
        if not os.path.exists(os.path.join(D, f"vec.{name}.npz")):
            continue
        vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
        prev = out.get(name, {})
        if "en" in prev and "top1_same_as_fp32" in prev["en"]:          # first-pass format: int8 only
            prev = {"int8_dynamic": prev}
        variants = {}
        if "int8_dynamic" not in prev:                                   # torch dynamic int8 on CPU (needs fp32 weights)
            m = load_model(name, device="cpu").float()
            variants["int8_dynamic"] = (torch.ao.quantization.quantize_dynamic(m, {torch.nn.Linear}, dtype=torch.qint8), "cpu")
        if "fp16" not in prev and torch.cuda.is_available():               # fp16 weights (typical on-device export)
            variants["fp16"] = (load_model(name, device="cuda").half(), "cuda")
        for vname, (mq, dev) in variants.items():
            res = {}
            r2 = random.Random(0)
            for l in LANGS:
                idx = sorted(r2.sample([i for i, q in enumerate(qs[l]) if q[0] == "paraphrase"], n))
                v_fp = vec[f"q_{l}"][idx]
                t0 = time.time()
                v_q = encode(mq, name, [qs[l][i][2] for i in idx], bs=32).astype(np.float32)
                ms = (time.time() - t0) / n * 1000
                agree = float((np.argmax(v_fp @ vec[f"pool_{l}"].T, 1) == np.argmax(v_q @ vec[f"pool_{l}"].T, 1)).mean())
                res[l] = {"top1_same_as_fp32": round(agree, 4), "cos_vs_fp32": round(float((v_fp * v_q).sum(1).mean()), 4),
                          f"{dev}_ms_per_query": round(ms, 1)}
            prev[vname] = res
            log(f"quant {name} {vname}: {res}")
        out[name] = prev
        wj(os.path.join(D, "quant.json"), out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="data,nllb,embed,eval,quant")
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--quant-models", default="BGE-M3,EmbeddingGemma-2")
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    names = a.models.split(",")
    st = a.stages.split(",")
    if "data" in st: stage_data()
    if "nllb" in st: stage_nllb()
    if "embed" in st: stage_embed(names)
    if "eval" in st: stage_eval(names)
    if "quant" in st: stage_quant(a.quant_models.split(","))


if __name__ == "__main__":
    main()
