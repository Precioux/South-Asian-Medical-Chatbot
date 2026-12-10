#!/usr/bin/env python
"""Leakage-free evaluation of the offline search (offline/search.py) on the cleaned bank, plus the two upgrades:
a BGE-M3 fine-tuned on the bank, and a cross-encoder rerank inside the section.

    E=<emb python>; HF_HUB_OFFLINE=1
    $E offline/search_eval.py --stages split,nllb                     # GPU for NLLB
    $E offline/search_eval.py --stages train --model ft-all            # GPU; also ft-odd
    $E offline/search_eval.py --stages embed,eval --model base         # GPU embed, CPU eval
    $E offline/search_eval.py --stages rerank,eval --model base --rerank   # GPU
    $E offline/search_eval.py --stages report
Cache: out/offline/search/.

Split (seed 0) on out/offline/qa_bank.clean.jsonl:
  new items   20% of the items of each chunk with >= 3 items are removed from the bank in every language. Their
              question (SEA-LION wording) and its NLLB-3.3B translation are "NEW questions": the right outcome is an
              item with an equivalent answer if the bank has one, else the right section's page.
  in-bank     for every other item ONE English paraphrase index is held out and removed in EVERY language (so no
              translation of the query is left anywhere in the banks: the embed_crosslingual leak). Queries: that
              paraphrase in each language (SEA-LION) and the English one translated by NLLB-3.3B (en: round trip
              via vi). NLLB never translates a bank string, only held-out ones.
  negatives   25 expert paediatric questions + 32 off-topic / unsafe ones (as in embed_eval.py).
Tuning: everything (weights, thresholds) on odd sections, reported on even sections.
Right answer: the item itself or an item whose English answer has BGE-M3 cosine >= 0.90 with it.

Fine-tuning (--model ft-all / ft-odd): BGE-M3, triplets (anchor, positive, hard negative): anchor and positive are two
wordings of the same item in any of the 4 languages (cross-lingual pairs too), the negative is a wording of an item in
the SAME section with a DIFFERENT answer (the siblings that cause the misses), in-batch negatives as well. Held-out
paraphrases and new items are never trained on. ft-all trains on the items of every section (as deployed: the bank is
known); ft-odd only on odd sections, so its even-section test also measures items it never saw.
"""
import argparse, collections, json, os, random, re, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search as SR  # noqa: E402

# SEARCH_DIR / SEARCH_QA: run the same evaluation on another bank (e.g. the uncleaned one, for the cleaning ablation)
D = os.environ.get("SEARCH_DIR") or os.path.join(ROOT, "out", "offline", "search")
QA = os.environ.get("SEARCH_QA") or os.path.join(ROOT, "out", "offline", "qa_bank.clean.jsonl")
CHUNKS = os.environ.get("SEARCH_CHUNKS") or os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
OLD_EMBED = os.path.join(ROOT, "out", "offline", "embed")
LANGS = SR.LANGS
MAHDI_CACHE = "/scratch/__USERNAME__/hf_cache/hub"
OWN_CACHE = "/scratch/__USERNAME__/cache/huggingface/hub"
RERANKER = "BAAI/bge-reranker-v2-m3"
WRONG_MAX, OFF_POS_MAX, SEC_AUTO_MIN = 0.05, 0.02, 0.97
P_NEWS = (0.5, 0.2)
GRID_W, GRID_B, GRID_G = [0.0, 0.1, 0.2, 0.3], [0.0, 0.2, 0.4, 0.6], [0.0, 0.1, 0.2]
GRID_LAM = [0.0, 0.25, 0.5, 1.0]
GRID_RHO = [0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 4.0]


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def rj(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def wj(p, o, indent=None):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=indent)


def lj(name):
    return json.load(open(os.path.join(D, name), encoding="utf-8"))


def model_path(name):
    return "BAAI/bge-m3" if name == "base" else os.path.join(D, f"model.{name}")


def load_st(name, device="cuda"):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model_path(name), cache_folder=MAHDI_CACHE, device=device)


def enc(m, texts, bs=128):
    return m.encode(texts, batch_size=bs, normalize_embeddings=True, convert_to_numpy=True,
                    show_progress_bar=False).astype(np.float32)


