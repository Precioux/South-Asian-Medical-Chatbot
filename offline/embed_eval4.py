#!/usr/bin/env python
"""Content-focused search (saved query/pool vectors + answer and chunk vectors per language).
    <emb python> offline/embed_eval4.py [--models BGE-M3,SEA-LION-Embed-300M]   -> out/offline/embed/eval4.json

The errors of question-to-question matching are mostly siblings with the same template and a different clinical
specific ("timing for very high-risk NSTEMI" vs "intermediate-risk"): the question embedding weighs the template.
Variants (item score; all cosine, item = best of its question strings):
  q        question match                                   (baseline)
  q+lex    + w x char 2-4-gram TF-IDF over the question strings (content words weigh more: rare n-grams)
  +ans     + beta  x cos(query, the item's answer in the query language)   - the answer carries the specifics
  +chunk   + gamma x cos(query, the item's source passage in the query language) - topic prior
w, beta, gamma: grid, chosen on the odd sections, reported on the even sections ("test").
Then the ambiguity margin (embed_eval3) on the best variant.
"""
import argparse, itertools, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E  # noqa: E402
import embed_eval2 as E2  # noqa: E402

D = E.D
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNKS = os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
WS, BETAS, GAMMAS = [0.0, 0.2], [0.0, 0.2, 0.4, 0.6, 1.0], [0.0, 0.1, 0.2, 0.4]
DELTAS = [0.0, 0.02, 0.05, 0.08]
TS = np.round(np.arange(0.60, 1.6, 0.02), 2)


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def side_vectors(name, qa_ids):
    """Answer vectors per language (pool order of qa_ids) and chunk vectors per language (by chunk_id)."""
    p = os.path.join(D, f"side.{name}.npz")
    if os.path.exists(p):
        z = dict(np.load(p, allow_pickle=True))
        return z
    qa = {json.loads(l)["qa_id"]: json.loads(l) for l in open(E.QA, encoding="utf-8")}
    ch = [json.loads(l) for l in open(CHUNKS, encoding="utf-8")]
    m = E.load_model(name)
    z = {"chunk_ids": np.array([c["chunk_id"] for c in ch])}
    for l in E.LANGS:
        z[f"ans_{l}"] = E.encode(m, name, [qa[q]["answer"].get(l) or qa[q]["answer"]["en"] for q in qa_ids])
        z[f"chunk_{l}"] = E.encode(m, name, [c.get(f"text_{l}") or c["text_en"] for c in ch], bs=32)
    np.savez_compressed(p, **z)
    return z


