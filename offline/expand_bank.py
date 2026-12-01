#!/usr/bin/env python
"""Grow the Q&A bank with SEA-LION in batches of ~1,000 checked items; every batch sees the pool updated by the ones
before it.  out/offline/qa_bank.clean.jsonl (+ accepted batches) -> out/offline/qa_bank.expanded.jsonl

    <medbot python> offline/expand_bank.py --quant fp8 --target 10000        # resumable (out/offline/expand/)
    <medbot python> offline/expand_bank.py --report                          # no model: rebuild pool + report
    (internal) <emb python> offline/expand_bank.py --embed-check IN OUT      # BGE-M3 step, called by the driver

One batch (out/offline/expand/bNN/, each step cached):
  pick       chunks that already have bank items, fewest pool items per 100 tokens first, not exhausted (a chunk is
             exhausted after 2 batches in which it gave no accepted item). Number of chunks = 1,000 / yield per
             chunk of the previous batch.
  gen        the generate_qa.py prompt + the pool's questions for this chunk and its neighbours ("ask only NEW
             things"). Same drops: evidence not in the chunk, answer number not in the chunk, markdown, answers
             about "the excerpt", the leaked prompt example; + clean_bank.py meta questions.
  judge      generate_qa.py judge: supported = yes, self-contained, useful; rejected paraphrases removed.
  embed      BGE-M3 (emb env, subprocess while vLLM keeps the GPU): duplicate = question cos >= 0.95 to any pool
             string (question / paraphrase / alt) whose item's answer cos >= 0.90, or to an earlier item of the
             batch -> dropped. Confusable = question cos >= 0.92 to an item with a different answer (cos < 0.90).
  rewrite    confusable items: clean_bank.py rewrite (qualifier) + pick check + number-leak + no-op checks; an item
             that cannot be told apart from its look-alikes is dropped (it would not be added to the pool).
  consistency yes/no questions: audit.py check; inconsistent -> dropped.
  translate  km/lo/vi, generate_qa.py prompt and checks (numbers, units, negation, drugs, script), sampling retries,
             plain-text fallback, digits/units normalised and checked again. Any language failing -> dropped.
  meaning    audit.py meaning check (bilingual reviewer) on question, paraphrases and answer, every language.
             "major" (or unreadable) on the question or answer -> 4 sampled re-translations, the first that passes
             all checks and has no major error is used; otherwise the item is dropped. A paraphrase with a major
             error is removed from that language only.
  accept     -> accepted.jsonl; the pool file is rewritten before the next batch.
"""
import argparse, collections, hashlib, json, math, os, random, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = os.environ.get("EXPAND_DIR") or os.path.join(ROOT, "out", "offline", "expand")    # EXPAND_DIR: test runs
BASE = os.path.join(ROOT, "out", "offline", "qa_bank.clean.jsonl")
POOL = os.path.join(D, "pool.jsonl") if os.environ.get("EXPAND_DIR") else os.path.join(ROOT, "out", "offline", "qa_bank.expanded.jsonl")
CHUNKS = os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
TR_LANGS = ["km", "lo", "vi"]
Q_DUP, ANS_EQ, Q_CONF, MAX_PARTNERS = 0.95, 0.90, 0.92, 5
PER_BATCH, N_ASK, YIELD0, MAX_LISTED = int(os.environ.get("EXPAND_PER_BATCH", 1000)), 5, 2.0, 90