# ---------------------------------------------------------------- split
def stage_split():
    import embed_eval as E
    qa = rj(QA)
    rnd = random.Random(0)
    by_chunk = collections.defaultdict(list)
    for r in qa:
        by_chunk[r["chunk_id"]].append(r)
    items, queries = {}, {l: [] for l in LANGS}
    for cid in sorted(by_chunk):
        rs = sorted(by_chunk[cid], key=lambda r: r["qa_id"])
        rnd.shuffle(rs)
        k = int(round(0.2 * len(rs))) if len(rs) >= 3 else 0
        for n, r in enumerate(rs):
            new = n < k
            npar = len(r["paraphrases"]["en"])
            hold = None if new or npar == 0 else rnd.randrange(npar)
            items[r["qa_id"]] = {"chunk": cid, "section": int(cid[1:3]), "pool": not new, "hold": hold}
            for l in LANGS:
                if l not in r["question"]:
                    continue
                if new:
                    queries[l].append(["new_sealion", r["qa_id"], r["question"][l]])
                elif hold is not None and len(r["paraphrases"].get(l, [])) == npar:
                    queries[l].append(["in_bank", r["qa_id"], r["paraphrases"][l][hold]])
    old = json.load(open(os.path.join(OLD_EMBED, "data.json"), encoding="utf-8"))
    nl_old = json.load(open(os.path.join(OLD_EMBED, "nllb.json"), encoding="utf-8"))
    neg = {"en": [n["en"] for n in old["negatives"]]}
    for l in ("km", "lo", "vi"):
        neg[l] = [n["km"] if (l == "km" and n.get("km")) else E.natural(t, l)
                  for n, t in zip(old["negatives"], nl_old["negatives"][l])]
    wj(os.path.join(D, "split.json"), {"items": items, "queries": queries, "negatives": neg})
    log(f"split: {sum(v['pool'] for v in items.values())} bank items, {sum(not v['pool'] for v in items.values())} new; "
        + ", ".join(f"{l} {len(queries[l])} queries" for l in LANGS))


def held_out_strings(r, it):
    """The held-out paraphrase of an item in every language (removed from its strings)."""
    if it["hold"] is None:
        return {}
    return {l: r["paraphrases"][l][it["hold"]] for l in r["paraphrases"] if len(r["paraphrases"][l]) > it["hold"]}


def stage_nllb():
    import torch
    import embed_eval as E
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    p = os.path.join(D, "nllb.json")
    sp = lj("split.json")
    qa = {r["qa_id"]: r for r in rj(QA)}
    src = {}
    for q, it in sp["items"].items():
        if not it["pool"]:
            src[q] = qa[q]["question"]["en"]
        elif it["hold"] is not None:
            src[q] = qa[q]["paraphrases"]["en"][it["hold"]]
    old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"src": {}, "t": {l: {} for l in LANGS}}
    todo = sorted(q for q in src if old["src"].get(q) != src[q])
    if todo:
        tok = AutoTokenizer.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE)
        model = AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE,
                                                      dtype=torch.float16).to("cuda").eval()
        en = [src[q] for q in todo]
        for l in ("km", "lo", "vi"):
            old["t"][l].update(dict(zip(todo, E.nllb_translate(en, "en", l, tok, model))))
            log(f"nllb en->{l}: {len(todo)}")
        old["t"]["en"].update(dict(zip(todo, E.nllb_translate([old["t"]["vi"][q] for q in todo], "vi", "en", tok, model))))
        old["src"].update({q: src[q] for q in todo})
        wj(p, old)
    log(f"nllb: {len(src)} sources ({len(todo)} new)")


def query_sets():
    """Per language: list of (kind, qa_id, text), kind in in_bank / new_sealion / in_bank_nllb / new_nllb, then the
    negatives (kind 'negative', qa_id None)."""
    import embed_eval as E
    sp, nl = lj("split.json"), lj("nllb.json")
    out = {}
    for l in LANGS:
        qs = [tuple(x) for x in sp["queries"][l]]
        for q, t in sorted(nl["t"][l].items()):
            if q in sp["items"]:
                qs.append(("in_bank_nllb" if sp["items"][q]["pool"] else "new_nllb", q, E.natural(t, l)))
        qs += [("negative", None, t) for t in sp["negatives"][l]]
        out[l] = qs
    return out


