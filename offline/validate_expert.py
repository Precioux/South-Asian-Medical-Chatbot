#!/usr/bin/env python
"""Expert validation, retrieval part, following the app's design: 3 sections shown -> the health worker picks the true
section -> inside it the top 3 stored questions (different answers) after rerank -> the worker reads their answers.
    <emb python> offline/validate_expert.py [--tag v2] [--bank ...] [--chunks ...] [--search-dir ...]
 -> out/offline/validation/queries.json            (all query texts; NLLB-3.3B translations cached, shared by tags)
    out/offline/validation/retrieved.<tag>.json    (per query: top-3 sections, true-section rank, 3 questions shown)
Then offline/judge_expert.py --tag <tag> decides which shown answers are right.

TEST SET ONLY (offline/expert_common.py): nothing here is used for training, tuning or prompts.
Queries per expert question: the original English; the expert's own Khmer; 5 Llama rewordings (reword_expert.py);
NLLB translations of the original and every rewording into km/lo/vi (NLLB, not SEA-LION, so the queries do not share
the bank translator's wording).
Scoring = offline/search.py with the weights tuned by search_eval.py (odd sections) in --search-dir:
  sections: base BGE-M3, item score S = max string [cos + w*lexical] + beta*cos(answer) + gamma*cos(chunk),
            section score = max item S + lam * max passage cos (results.base.json, norerank params)
  inside:   ft-all BGE-M3 (results.split-ft-all.json rerank_qa params) on the top RERANK_K items of the TRUE section,
            + rho * bge-reranker-v2-m3(query, question + answer), then the top 3 with different answers.
The true section of an expert question comes from its 'Guideline section' column (matched to the section titles).
"""
import argparse, difflib, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expert_common import LANGS, ROOT, expert_questions, rj, wj  # noqa: E402
import search as SR  # noqa: E402

MAHDI_CACHE = "/scratch/__USERNAME__/hf_cache/hub"
OWN_CACHE = "/scratch/__USERNAME__/cache/huggingface/hub"
RERANKER = "BAAI/bge-reranker-v2-m3"


def build_queries():
    qs = expert_questions()
    rw = {r["id"]: r["rewordings"] for r in (rj("rewordings.json") or {"items": []})["items"]}
    src = []                                                      # (id, kind, english text)
    for q in qs:
        src.append((q["id"], "original", q["en"]))
        src += [(q["id"], f"reword_{k}", t) for k, t in rw.get(q["id"], {}).items()]
    old = rj("queries.json") or {"nllb": {}}
    cache = old["nllb"]
    sl = old.get("sealion", {})          # SEA-LION translations (offline/translate_expert.py); same model as the bank
    todo = sorted({t for _, _, t in src if t not in cache})
    if todo:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        import embed_eval as E
        tok = AutoTokenizer.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE)
        model = AutoModelForSeq2SeqLM.from_pretrained("facebook/nllb-200-3.3B", cache_dir=MAHDI_CACHE,
                                                      dtype=torch.float16).to("cuda").eval()
        tr = {l: E.nllb_translate(todo, "en", l, tok, model) for l in ("km", "lo", "vi")}
        for i, t in enumerate(todo):
            cache[t] = {l: tr[l][i] for l in tr}
        del model
        torch.cuda.empty_cache()
    queries = []
    for qid, kind, t in src:
        queries.append({"id": qid, "lang": "en", "kind": kind, "text": t})
        # NLLB queries dropped from the test (2026-12-10, user): SEA-LION translations only
        queries += [{"id": qid, "lang": l, "kind": kind + "_sealion", "text": sl[t][l]} for l in ("km", "lo", "vi")
                    if sl.get(t, {}).get(l)]
    queries += [{"id": q["id"], "lang": "km", "kind": "original_expert_km", "text": q["km"]} for q in qs if q["km"]]
    wj("queries.json", {"nllb": cache, "sealion": sl, "queries": queries})
    return queries


def true_sections(chunks):
    titles = {}
    for c in chunks:
        titles[c["section_number"]] = c["section_title"]
    out = {}
    for q in expert_questions():
        best = max(titles, key=lambda s: difflib.SequenceMatcher(None, q["section"].lower(), titles[s].lower()).ratio())
        out[q["id"]] = (best, titles[best])
    return out