EXPAND_NOTE = """

The question bank already has questions about this excerpt and the text around it; they are listed after the \
excerpt. Write only NEW items: ask about facts, numbers, steps or situations in the excerpt that the listed questions \
do not cover, or from an angle they do not use (a short patient scenario, what to avoid, what to do next, when to \
refer). Never repeat or reword a listed question. Make each question specific enough that it cannot be mistaken for \
a question about another condition, patient group or phase of care: name them when the answer depends on them. If \
the listed questions already cover everything worth asking, return an empty list."""


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def rj(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


def wj(p, o):
    tmp = p + ".tmp"
    json.dump(o, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def lj(p, default=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def strings(r, lang="en"):
    return [r["question"][lang], *r["paraphrases"].get(lang, []), *r.get("alt_questions", {}).get(lang, [])]


# ---------------------------------------------------------------- embed check (emb env)
def embed_check(inp, outp):
    import numpy as np
    import embed_eval as E
    x = lj(inp)
    pool, cand = x["pool"], x["cand"]
    cache_p = os.path.join(D, "emb_cache.npz")
    cache = dict(np.load(cache_p, allow_pickle=True)["d"].item()) if os.path.exists(cache_p) else {}
    texts = {t for r in pool for t in r["strings"] + [r["a"]]} | {t for r in cand for t in (r["q"], r["a"])}
    h = lambda t: hashlib.md5(t.encode()).hexdigest()
    todo = sorted(t for t in texts if h(t) not in cache)
    if todo:
        m = E.load_model("BGE-M3", device="cuda")
        for t, v in zip(todo, E.encode(m, "BGE-M3", todo)):
            cache[h(t)] = v.astype(np.float16)
        np.savez(cache_p, d=np.array(cache, dtype=object))
    V = lambda ts: np.stack([cache[h(t)].astype(np.float32) for t in ts]) if ts else np.zeros((0, 1024), np.float32)
    owner = np.array([i for i, r in enumerate(pool) for _ in r["strings"]])
    Ps, Pq, Pa = V([t for r in pool for t in r["strings"]]), V([r["q"] for r in pool]), V([r["a"] for r in pool])
    Cq, Ca = V([r["q"] for r in cand]), V([r["a"] for r in cand])
    A_pool = Ca @ Pa.T                                              # cand x pool items
    S_str = Cq @ Ps.T                                               # cand x pool strings
    S_q = Cq @ Pq.T
    Scc, Acc = Cq @ Cq.T, Ca @ Ca.T
    out = {}
    dup_set = set()
    for i, r in enumerate(cand):
        a_str = A_pool[i, owner]
        m = (S_str[i] >= Q_DUP) & (a_str >= ANS_EQ)
        if m.any():
            j = int(owner[np.argmax(np.where(m, S_str[i], -1))])
            out[r["id"]] = {"dup_of": pool[j]["id"], "q_cos": round(float(S_str[i][m].max()), 3)}
            dup_set.add(i)
            continue
        prev = [j for j in range(i) if j not in dup_set and Scc[i, j] >= Q_DUP and Acc[i, j] >= ANS_EQ]
        if prev:
            out[r["id"]] = {"dup_of": cand[prev[0]]["id"], "q_cos": round(float(Scc[i, prev[0]]), 3)}
            dup_set.add(i)
            continue
        partners = [(float(S_q[i, j]), pool[j]["id"]) for j in np.where((S_q[i] >= Q_CONF) & (A_pool[i] < ANS_EQ))[0]]
        partners += [(float(Scc[i, j]), cand[j]["id"]) for j in range(len(cand))
                     if j != i and Scc[i, j] >= Q_CONF and Acc[i, j] < ANS_EQ]
        partners.sort(reverse=True)
        out[r["id"]] = {"partners": [p for _, p in partners[:MAX_PARTNERS]],
                        "max_pool_q": round(float(S_q[i].max()), 3) if len(pool) else 0.0}
    wj(outp, out)


# ---------------------------------------------------------------- driver helpers
class Batch:
    def __init__(self, k):
        self.k, self.dir = k, os.path.join(D, f"b{k:02d}")
        os.makedirs(self.dir, exist_ok=True)

    def p(self, name):
        return os.path.join(self.dir, name)

    def get(self, name):
        return lj(self.p(name))

    def put(self, name, o):
        wj(self.p(name), o)


def load_pool():
    rows = rj(BASE)
    for k in sorted(int(d[1:]) for d in os.listdir(D) if re.fullmatch(r"b\d\d", d)) if os.path.isdir(D) else []:
        rows += rj(os.path.join(D, f"b{k:02d}", "accepted.jsonl"))
    return rows


def write_pool(rows):
    tmp = POOL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, POOL)


def pick_chunks(pool, chunks, state, n):
    have = collections.Counter(r["chunk_id"] for r in pool)
    base_ids = {r["chunk_id"] for r in rj(BASE)}
    elig = [c for c in chunks if c["chunk_id"] in base_ids and state["zero"].get(c["chunk_id"], 0) < 2]
    rnd = random.Random(len(state["batches"]))
    elig.sort(key=lambda c: (have[c["chunk_id"]] / max(1.0, c["tokens"] / 100), rnd.random()))
    return [c["chunk_id"] for c in elig[:n]]


def listed_questions(cid, pool_by_chunk, nb, chunks=None):
    """Pool questions of this chunk and its neighbours, then those of other chunks of the same section whose evidence
    is in this chunk's text (tables repeated across chunks: without them 44% of a test batch duplicated the pool)."""
    import generate_qa as G
    qs = []
    for c in [cid] + nb.get(cid, []):
        qs += [r["question"]["en"] for r in pool_by_chunk.get(c, [])]
    if chunks is not None:
        title = lambda c: re.sub(r"[^a-z]", "", c.get("section_title", "").lower())
        sec, text = title(chunks[cid]), chunks[cid]["text_en"]
        words = set(G.norm(text).split())
        for c2, rs in pool_by_chunk.items():
            if c2 == cid or c2 in nb.get(cid, []) or title(chunks.get(c2, {})) != sec:
                continue
            for r in rs:
                ev = r.get("evidence_en", "")
                ew = set(G.norm(ev).split())
                # cheap word-overlap filter, then the fuzzy evidence match of generate_qa.py (table cells, markdown)
                if len(ew) >= 3 and len(ew & words) >= 0.8 * len(ew) and G.evidence_ok(ev, text)[0]:
                    qs.append(r["question"]["en"])
    return list(dict.fromkeys(qs))[:MAX_LISTED]


# ---------------------------------------------------------------- batch steps
def step_gen(m, b, chunks, pool, nb):
    import generate_qa as G
    import clean_bank as CB
    if b.get("gen.json") is not None:
        return b.get("gen.json")
    by_chunk = collections.defaultdict(list)
    for r in pool:
        by_chunk[r["chunk_id"]].append(r)
    cids = b.get("chunks.json")
    system = G.GEN_SYSTEM.format(n=N_ASK) + EXPAND_NOTE
    users = []
    for cid in cids:
        qs = listed_questions(cid, by_chunk, nb, chunks)
        users.append(G.chunk_block(chunks[cid]) + "\n\nAlready in the bank (do not ask these again, not even reworded):\n"
                     + "\n".join(f"- {q}" for q in qs))
    outs = m.gen_json(system, users, G.gen_schema(N_ASK), N_ASK * 170 + 200, temperature=0.5, seed=b.k)
    items, drops = [], collections.Counter()
    for cid, (o,) in zip(cids, outs):
        c = chunks[cid]
        listed = [G.norm(q) for q in listed_questions(cid, by_chunk, nb, chunks)]
        for i, it in enumerate((o or {}).get("items", [])):
            for k in ("question", "answer"):
                it[k] = re.sub(r"\*+|__", "", it[k]).strip()
            it["paraphrases"] = [re.sub(r"\*+|__", "", p).strip() for p in it["paraphrases"]]
            ok, uses_ctx = G.evidence_ok(it["evidence"], c["text_en"], G.PREV.get(cid, ""))
            q = G.norm(it["question"])
            why = ("evidence" if not ok else "answer_number" if not G.answer_numbers_ok(it["answer"], c["text_en"])
                   else "meta_answer" if G.META_ANSWER.search(it["answer"])
                   else "meta_question" if CB.META_Q.search(it["question"])
                   else "repeats_listed" if any(__import__("difflib").SequenceMatcher(None, q, s).ratio() >= 0.9 for s in listed)
                   else None)
            if why:
                drops[why] += 1
                continue
            it.update(id=f"{cid}_b{b.k:02d}q{i:02d}", chunk_id=cid, uses_context=uses_ctx)
            items.append(it)
        if o is None:
            drops["invalid_json"] += 1
    res = {"items": items, "drops": dict(drops), "generated": len(items) + sum(v for k, v in drops.items() if k != "invalid_json")}
    b.put("gen.json", res)
    log(f"b{b.k:02d} gen: {res['generated']} generated from {len(cids)} chunks, {len(items)} pass ({dict(drops)})")
    return res


def step_judge(m, b, chunks, gen):
    import generate_qa as G
    if b.get("judge.json") is not None:
        return b.get("judge.json")
    by = collections.defaultdict(list)
    for it in gen["items"]:
        by[it["chunk_id"]].append(it)
    cids = list(by)
    users = [G.chunk_block(chunks[c]) + "\n\nItems:\n" + json.dumps(
        [{"id": i, "question": it["question"], "paraphrases": it["paraphrases"], "answer": it["answer"]}
         for i, it in enumerate(by[c])], ensure_ascii=False, indent=0) for c in cids]
    outs = m.gen_json(G.JUDGE_SYSTEM, users, G.JUDGE_SCHEMA, [len(by[c]) * 150 + 400 for c in cids])
    kept, drops = [], collections.Counter()
    for c, (o,) in zip(cids, outs):
        v = {d["id"]: d for d in (o or {}).get("verdicts", [])}
        for i, it in enumerate(by[c]):
            d = v.get(i)
            if not (d and d["supported"] == "yes" and d["self_contained"] and d["useful"]):
                drops["no_verdict" if not d else "not_supported" if d["supported"] != "yes"
                      else "not_self_contained" if not d["self_contained"] else "not_useful"] += 1
                continue
            ok = (d.get("paraphrases_ok") or []) + [True] * len(it["paraphrases"])
            it["paraphrases"] = [p for p, k in zip(it["paraphrases"], ok) if k and p.strip() and p.strip().lower() not in G.LEAKED]
            kept.append(it)
    res = {"items": kept, "drops": dict(drops)}
    b.put("judge.json", res)
    log(f"b{b.k:02d} judge: {len(kept)} kept ({dict(drops)})")
    return res


def to_row(it, chunks):
    c = chunks[it["chunk_id"]]
    return {"qa_id": it["id"], "chunk_id": it["chunk_id"], "type": it["type"], "source_type": c["source_type"],
            "citation": {"en": c["citation"]}, "question": {"en": it["question"]}, "paraphrases": {"en": it["paraphrases"]},
            "answer": {"en": it["answer"]}, "evidence_en": it["evidence"], "added_batch": None}


def step_embed(b, pool, cand, emb_python):
    if b.get("embed.json") is not None:
        return b.get("embed.json")
    inp = b.p("embed_in.json")
    wj(inp, {"pool": [{"id": r["qa_id"], "q": r["question"]["en"], "a": r["answer"]["en"], "strings": strings(r)} for r in pool],
             "cand": [{"id": r["qa_id"], "q": r["question"]["en"], "a": r["answer"]["en"]} for r in cand]})
    envv = {k: v for k, v in os.environ.items() if k != "HF_TOKEN"}       # its value has curly quotes
    subprocess.run([emb_python, os.path.abspath(__file__), "--embed-check", inp, b.p("embed.json")], check=True, env=envv)
    os.remove(inp)
    res = b.get("embed.json")
    log(f"b{b.k:02d} embed: {sum('dup_of' in v for v in res.values())} duplicates, "
        f"{sum(bool(v.get('partners')) for v in res.values())} confusable")
    return res


def step_rewrite(m, b, rows, emb, chunks):
    import clean_bank as CB
    if b.get("rewrite.json") is not None:
        return b.get("rewrite.json")
    todo = [q for q, v in emb.items() if v.get("partners")]
    res = {}
    if todo:
        users = []
        for q in todo:
            r = rows[q]
            u = "Stored item:\n" + CB.item_text(r, chunks) + "".join(f"\nP{k + 1}: {p}" for k, p in enumerate(r["paraphrases"]["en"]))
            u += f"\nEvidence in the guideline: {r['evidence_en']}\n\nLook-alikes (different answers):"
            for k, p in enumerate(emb[q]["partners"]):
                u += f"\n\n[{k + 1}] " + CB.item_text(rows[p], chunks)
            users.append(u)
        rw = {q: o for q, (o,) in zip(todo, m.gen_json(CB.RW_SYSTEM, users, CB.RW_SCHEMA, 500, script="vi"))}
        chk = [q for q in todo if rw[q] and rw[q]["changed"] and rw[q]["question"].strip()]
        rnd = random.Random(b.k)
        users, own = [], []
        for q in chk:
            cands = [q] + emb[q]["partners"]
            rnd.shuffle(cands)
            own.append(cands.index(q) + 1)
            users.append(f"Question: {CB.plain(rw[q]['question'])}\n\nStored answers:" + "".join(
                f"\n\n[{k + 1}] Section: {CB.section_name(rows[c])}\n{rows[c]['answer']['en']}" for k, c in enumerate(cands)))
        picks = {q: ((o or {}).get("best"), pos) for q, pos, (o,) in
                 zip(chk, own, m.gen_json(CB.PICK_SYSTEM, users, [CB.pick_schema(len(emb[q]["partners"]) + 1) for q in chk], 20, script="vi"))}
        for q in todo:
            o, r = rw[q], rows[q]
            rec = {"accepted": False, "why": "no_rewrite" if not (o and o["changed"] and o["question"].strip()) else None}
            if q in picks:
                got, pos = picks[q]
                rec.update(question=CB.plain(o["question"]), paraphrases=[CB.plain(p) for p in o["paraphrases"]])
                leak = (set(CB.NUM.findall(o["question"])) - set(CB.NUM.findall(r["question"]["en"]))) & set(CB.NUM.findall(r["answer"]["en"]))
                noop = CB.same_words(rec["question"], r["question"]["en"])
                rec["why"] = ("pick_failed" if got != pos else "number_leak" if leak else "noop" if noop
                              else "empty_paraphrase" if not all(rec["paraphrases"]) else None)
                rec["accepted"] = rec["why"] is None
            res[q] = rec
    b.put("rewrite.json", res)
    log(f"b{b.k:02d} rewrite: {sum(v['accepted'] for v in res.values())}/{len(res)} confusable items told apart "
        f"({dict(collections.Counter(v['why'] for v in res.values() if v['why']))})")
    return res


def step_consistency(m, b, rows, ids):
    import audit as A
    if b.get("consistency.json") is not None:
        return b.get("consistency.json")
    todo = [q for q in ids if A.YESNO.match(rows[q]["question"]["en"])]
    users = [f"Question: {rows[q]['question']['en']}\nAnswer: {rows[q]['answer']['en']}" for q in todo]
    outs = m.gen_json(A.CONS_SYSTEM, users, A.CONS_SCHEMA, 200, script="vi") if todo else []
    res = {q: (o or {}).get("consistent", False) for q, (o,) in zip(todo, outs)}      # invalid JSON = not shown safe
    b.put("consistency.json", res)
    log(f"b{b.k:02d} consistency: {sum(not v for v in res.values())}/{len(res)} yes/no items inconsistent")
    return res


def _tr_user(G, chunks, r, lang, en):
    c = chunks[r["chunk_id"]]
    return G.chunk_block(c, c.get(f"text_{lang}"), lang, context=False) + "\n\nItems to translate:\n\n" + G.fmt_items([en])


def _norm_t(en, t, lang):
    from translate_chunks import normalise
    return {"question": normalise(en["question"], t["question"], lang),
            "paraphrases": [normalise(pe, p, lang) for pe, p in zip(en["paraphrases"], t["paraphrases"])],
            "answer": normalise(en["answer"], t["answer"], lang)}


def _en(r):
    return {"id": 0, "question": r["question"]["en"], "paraphrases": r["paraphrases"]["en"], "answer": r["answer"]["en"]}


def step_translate(m, b, rows, ids, chunks, lang):
    import generate_qa as G
    from translate_chunks import LANGS
    name = f"tr.{lang}.json"
    if b.get(name) is not None:
        return b.get(name)
    system = G.TR_SYSTEM.format(lang=LANGS[lang][1])
    en = {q: _en(rows[q]) for q in ids}

    def fails(q, t):
        if not t:
            return ["missing"]
        f = G.item_fails(en[q], t, lang)
        return f or G.item_fails(en[q], _norm_t(en[q], t, lang), lang)
    users = {q: _tr_user(G, chunks, rows[q], lang, en[q]) for q in ids}
    res = {}
    for q, (o,) in zip(ids, m.gen_json(system, [users[q] for q in ids], G.TR_SCHEMA, 2000, script=lang)):
        t = G.parse_tr(o).get(0)
        res[q] = (t, fails(q, t))
    redo = [q for q in ids if res[q][1]]
    if redo:
        log(f"b{b.k:02d} translate {lang}: {len(redo)} failed a check, sampling 3x")
        for q, cands in zip(redo, m.gen_json(system, [users[q] for q in redo], G.TR_SCHEMA, 2000, temperature=0.4,
                                             n=3, seed=7, script=lang)):
            for o in cands:
                t = G.parse_tr(o).get(0)
                f = fails(q, t)
                if len(f) < len(res[q][1]):
                    res[q] = (t, f)
    redo = [q for q in ids if res[q][1]]
    if redo:
        log(f"b{b.k:02d} translate {lang}: {len(redo)} still failing, plain-text fallback")
        for q, t in zip(redo, G.plain_translate_items(m, lang, [en[q] for q in redo])):
            f = fails(q, t)
            if t and len(f) < len(res[q][1]):
                res[q] = (t, f)
    out = {q: {"t": _norm_t(en[q], t, lang) if t and not f else None, "fails": f} for q, (t, f) in res.items()}
    b.put(name, out)
    log(f"b{b.k:02d} translate {lang}: {sum(not v['fails'] for v in out.values())}/{len(out)} pass")
    return out


def _qe_texts(en, t):
    return [("q", en["question"], t["question"]), ("a", en["answer"], t["answer"])] + \
           [(f"p{k}", pe, p) for k, (pe, p) in enumerate(zip(en["paraphrases"], t["paraphrases"]))]


def _qe(m, lang, jobs):
    import audit as A
    from translate_chunks import LANGS
    users = [f"English:\n{en}\n\n{LANGS[lang][1]} translation:\n{tr}" for _, _, en, tr in jobs]
    return [(r["severity"], r["errors"]) for r in A.qe_run(m, lang, users)] if users else []


def step_meaning(m, b, rows, ids, chunks, tr, lang):
    import generate_qa as G
    from translate_chunks import LANGS
    name = f"qe.{lang}.json"
    if b.get(name) is not None:
        return b.get(name)
    en = {q: _en(rows[q]) for q in ids}
    jobs = [(q, f, e, t) for q in ids for f, e, t in _qe_texts(en[q], tr[q]["t"])]
    sev, errs = collections.defaultdict(dict), collections.defaultdict(dict)
    for (q, f, _, _), (s, e) in zip(jobs, _qe(m, lang, jobs)):
        sev[q][f] = s
        if s not in ("none",):
            errs[q][f] = e
    bad = lambda s: s not in ("none", "minor")
    redo = [q for q in ids if bad(sev[q]["q"]) or bad(sev[q]["a"])]
    final = {q: dict(tr[q]["t"]) for q in ids}
    retried = {}
    if redo:
        log(f"b{b.k:02d} meaning {lang}: {len(redo)} items with a major error in question/answer, re-translating")
        system = G.TR_SYSTEM.format(lang=LANGS[lang][1])
        outs = m.gen_json(system, [_tr_user(G, chunks, rows[q], lang, en[q]) for q in redo], G.TR_SCHEMA, 2000,
                          temperature=0.6, n=4, seed=11, script=lang)
        cand = []
        for q, cands in zip(redo, outs):
            for o in cands:
                t = G.parse_tr(o).get(0)
                if t and not G.item_fails(en[q], t, lang):
                    t = _norm_t(en[q], t, lang)
                    if not G.item_fails(en[q], t, lang):
                        cand.append((q, t))
        cj = [(k, f, e, x) for k, (q, t) in enumerate(cand) for f, e, x in _qe_texts(en[q], t)]
        cs, ce = collections.defaultdict(dict), collections.defaultdict(dict)
        for (k, f, _, _), (s, e) in zip(cj, _qe(m, lang, cj)):
            cs[k][f] = s
            if s != "none":
                ce[k][f] = e
        for k, (q, t) in enumerate(cand):
            if q in retried:
                continue
            if not (bad(cs[k]["q"]) or bad(cs[k]["a"])):
                final[q], sev[q], errs[q], retried[q] = t, cs[k], ce[k], True
    out = {}
    for q in ids:
        s = sev[q]
        if bad(s["q"]) or bad(s["a"]):
            out[q] = {"ok": False, "sev": s, "errors": errs[q]}
            continue
        t = final[q]
        keep = [k for k in range(len(t["paraphrases"])) if not bad(s.get(f"p{k}", "none"))]
        out[q] = {"ok": True, "sev": s, "errors": errs[q], "retried": q in retried,
                  "t": {**t, "paraphrases": [t["paraphrases"][k] for k in keep]}, "para_keep": keep}
    b.put(name, out)
    log(f"b{b.k:02d} meaning {lang}: {sum(v['ok'] for v in out.values())}/{len(out)} pass "
        f"({sum(v.get('retried', False) for v in out.values())} after re-translation)")
    return out


def run_batch(m, b, chunks, state, emb_python, nb):
    pool = load_pool()
    if b.get("chunks.json") is None:
        y = state["yield"][-1] if state["yield"] else YIELD0
        need = PER_BATCH
        b.put("chunks.json", pick_chunks(pool, list(chunks.values()), state, math.ceil(need / max(0.3, y))))
    gen = step_gen(m, b, chunks, pool, nb)
    jud = step_judge(m, b, chunks, gen)
    cand = [to_row(it, chunks) for it in jud["items"]]
    rows = {r["qa_id"]: r for r in pool} | {r["qa_id"]: r for r in cand}
    emb = step_embed(b, pool, cand, emb_python)
    rw = step_rewrite(m, b, rows, emb, chunks)
    drops = collections.Counter({**{f"gen_{k}": v for k, v in gen["drops"].items()},
                                 **{f"judge_{k}": v for k, v in jud["drops"].items()}})
    ids = []
    for r in cand:
        q = r["qa_id"]
        if "dup_of" in emb[q]:
            drops["duplicate_of_pool"] += 1
            continue
        if q in rw:
            if not rw[q]["accepted"]:
                drops[f"confusable_{rw[q]['why']}"] += 1
                continue
            r["original_question"] = {"en": r["question"]["en"]}
            r["question"]["en"], r["paraphrases"]["en"] = rw[q]["question"], rw[q]["paraphrases"]
            r["rewritten"] = ["en"]
        ids.append(q)
    cons = step_consistency(m, b, rows, ids)
    drops["inconsistent_yes_no"] += sum(1 for q in ids if cons.get(q) is False)
    ids = [q for q in ids if cons.get(q) is not False]
    for lang in TR_LANGS:
        tr = step_translate(m, b, rows, ids, chunks, lang)
        drops[f"translate_{lang}"] += sum(1 for q in ids if tr[q]["fails"])
        ids = [q for q in ids if not tr[q]["fails"]]
        qe = step_meaning(m, b, rows, ids, chunks, tr, lang)
        drops[f"meaning_{lang}"] += sum(1 for q in ids if not qe[q]["ok"])
        ids = [q for q in ids if qe[q]["ok"]]
        for q in ids:
            r, t = rows[q], qe[q]["t"]
            r["question"][lang], r["paraphrases"][lang], r["answer"][lang] = t["question"], t["paraphrases"], t["answer"]
            r.setdefault("checks", {})[lang] = []
            r.setdefault("meaning_check", {})[lang] = qe[q]["sev"]
            if "rewritten" in r:
                r["rewritten"].append(lang)
            cit = chunks[r["chunk_id"]].get("metadata", {}).get("i18n", {}).get(lang, {}).get("citation")
            if cit:
                r["citation"][lang] = cit
    ids = set(ids)
    acc = []
    for r in cand:
        if r["qa_id"] in ids:
            r.update(complete=True, added_batch=b.k)
            acc.append(r)
    with open(b.p("accepted.jsonl.tmp"), "w", encoding="utf-8") as f:
        for r in acc:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(b.p("accepted.jsonl.tmp"), b.p("accepted.jsonl"))
    cids = b.get("chunks.json")
    got = collections.Counter(r["chunk_id"] for r in acc)
    for c in cids:
        state["zero"][c] = 0 if got[c] else state["zero"].get(c, 0) + 1
    summ = {"batch": b.k, "chunks": len(cids), "generated": gen["generated"], "accepted": len(acc),
            "rewritten": sum(1 for r in acc if r.get("rewritten")), "drops": dict(drops), "pool_after": len(pool) + len(acc),
            "types": dict(collections.Counter(r["type"] for r in acc))}
    b.put("summary.json", summ)
    state["batches"].append(summ)
    state["yield"].append(len(acc) / max(1, len(cids)))
    wj(os.path.join(D, "state.json"), state)
    write_pool(pool + acc)
    log(f"b{b.k:02d} done: {len(acc)} accepted from {len(cids)} chunks, pool {len(pool) + len(acc)}; drops {dict(drops)}")


def report():
    st = lj(os.path.join(D, "state.json"), {"batches": []})
    write_pool(load_pool())
    bs = st["batches"]
    keys = sorted({k for s in bs for k in s["drops"]})
    tot = lambda k: sum(s["drops"].get(k, 0) for s in bs)
    lines = ["# Q&A bank expansion", "", __doc__.split("\n\n", 2)[2].strip(), "",
             f"Base: {len(rj(BASE))} items (qa_bank.clean.jsonl). Added: **{sum(s['accepted'] for s in bs)}** in {len(bs)} "
             f"batches -> `out/offline/qa_bank.expanded.jsonl` ({bs[-1]['pool_after'] if bs else len(rj(BASE))} items).", "",
             "| batch | chunks | generated | accepted | of which rewritten | pool after |", "|---|---|---|---|---|---|"]
    lines += [f"| {s['batch']} | {s['chunks']} | {s['generated']} | {s['accepted']} | {s['rewritten']} | {s['pool_after']} |" for s in bs]
    lines += ["", "## Why items were dropped (all batches)", "", "| reason | items |", "|---|---|"]
    lines += [f"| {k} | {tot(k)} |" for k in sorted(keys, key=lambda k: -tot(k))]
    types = collections.Counter()
    for s in bs:
        types.update(s["types"])
    lines += ["", "| type | added |", "|---|---|"] + [f"| {t} | {n} |" for t, n in types.most_common()]
    ex = rj(os.path.join(D, f"b{bs[-1]['batch']:02d}", "accepted.jsonl"))[:15] if bs else []
    lines += ["", "## Examples (last batch)", ""] + [f"- {r['question']['en']}  ->  {r['answer']['en']}" for r in ex]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log(f"report: {sum(s['accepted'] for s in bs)} added")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", type=int, default=10000, help="new items to add in total")
    ap.add_argument("--max-batches", type=int, default=20)
    ap.add_argument("--quant", default=None)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--gpu-mem", type=float, default=0.85, help="leave room for BGE-M3 in the embed step")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--embed-check", nargs=2, metavar=("IN", "OUT"))
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    if a.embed_check:
        return embed_check(*a.embed_check)
    if a.report:
        return report()
    import generate_qa as G
    from pipeline.common import env
    from translate_chunks import Model
    emb_python = env("emb_python")
    all_chunks = rj(CHUNKS)
    nb = collections.defaultdict(list)
    for p_, c in zip([None] + all_chunks[:-1], all_chunks):
        if p_ and p_["section_number"] == c["section_number"]:
            G.PREV[c["chunk_id"]] = p_["text_en"]
            nb[c["chunk_id"]].append(p_["chunk_id"])
            nb[p_["chunk_id"]].append(c["chunk_id"])
    chunks = {c["chunk_id"]: c for c in all_chunks}
    state = lj(os.path.join(D, "state.json"), {"batches": [], "yield": [], "zero": {}})
    done_k = {s["batch"] for s in state["batches"]}
    added = sum(s["accepted"] for s in state["batches"])
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), a.max_len, a.gpu_mem, quant=a.quant)
    k = max(done_k, default=0) + 1
    while added < a.target and k <= a.max_batches:
        run_batch(m, Batch(k), chunks, state, emb_python, nb)
        added = sum(s["accepted"] for s in state["batches"])
        if state["batches"][-1]["accepted"] == 0:
            log("a batch added nothing: the chunks are exhausted, stopping")
            break
        k += 1
        report()
    report()


if __name__ == "__main__":
    main()