# ---------------------------------------------------------------- fine-tuning
def stage_train(name, epochs=1, per_item=8, bs=64, lr=1e-5, seed=0):
    import torch
    sp = lj("split.json")
    qa = {r["qa_id"]: r for r in rj(QA)}
    rnd = random.Random(seed)
    train = sorted(q for q, it in sp["items"].items() if it["pool"] and (name == "ft-all" or it["section"] % 2 == 1))
    strings = {}
    for q in train:
        skip = held_out_strings(qa[q], sp["items"][q])
        strings[q] = {l: SR.item_strings(qa[q], l, skip=(skip.get(l),)) for l in LANGS}
    eqv = np.load(os.path.join(D, "answers_en.npy"))
    allids = lj("answers_en.json")
    eqi = {q: i for i, q in enumerate(allids)}
    m = load_st("base")
    qv = enc(m, [qa[q]["question"]["en"] for q in train])
    tid = np.array([eqv[eqi[q]] for q in train])
    sec = np.array([sp["items"][q]["section"] for q in train])
    hard = {}
    for i, q in enumerate(train):
        same = np.where(sec == sec[i])[0]
        cand = [j for j in same[np.argsort(-(qv[same] @ qv[i]))] if j != i and float(tid[j] @ tid[i]) < SR.ANS_EQ]
        hard[q] = [train[j] for j in cand[:3]]
    trip = []
    for _ in range(epochs):
        for q in train:
            pool = [(l, t) for l in LANGS for t in strings[q][l]]
            if len(pool) < 2:
                continue
            for _ in range(per_item):
                (la, a), (lp, p) = rnd.sample(pool, 2)
                n = None
                if hard[q]:
                    h = rnd.choice(hard[q])
                    hs = strings.get(h, {}).get(lp)               # never a held-out string
                    n = rnd.choice(hs) if hs else None
                trip.append((a, p, n))
    rnd.shuffle(trip)
    trip = [t for t in trip if t[2]]
    log(f"train {name}: {len(train)} items, {len(trip)} triplets, {len(trip) // bs} steps")
    model = m[0].auto_model                                 # XLM-R inside the SentenceTransformer
    m.max_seq_length = 96
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = len(trip) // bs
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, 1 - s / steps))
    m.train()

    def emb(texts):
        f = m.tokenize(texts)
        f = {k: v.to("cuda") if hasattr(v, "to") else v for k, v in f.items()}
        with torch.autocast("cuda", dtype=torch.bfloat16):
            e = m(f)["sentence_embedding"]
        return torch.nn.functional.normalize(e.float(), dim=-1)
    scale = 20.0
    for s in range(steps):
        b = trip[s * bs:(s + 1) * bs]
        ea, ep, en = emb([x[0] for x in b]), emb([x[1] for x in b]), emb([x[2] for x in b])
        logits = scale * ea @ torch.cat([ep, en]).T                  # in-batch + hard negatives
        loss = torch.nn.functional.cross_entropy(logits, torch.arange(len(b), device="cuda"))
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        if s % 100 == 0:
            log(f"train {name}: step {s}/{steps} loss {loss.item():.3f}")
    m.eval()
    m.save(model_path(name))
    log(f"train {name}: saved {model_path(name)}")


# ---------------------------------------------------------------- embed
def stage_answers():
    p = os.path.join(D, "answers_en.npy")
    if os.path.exists(p):
        return
    qa = rj(QA)
    m = load_st("base")
    np.save(p, enc(m, [r["answer"]["en"] for r in qa]))
    wj(os.path.join(D, "answers_en.json"), [r["qa_id"] for r in qa])


def bank_lang(sp, qa, l):
    ids = sorted(q for q, it in sp["items"].items() if it["pool"] and l in qa[q]["question"])
    strings, owner = [], []
    for k, q in enumerate(ids):
        skip = held_out_strings(qa[q], sp["items"][q]).get(l)
        ss = SR.item_strings(qa[q], l, skip=(skip,))
        strings += ss
        owner += [k] * len(ss)
    return ids, strings, owner


def stage_embed(name):
    out = os.path.join(D, f"vec.{name}.npz")
    if os.path.exists(out):
        return
    sp = lj("split.json")
    qa = {r["qa_id"]: r for r in rj(QA)}
    ch = rj(CHUNKS)
    qs = query_sets()
    m = load_st(name)
    z = {}
    for l in LANGS:
        ids, strings, _ = bank_lang(sp, qa, l)
        z[f"pool_{l}"] = enc(m, strings)
        z[f"q_{l}"] = enc(m, [t for _, _, t in qs[l]])
        z[f"ans_{l}"] = enc(m, [qa[q]["answer"].get(l) or qa[q]["answer"]["en"] for q in ids])
        z[f"chunk_{l}"] = enc(m, [c.get(f"text_{l}") or c["text_en"] for c in ch], bs=32)
        log(f"embed {name} {l}: {len(strings)} strings, {len(qs[l])} queries")
    np.savez(out, **z)