def build_index(m, bank, chunks, l, eq_groups):
    ids, isec, ichunk, strings, owner = [], [], [], [], []
    for k, r in enumerate(bank):
        ss = SR.item_strings(r, l)
        if not ss:
            continue
        ids.append(r["qa_id"]); isec.append(int(r["chunk_id"][1:3])); ichunk.append(r["chunk_id"])
        strings += ss; owner += [len(ids) - 1] * len(ss)
    keep = {r["qa_id"]: k for k, r in enumerate(bank)}
    enc = lambda t: m.encode(t, batch_size=128, normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
    pv = enc(strings)
    av = enc([bank[keep[q]]["answer"].get(l) or bank[keep[q]]["answer"]["en"] for q in ids])
    cids = [c["chunk_id"] for c in chunks]
    cv = enc([c.get(f"text_{l}") or c["text_en"] for c in chunks])
    groups = [eq_groups[keep[q]] for q in ids]
    return SR.Index(ids, isec, ichunk, strings, owner, pv, av, cids, cv, groups), keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v2")
    ap.add_argument("--bank", default="out/offline/qa_bank.clean.jsonl")
    ap.add_argument("--chunks", default="out/offline/chunks_256.translated.jsonl")
    ap.add_argument("--search-dir", default="out/offline/search", help="tuned params + model.ft-all")
    a = ap.parse_args()
    import torch
    from sentence_transformers import CrossEncoder, SentenceTransformer
    P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
    bank = [json.loads(l) for l in open(P(a.bank), encoding="utf-8")]
    chunks = [json.loads(l) for l in open(P(a.chunks), encoding="utf-8")]
    sd = P(a.search_dir)
    pb = json.load(open(os.path.join(sd, "results.base.json")))
    pf = json.load(open(os.path.join(sd, "results.split-ft-all.json")))
    tsec = true_sections(chunks)
    queries = build_queries()

    base = SentenceTransformer("BAAI/bge-m3", cache_folder="/scratch/__USERNAME__/hf_cache/hub", device="cuda")
    eqv = base.encode([r["answer"]["en"] for r in bank], batch_size=128, normalize_embeddings=True, convert_to_numpy=True)
    eq_groups = SR.answer_groups(eqv)
    res = {i: {} for i in range(len(queries))}
    for l in LANGS:                                                  # 1. sections with base
        qi = [i for i, q in enumerate(queries) if q["lang"] == l]
        idx, _ = build_index(base, bank, chunks, l, eq_groups)
        p = pb[l]["norerank"]["params"]
        qv = base.encode([queries[i]["text"] for i in qi], normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
        dense, lex, ans, chk = idx.parts(qv, [queries[i]["text"] for i in qi])
        SS = idx.section_scores(idx.item_scores(dense, lex, ans, chk, p["w"], p["beta"], p["gamma"]), chk, p["lam"])
        for row, i in zip(SS, qi):
            top3 = [int(s) for s in idx.secs[np.argsort(-row)[:3]]]
            res[i]["sections_top3"] = top3
            res[i]["true_section"] = tsec[queries[i]["id"]][0]
            res[i]["section_in_3"] = tsec[queries[i]["id"]][0] in top3
    del base
    torch.cuda.empty_cache()
    ft = SentenceTransformer(os.path.join(sd, "model.ft-all"), device="cuda")
    ce = CrossEncoder(RERANKER, cache_folder=OWN_CACHE, device="cuda", max_length=384, model_kwargs={"dtype": torch.float16})
    byid = {r["qa_id"]: r for r in bank}
    for l in LANGS:                                                  # 2. inside the true section: ft-all + rerank
        qi = [i for i, q in enumerate(queries) if q["lang"] == l]
        idx, _ = build_index(ft, bank, chunks, l, eq_groups)
        p = pf[l]["rerank_qa"]["params"]
        qv = ft.encode([queries[i]["text"] for i in qi], normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)
        dense, lex, ans, chk = idx.parts(qv, [queries[i]["text"] for i in qi])
        S = idx.item_scores(dense, lex, ans, chk, p["w"], p["beta"], p["gamma"])
        for row, i in zip(S, qi):
            sec = res[i]["true_section"]
            if not (idx.isec == sec).any():
                res[i]["shown"] = []
                continue
            o, _, _ = SR.in_section_ranking(row, idx, sec, idx.groups, k=SR.RERANK_K)
            row = row.copy()
            if p.get("rho"):
                cand = [byid[idx.ids[j]] for j in o]
                sc = ce.predict([(queries[i]["text"], r["question"].get(l, r["question"]["en"]) + "\n"
                                  + r["answer"].get(l, r["answer"]["en"])) for r in cand],
                                activation_fn=torch.nn.Sigmoid(), show_progress_bar=False)
                for j, s in zip(o, sc):
                    row[j] += p["rho"] * float(s)
            o, _, _ = SR.in_section_ranking(row, idx, sec, idx.groups)
            top = SR.distinct_top(o, idx.groups, 3)
            res[i]["shown"] = [{"qa_id": idx.ids[j], "question": byid[idx.ids[j]]["question"]["en"],
                                "answer": byid[idx.ids[j]]["answer"]["en"]} for j in top]
    wj(f"retrieved.{a.tag}.json", {"tag": a.tag, "bank": a.bank, "n_items": len(bank), "search_dir": a.search_dir,
                                    "true_sections": tsec, "results": [{**q, **res[i]} for i, q in enumerate(queries)]})
    n3 = sum(r["section_in_3"] for r in res.values())
    print(f"retrieved [{a.tag}]: {len(queries)} queries, true section in top 3 for {n3}")


if __name__ == "__main__":
    main()
