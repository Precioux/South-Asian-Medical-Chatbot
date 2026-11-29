#!/usr/bin/env python
"""Leakage-free cross-lingual comparison (saved vectors, BGE-M3, dense, CPU).  <emb python> offline/embed_crossall.py

embed_eval held out one paraphrase per item chosen separately for each language, so the English bank could still hold
the English sentence a Khmer query was translated from (and NLLB queries are translations of bank questions). Here:
for a query = held-out paraphrase p_k of item X in language l, the string p_k of item X is removed from the banks of
ALL languages (no translation of the query remains anywhere). NLLB queries are not used.
Banks compared: own language, own + English, all four languages (item score = best string over the chosen banks).
Reported: right answer @1/@2 flat, and section first (right section in top 3, then answer inside it)."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E, embed_eval2 as E2
D = E.D
NAME = "BGE-M3"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    d = json.load(open(os.path.join(D, "data.json"))); items = d["items"]
    qa = {json.loads(l)["qa_id"]: json.loads(l) for l in open(os.path.join(ROOT, "out", "offline", "qa_bank.jsonl"))}
    qa_ids = sorted(items); idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    sec_cfg = json.load(open(os.path.join(D, "section.json")))
    vec = dict(np.load(os.path.join(D, f"vec.{NAME}.npz")))
    side = dict(np.load(os.path.join(D, f"side.{NAME}.npz"), allow_pickle=True))
    csec = np.array([int(str(c)[1:3]) for c in side["chunk_ids"]])
    ids = sorted({q for q, _ in d["strings"]["en"]}); col = {q: i for i, q in enumerate(ids)}
    isec = np.array([items[q]["section"] for q in ids]); secs = np.unique(isec); eqi = eq[[idx_of[q] for q in ids]]

    def role(qid, lang, text):                            # which string of the item this is: q, p0, p1
        r = qa[qid]
        if text == r["question"][lang]:
            return "q"
        ps = r["paraphrases"].get(lang, [])
        return f"p{ps.index(text)}" if text in ps else None
    # pool strings with their role, per language
    pool = {l: [(q, role(q, l, t)) for q, t in d["strings"][l]] for l in E.LANGS}
    # held-out paraphrase queries: (lang, qid, role) -> query vector index in q_<lang>
    out = {}
    for l in E.LANGS:
        qk = [(k, q[1], role(q[1], l, q[2])) for k, q in enumerate(d["queries"][l]) if q[0] == "paraphrase"]
        qk = [x for x in qk if x[2] is not None]
        lam = sec_cfg[f"{NAME}|{l}"]["lambda"]
        others = {"own": [l], "own+en": sorted({l, "en"}), "all4": E.LANGS}
        res = {}
        for vname, banks in others.items():
            if vname == "own+en" and l == "en":
                continue
            S = np.full((len(qk), len(ids)), -1.0, dtype=np.float32)
            C = np.full((len(qk), len(side["chunk_ids"])), -1.0, dtype=np.float32)
            qv = vec[f"q_{l}"][[k for k, _, _ in qk]]
            for b in banks:
                sim = qv @ vec[f"pool_{b}"].T                     # [Q, strings of bank b]
                # remove, for each query, the bank-b string of the same item and same role (its translation)
                key = {(q, r): j for j, (q, r) in enumerate(pool[b])}
                for i, (_, qid, rl) in enumerate(qk):
                    j = key.get((qid, rl))
                    if j is not None:
                        sim[i, j] = -1.0
                owner = np.array([col[q] for q, _ in pool[b]])
                S = np.maximum(S, E2.item_max(sim, owner, len(ids)))
                C = np.maximum(C, qv @ side[f"chunk_{b}"].T)
            tgt = [qid for _, qid, _ in qk]; teq = eq[[idx_of[t] for t in tgt]]; tsec = np.array([items[t]["section"] for t in tgt])
            flat = np.argsort(-S, axis=1)[:, :2]
            okf = (np.einsum("qkd,qd->qk", eqi[flat], teq) >= E2.ANS_EQ) | (np.array(ids)[flat] == np.array(tgt)[:, None])
            SP = np.stack([C[:, csec == s].max(1) for s in secs], 1); SI = np.stack([S[:, isec == s].max(1) for s in secs], 1)
            rk = np.argsort(-(SI + lam * SP), axis=1); s3 = (secs[rk[:, :3]] == tsec[:, None]).any(1)
            Sm = np.where(isec[None, :] == tsec[:, None], S, -np.inf); top = np.argsort(-Sm, axis=1)[:, :2]
            ok = (np.einsum("qkd,qd->qk", eqi[top], teq) >= E2.ANS_EQ) | (np.array(ids)[top] == np.array(tgt)[:, None])
            res[vname] = {"n": len(qk), "flat@1": float(okf[:, 0].mean()), "flat@2": float(okf.any(1).mean()),
                          "section@3": float(s3.mean()), "secfirst@1": float((s3 & ok[:, 0]).mean()),
                          "secfirst@2": float((s3 & ok.any(1)).mean())}
        out[l] = res
        print(f"{l} (n={len(qk)}): " + " | ".join(f"{v}: flat @1 {r['flat@1']:.3f} @2 {r['flat@2']:.3f}, section-first @1 "
              f"{r['secfirst@1']:.3f} @2 {r['secfirst@2']:.3f}" for v, r in res.items()), flush=True)
    json.dump(out, open(os.path.join(D, "crossall.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