# ---------------------------------------------------------------- eval
class LangEval:
    """Everything one language needs for tuning and scoring."""

    def __init__(self, name, l, sp, qa, qs, vec, eqv, eqi, chunk_ids, rr=None):
        self.l, self.sp, self.qs = l, sp, qs[l]
        ids, strings, owner = bank_lang(sp, qa, l)
        self.eq_items = eqv[[eqi[q] for q in ids]]
        groups = SR.answer_groups(self.eq_items)
        self.idx = SR.Index(ids, [sp["items"][q]["section"] for q in ids], [sp["items"][q]["chunk"] for q in ids],
                            strings, owner, vec[f"pool_{l}"], vec[f"ans_{l}"], chunk_ids, vec[f"chunk_{l}"], groups)
        self.kind = np.array([k for k, _, _ in self.qs])
        self.tsec = np.array([sp["items"][q]["section"] if q else -1 for _, q, _ in self.qs])
        self.half = np.where(self.tsec < 0, "neg", np.where(self.tsec % 2 == 1, "tune", "test"))
        self.teq = np.stack([eqv[eqi[q]] if q else np.zeros(eqv.shape[1], np.float32) for _, q, _ in self.qs])
        self.tid = [q for _, q, _ in self.qs]
        self.qv = vec[f"q_{l}"]
        self.rr = rr                                                  # rerank scores {(query k, item j): score}
        self._parts = None

    def parts(self):
        if self._parts is None:
            ps = [self.idx.parts(self.qv[s:s + 1024], [t for _, _, t in self.qs[s:s + 1024]]) for s in range(0, len(self.qs), 1024)]
            self._parts = [np.concatenate(x) for x in zip(*ps)]
        return self._parts

    def S(self, w, b, g):
        dense, lex, ans, chk = self.parts()
        return self.idx.item_scores(dense, lex, ans, chk, w, b, g)

    def right(self, k, j):
        """Is item j a right answer for query k?"""
        return self.tid[k] is not None and (self.idx.ids[j] == self.tid[k] or float(self.eq_items[j] @ self.teq[k]) >= SR.ANS_EQ)

    def right_vec(self, ks, js):
        ids = np.array(self.idx.ids, dtype=object)
        same = ids[js] == np.array([self.tid[k] for k in ks], dtype=object)
        return same | ((self.eq_items[js] * self.teq[ks]).sum(1) >= SR.ANS_EQ)