def run(name, d, qs, neg, qa_ids, idx_of, eq):
    vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
    side = side_vectors(name, qa_ids)
    cidx = {c: i for i, c in enumerate(side["chunk_ids"])}
    items = d["items"]
    out = {}
    for l in E.LANGS:
        ids = sorted({q for q, _ in d["strings"][l]})
        col = {q: i for i, q in enumerate(ids)}
        owner = np.array([col[q] for q, _ in d["strings"][l]])
        A = side[f"ans_{l}"][[idx_of[q] for q in ids]]                        # [items, dim]
        C = side[f"chunk_{l}"][[cidx[items[q]["chunk"]] for q in ids]]
        P, Q, N = E2.lexical([t for _, t in d["strings"][l]], [t for _, _, t in qs[l]], neg[l])
        pos = [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]]
        qv, nv = vec[f"q_{l}"][pos], vec[f"neg_{l}"]
        base = {"q": E2.item_max(qv @ vec[f"pool_{l}"].T, owner, len(ids)),
                "n": E2.item_max(nv @ vec[f"pool_{l}"].T, owner, len(ids))}
        lexq = E2.item_max((Q[pos] @ P.T).toarray().astype(np.float32), owner, len(ids))
        lexn = E2.item_max((N @ P.T).toarray().astype(np.float32), owner, len(ids))
        aq, an, cq, cn = qv @ A.T, nv @ A.T, qv @ C.T, nv @ C.T
        tgt = [qs[l][k][1] for k in pos]
        sec = np.array([items[t]["section"] for t in tgt])
        tune, test = sec % 2 == 1, sec % 2 == 0
        eqi = eq[[idx_of[q] for q in ids]]
        teq = eq[[idx_of[t] for t in tgt]]
        tchunk = np.array([items[t]["chunk"] for t in tgt])
        tsec = sec

        def score(w, b, g, neg_side=False):
            if neg_side:
                return base["n"] + w * lexn + b * an + g * cn
            return base["q"] + w * lexq + b * aq + g * cq

        res = {}
        for w, b, g in itertools.product(WS, BETAS, GAMMAS):
            S = score(w, b, g)
            top = S.argmax(1)
            right = ((eqi[top] * teq).sum(1) >= E2.ANS_EQ) | (np.array(ids)[top] == np.array(tgt))
            chunk_ok = np.array([items[ids[t]]["chunk"] for t in top]) == tchunk
            sec_ok = np.array([items[ids[t]]["section"] for t in top]) == tsec
            item_ok = np.array(ids)[top] == np.array(tgt)
            res[f"{w}|{b}|{g}"] = {h: {"item": float(item_ok[m].mean()), "answer": float(right[m].mean()),
                                       "chunk": float(chunk_ok[m].mean()), "section": float(sec_ok[m].mean())}
                                   for h, m in (("tune", tune), ("test", test))}
        best = max(res, key=lambda k: res[k]["tune"]["answer"])
        w, b, g = map(float, best.split("|"))
        # ambiguity margin on the best variant
        S, Sn = score(w, b, g), score(w, b, g, True)

        def tm(M):
            top = np.argsort(-M, axis=1)[:, :20]
            s1 = M[np.arange(len(M)), top[:, 0]]
            same = (eqi[top] @ eqi[top[:, 0]][:, :, None])[:, :, 0] >= E2.ANS_EQ
            return top[:, 0], s1, s1 - np.max(np.where(same, -np.inf, M[np.arange(len(M))[:, None], top]), axis=1)
        t1, s1, mg = tm(S)
        _, sn, mgn = tm(Sn)
        right = ((eqi[t1] * teq).sum(1) >= E2.ANS_EQ) | (np.array(ids)[t1] == np.array(tgt))
        grid = []
        for t in TS:
            for dl in DELTAS:
                a, na = (s1 >= t) & (mg >= dl), (sn >= t) & (mgn >= dl)
                row = {"t": float(t), "delta": dl, "neg_accepted": float(na.mean())}
                for h, m in (("tune", tune), ("test", test)):
                    aa = a & m
                    row[h] = {"coverage": float(aa.sum() / max(1, m.sum())),
                              "wrong_answer": float((aa & ~right).sum() / max(1, aa.sum())),
                              "correct": float((aa & right).sum() / max(1, m.sum()))}
                grid.append(row)
        ok = lambda r: r["tune"]["wrong_answer"] <= 0.05 and r["neg_accepted"] <= 0.05
        op = max([r for r in grid if ok(r)], key=lambda r: r["tune"]["coverage"], default=None)
        op0 = max([r for r in grid if ok(r) and r["delta"] == 0], key=lambda r: r["tune"]["coverage"], default=None)
        out[l] = {"variants": res, "best": best, "operating_point": op, "operating_point_no_margin": op0,
                  "grid": grid}
        b0 = res["0.0|0.0|0.0"]["test"]
        bb = res[best]["test"]
        f = lambda o: (f"t={o['t']} d={o['delta']} cover {o['test']['coverage']:.3f} wrong {o['test']['wrong_answer']:.3f} "
                       f"neg {o['neg_accepted']:.3f}") if o else "none"
        log(f"{name} {l}: test answer@1 {b0['answer']:.3f} -> {bb['answer']:.3f} (w|beta|gamma {best}); "
            f"item {b0['item']:.3f}->{bb['item']:.3f} chunk {b0['chunk']:.3f}->{bb['chunk']:.3f} | op {f(op)} | no margin {f(op0)}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="BGE-M3,SEA-LION-Embed-300M,EmbeddingGemma-2")
    a = ap.parse_args()
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, neg = E.query_sets(d, nl)
    qa_ids = sorted(d["items"])
    idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    out = {}
    for name in a.models.split(","):
        out[name] = run(name, d, qs, neg, qa_ids, idx_of, eq)
        json.dump(out, open(os.path.join(D, "eval4.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