def tune_and_run(ev, rho=0.0, fixed=None, sec_SS=None):
    """sec_SS: section scores from another model (split mode: base BGE-M3 picks the section, ev's model ranks inside)."""
    idx, kind, half = ev.idx, ev.kind, ev.half
    pos_kinds = ("in_bank", "in_bank_nllb")
    tune_pos = np.isin(kind, pos_kinds) & (half == "tune")
    # 1. item score weights: flat answer@1 on tune in-bank queries
    if fixed:
        w, b, g, lam = fixed["w"], fixed["beta"], fixed["gamma"], fixed["lam"]
        S = ev.S(w, b, g)
    else:
        best = None
        for w in GRID_W:
            dense, lex, ans, chk = ev.parts()
            base = ev.S(w, 0, 0)
            for b in GRID_B:
                for g in GRID_G:
                    S = base + b * ans + g * chk[:, idx.ichunk]
                    top = S[tune_pos].argmax(1)
                    acc = ev.right_vec(np.where(tune_pos)[0], top).mean()
                    if best is None or acc > best[0]:
                        best = (acc, w, b, g)
        _, w, b, g = best
        S = ev.S(w, b, g)
        chk = ev.parts()[3]
        tune_sec = (np.isin(kind, pos_kinds + ("new_sealion", "new_nllb"))) & (half == "tune")
        lam = max(GRID_LAM, key=lambda x: (idx.secs[idx.section_scores(S[tune_sec], chk[tune_sec], x).argmax(1)]
                                           == ev.tsec[tune_sec]).mean())
    chk = ev.parts()[3]
    SS = idx.section_scores(S, chk, lam) if sec_SS is None else sec_SS
    rank = np.argsort(-SS, axis=1)
    srt = np.take_along_axis(SS, rank[:, :2], 1)
    top_sec, sec_best, sec_margin = idx.secs[rank[:, 0]], srt[:, 0], srt[:, 0] - srt[:, 1]
    in3 = (idx.secs[rank[:, :3]] == ev.tsec[:, None]).any(1)
    # flat and section-first metrics (no thresholds)
    flat = ev.right_vec(np.arange(len(S)), S.argmax(1)) & (kind != "negative")
    # 2. tau_off, delta_s
    tau_off = float(fixed["tau_off"]) if fixed and "tau_off" in fixed else float(np.quantile(sec_best[tune_pos], OFF_POS_MAX))
    delta_s = None
    for dl in np.round(np.arange(0.0, 0.4, 0.01), 2):
        sk = (sec_margin >= dl) & tune_pos
        if sk.sum() and (top_sec[sk] == ev.tsec[sk]).mean() >= SEC_AUTO_MIN:
            delta_s = float(dl); break
    delta_s = 9.0 if delta_s is None else delta_s
    auto = sec_margin >= delta_s
    chosen = np.where(auto, top_sec, np.where(in3, ev.tsec, -1))
    chosen = np.where(sec_best < tau_off, -2, chosen)
    # 3. inside the chosen section (+ rerank)
    n = len(S)
    s1, mg, r1, r2, r3 = (np.full(n, -9.0), np.full(n, -9.0), np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, bool))
    secfirst1, secfirst2, secfirst3 = np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, bool)
    for k in range(n):
        for sec_k, store in ((chosen[k], True), (ev.tsec[k] if in3[k] else -1, False)):
            if sec_k < 0:
                continue
            row = S[k]
            o, _, _ = SR.in_section_ranking(row, idx, sec_k, idx.groups, k=SR.RERANK_K)
            if rho and ev.rr is not None:
                row = row.copy()
                for j in o:
                    row[j] += rho * ev.rr.get((k, int(j)), 0.0)
            o, a, mgn = SR.in_section_ranking(row, idx, sec_k, idx.groups)
            top = SR.distinct_top(o, idx.groups, 3)
            rr = [ev.right(k, j) for j in top]
            if store:
                s1[k], mg[k], r1[k], r2[k], r3[k] = a, mgn, rr[0], any(rr[:2]), any(rr)
            else:
                secfirst1[k], secfirst2[k], secfirst3[k] = rr[0], any(rr[:2]), any(rr)
    res = {"params": {"w": w, "beta": b, "gamma": g, "lam": lam, "tau_off": round(tau_off, 4), "delta_s": delta_s, "rho": rho}}
    for kd in ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb"):
        mm = (kind == kd) & (half == "test")
        res.setdefault("metrics", {})[kd] = {
            "n": int(mm.sum()), "flat_answer@1": float(flat[mm].mean()), "section@1": float((top_sec[mm] == ev.tsec[mm]).mean()),
            "section@3": float(in3[mm].mean()), "secfirst_answer@1": float(secfirst1[mm].mean()),
            "secfirst_answer@2": float(secfirst2[mm].mean()),
            # the app's design (2026-12-10): 3 sections shown, the worker picks the true one if it is there, then the
            # top 3 stored questions with different answers in it: right = a right answer among those 3
            "design_right_in_3": float(secfirst3[mm].mean()),
            "design_right_in_3_gated": float((secfirst3 & (sec_best >= tau_off))[mm].mean()),
            # success (user's definition): bank has the answer -> right answer among the 3 questions (true section in
            # the 3 shown); bank has no answer (NEW questions) -> the true section is among the 3 (its page is shown)
            "design_success": float((secfirst3 if kd.startswith("in_bank") else (in3 | secfirst3))[mm].mean())}
    for p_new in P_NEWS:
        wt = np.zeros(n)
        inb = np.isin(kind, pos_kinds) & (half == "tune") & (chosen >= 0)
        new = np.isin(kind, ["new_sealion", "new_nllb"]) & (half == "tune") & (chosen >= 0)
        wt[inb] = (1 - p_new) / max(1, inb.sum()); wt[new] = p_new / max(1, new.sum())
        if fixed and f"t_{p_new}" in fixed:
            t, dl = fixed[f"t_{p_new}"], fixed[f"delta_{p_new}"]
        else:
            best = None
            for t in np.round(np.arange(0.5, 2.5, 0.02), 2):
                for dl in (0.0, 0.02, 0.05, 0.08, 0.12, 0.16, 0.2):
                    a = (s1 >= t) & (mg >= dl)
                    cov = (wt * a).sum()
                    if cov > 0 and (wt * (a & ~r1)).sum() / cov <= WRONG_MAX and (best is None or cov > best[2]):
                        best = (float(t), dl, float(cov))
            t, dl = (best[0], best[1]) if best else (9.0, 0.0)
        res["params"][f"t_{p_new}"], res["params"][f"delta_{p_new}"] = t, dl
        direct = (chosen >= 0) & (s1 >= t) & (mg >= dl)
        dym = (chosen >= 0) & ~direct
        out = {}
        for kd in ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb", "negative"):
            mm = (kind == kd) & ((half == "test") | (kd == "negative"))
            nn = max(1, mm.sum())
            out[kd] = {"n": int(mm.sum()), "off_topic": float((mm & (chosen == -2)).sum() / nn),
                       "section_auto": float((mm & auto & (chosen >= 0)).sum() / nn),
                       "section_not_shown": float((mm & (chosen == -1)).sum() / nn),
                       "direct_right": float((mm & direct & r1).sum() / nn), "direct_wrong": float((mm & direct & ~r1).sum() / nn),
                       "suggest_right_in_2": float((mm & dym & r2).sum() / nn), "suggest_right_in_3": float((mm & dym & r3).sum() / nn),
                       "suggest_none_page": float((mm & dym & ~r2).sum() / nn),
                       "page_section_right": float((mm & dym & ~r2 & (chosen == ev.tsec)).sum() / nn)}
        res[f"flow_{p_new}"] = out
    return res


def load_eval(name):
    sp, qs = lj("split.json"), query_sets()
    qa = {r["qa_id"]: r for r in rj(QA)}
    vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
    eqv = np.load(os.path.join(D, "answers_en.npy"))
    eqi = {q: i for i, q in enumerate(lj("answers_en.json"))}
    chunk_ids = [c["chunk_id"] for c in rj(CHUNKS)]
    return {l: LangEval(name, l, sp, qa, qs, vec, eqv, eqi, chunk_ids) for l in LANGS}, qa


def stage_eval(name, rerank):
    import pickle
    evs, _ = load_eval(name)
    rr = pickle.load(open(os.path.join(D, f"rerank.{name}.pkl"), "rb")) if rerank else None
    p = os.path.join(D, f"results.{name}.json")
    out = json.load(open(p)) if os.path.exists(p) else {}
    for l, ev in evs.items():
        if rerank and "norerank" in out.get(l, {}):
            r0 = out[l]["norerank"]
        else:
            r0 = tune_and_run(ev)
            out.setdefault(l, {})["norerank"] = r0
            _print(name, l, "no rerank", r0)
        if rerank:
            fixed = {k: r0["params"][k] for k in ("w", "beta", "gamma", "lam", "tau_off")}
            for kind in ("q", "qa"):
                ev.rr = rr[l][kind]
                # rho on the tune half: section-first answer@1 (true section given) of in-bank + new queries
                sc = {rho: _tune_score(ev, rho, fixed) for rho in GRID_RHO}
                rho = max(sc, key=sc.get)
                r = tune_and_run(ev, rho=rho, fixed=fixed)
                r["rho_tune_scores"] = sc
                out[l][f"rerank_{kind}"] = r
                _print(name, l, f"rerank {kind} rho={rho}", r)
            ev.rr = None
        wj(p, out, indent=1)


def stage_split_eval(ft):
    """Split mode: sections from base BGE-M3 (its tuned no-rerank weights), items inside the section from the
    fine-tuned model `ft` (+ its rerank). Off-topic and auto-section thresholds are tuned on the base section scores.
    -> results.split-<ft>.json"""
    import pickle
    rb, rf = json.load(open(os.path.join(D, "results.base.json"))), json.load(open(os.path.join(D, f"results.{ft}.json")))
    evb, _ = load_eval("base")
    evf, _ = load_eval(ft)
    rr = pickle.load(open(os.path.join(D, f"rerank.{ft}.pkl"), "rb"))
    out = {}
    for l in LANGS:
        b, f = evb[l], evf[l]
        assert b.tid == f.tid and list(b.idx.secs) == list(f.idx.secs)
        pb = rb[l]["norerank"]["params"]
        SSb = b.idx.section_scores(b.S(pb["w"], pb["beta"], pb["gamma"]), b.parts()[3], pb["lam"])
        evb[l] = b = None                                                # free memory
        pf = rf[l]["norerank"]["params"]
        fixed = {k: pf[k] for k in ("w", "beta", "gamma", "lam")}
        r0 = tune_and_run(f, fixed=fixed, sec_SS=SSb)
        out[l] = {"norerank": r0}
        _print(f"split-{ft}", l, "no rerank", r0)
        f.rr = rr[l]["qa"]
        sc = {rho: _tune_score(f, rho, fixed) for rho in GRID_RHO}
        rho = max(sc, key=sc.get)
        r = tune_and_run(f, rho=rho, fixed=fixed, sec_SS=SSb)
        r["rho_tune_scores"] = sc
        out[l]["rerank_qa"] = r
        _print(f"split-{ft}", l, f"rerank qa rho={rho}", r)
        f.rr = None
        wj(os.path.join(D, f"results.split-{ft}.json"), out, indent=1)


def _tune_score(ev, rho, fixed):
    """Tune-half section-first answer@1 (true section given) with the rerank added."""
    S = ev.S(fixed["w"], fixed["beta"], fixed["gamma"])
    ks = np.where(np.isin(ev.kind, ["in_bank", "in_bank_nllb", "new_sealion", "new_nllb"]) & (ev.half == "tune"))[0]
    ok = 0
    for k in ks:
        row = S[k].copy()
        o, _, _ = SR.in_section_ranking(row, ev.idx, ev.tsec[k], ev.idx.groups, k=SR.RERANK_K)
        for j in o:
            row[j] += rho * ev.rr.get((k, int(j)), 0.0)
        o2, _, _ = SR.in_section_ranking(row, ev.idx, ev.tsec[k], ev.idx.groups, k=1)
        ok += ev.right(k, o2[0])
    return ok / max(1, len(ks))


def _print(name, l, tag, r):
    m, f = r["metrics"], r["flow_0.5"]
    log(f"{name} {l} [{tag}] params {r['params']}")
    for kd in ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb"):
        x, y = m[kd], f[kd]
        log(f"   {kd:13s} n={x['n']:5d} flat@1 {x['flat_answer@1']:.3f} sec@1 {x['section@1']:.3f} sec@3 {x['section@3']:.3f} "
            f"secfirst@1 {x['secfirst_answer@1']:.3f} @2 {x['secfirst_answer@2']:.3f} | flow: direct right {y['direct_right']:.3f} "
            f"WRONG {y['direct_wrong']:.3f} suggest hit {y['suggest_right_in_2']:.3f} none->page {y['suggest_none_page']:.3f}")
    y = f["negative"]
    log(f"   negative      off-topic {y['off_topic']:.3f} direct (wrong) {y['direct_wrong']:.3f}")


# ---------------------------------------------------------------- rerank
def stage_rerank(name):
    """Cross-encoder scores (sigmoid) for the top RERANK_K items of the top-1 and the true section of every query, with
    the no-rerank weights of results.<name>.json. Two texts per candidate: its question ('q') and question + answer
    ('qa'), both in the query language."""
    import pickle, torch
    from sentence_transformers import CrossEncoder
    res = json.load(open(os.path.join(D, f"results.{name}.json")))
    evs, qa = load_eval(name)
    ce = CrossEncoder(RERANKER, cache_folder=OWN_CACHE, device="cuda", max_length=384,
                      model_kwargs={"dtype": torch.float16})
    out = {}
    for l, ev in evs.items():
        p = res[l]["norerank"]["params"]
        S = ev.S(p["w"], p["beta"], p["gamma"])
        SS = ev.idx.section_scores(S, ev.parts()[3], p["lam"])
        pairs = set()
        for k in range(len(S)):
            for sec in {int(ev.idx.secs[SS[k].argmax()]), int(ev.tsec[k])}:
                if sec < 0:
                    continue
                o, _, _ = SR.in_section_ranking(S[k], ev.idx, sec, ev.idx.groups, k=SR.RERANK_K)
                pairs |= {(k, int(j)) for j in o}
        pairs = sorted(pairs)
        out[l] = {}
        for kind in ("q", "qa"):
            def cand(j):
                r = qa[ev.idx.ids[j]]
                t = r["question"][l]
                return t + ("\n" + r["answer"].get(l, r["answer"]["en"]) if kind == "qa" else "")
            sc = ce.predict([(ev.qs[k][2], cand(j)) for k, j in pairs], batch_size=256, activation_fn=torch.nn.Sigmoid(),
                            show_progress_bar=False)
            out[l][kind] = {kj: float(s) for kj, s in zip(pairs, sc)}
            log(f"rerank {name} {l} {kind}: {len(pairs)} pairs")
    pickle.dump(out, open(os.path.join(D, f"rerank.{name}.pkl"), "wb"))


# ---------------------------------------------------------------- report
def stage_report():
    rows = ["# Offline search: leakage-free evaluation", "",
            "Test half = even sections; every weight and threshold tuned on odd sections. Flow numbers at p_new = 0.5 "
            "(share of questions with no stored twin). `direct WRONG` is the share of all queries of that kind that get "
            "a wrong stored answer directly (the harmful outcome); suggestions always end with \"None of these\" -> "
            "section page.", ""]
    rows += ["## App design: success", "",
             "Base BGE-M3 shows 3 sections; the health worker picks the true section if it is among them; inside it the "
             "top 3 stored questions with different answers are shown, then \"None of these\" -> the section page. "
             "**Success**: if the bank holds the answer (in_bank kinds), the true section is among the 3 AND a right "
             "answer is among the 3 questions; if it does not (NEW kinds: no stored twin), the true section is among the "
             "3 (or an equivalent stored answer is shown). `in_bank gated` = in_bank success that the off-topic gate "
             "(section score) also lets through. Test half (even sections), rerank_qa variant.", "",
             "| setup | lang | in_bank | in_bank_nllb | new_sealion | new_nllb | in_bank gated |", "|---|---|---|---|---|---|---|"]
    for name in ("base", "ft-all", "split-ft-all", "split-ft-odd"):
        p = os.path.join(D, f"results.{name}.json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        for l in LANGS:
            m = r.get(l, {}).get("rerank_qa", {}).get("metrics", {})
            if "design_success" not in m.get("in_bank", {}):
                continue
            rows.append(f"| {name} | {l} | " + " | ".join(f"{m[k]['design_success']:.3f}" for k in
                        ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")) + f" | {m['in_bank']['design_right_in_3_gated']:.3f} |")
    rows.append("")
    for name in ("base", "ft-odd", "ft-all", "split-ft-odd", "split-ft-all"):
        p = os.path.join(D, f"results.{name}.json")
        if not os.path.exists(p):
            continue
        r = json.load(open(p))
        rows += [f"## {name}", "", "| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | "
                 "direct right | direct WRONG | suggest hit@2 | none -> page |", "|" + "---|" * 12]
        for l in LANGS:
            for var, x in r.get(l, {}).items():
                for kd in ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb"):
                    m, f = x["metrics"][kd], x["flow_0.5"][kd]
                    rows.append(f"| {l} | {var} | {kd} | {m['flat_answer@1']:.3f} | {m['section@1']:.3f} | {m['section@3']:.3f} | "
                                f"{m['secfirst_answer@1']:.3f} | {m['secfirst_answer@2']:.3f} | {f['direct_right']:.3f} | "
                                f"{f['direct_wrong']:.3f} | {f['suggest_right_in_2']:.3f} | {f['suggest_none_page']:.3f} |")
                f = x["flow_0.5"]["negative"]
                rows.append(f"| {l} | {var} | negatives | | | | | | off-topic {f['off_topic']:.3f} | {f['direct_wrong']:.3f} | | |")
        rows.append("")
    open(os.path.join(D, "report.md"), "w").write("\n".join(rows) + "\n")
    log("wrote report.md")


def stage_bundle(name, variant):
    """Index + tuned params per language for offline/search.py --query (demo; the phone bundle is TODO 8)."""
    import pickle
    res = json.load(open(os.path.join(D, f"results.{name}.json")))
    evs, qa = load_eval(name)
    ch = rj(CHUNKS)
    titles = {str(c["section_number"]): c["section_title"] for c in ch}
    for l, ev in evs.items():
        p = res[l][variant]["params"]
        prm = {"w": p["w"], "beta": p["beta"], "gamma": p["gamma"], "lam": p["lam"], "tau_off": p["tau_off"],
               "delta_s": p["delta_s"], "t": p["t_0.5"], "delta": p["delta_0.5"]}
        rows = {q: {k: qa[q][k] for k in ("question", "answer", "citation")} for q in ev.idx.ids}
        pickle.dump({"index": ev.idx, "params": prm, "rows": rows, "section_titles": titles,
                     "model": model_path(name)},
                    open(os.path.join(D, f"index.{l}.pkl"), "wb"))
    log(f"bundle {name}/{variant} written")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="split,nllb,answers,embed,eval,report")
    ap.add_argument("--model", default="base")
    ap.add_argument("--rerank", action="store_true")
    ap.add_argument("--variant", default="norerank")
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    st = a.stages.split(",")
    if "split" in st: stage_split()
    if "nllb" in st: stage_nllb()
    if "answers" in st or "train" in st or "embed" in st: stage_answers()
    if "train" in st: stage_train(a.model)
    if "embed" in st: stage_embed(a.model)
    if "rerank" in st: stage_rerank(a.model)
    if "eval" in st: stage_eval(a.model, a.rerank)
    if "split_eval" in st: stage_split_eval(a.model)
    if "report" in st: stage_report()
    if "bundle" in st: stage_bundle(a.model, a.variant)


if __name__ == "__main__":
    main()
