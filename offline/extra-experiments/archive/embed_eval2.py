#!/usr/bin/env python
"""Second pass of the embedder / search evaluation (after offline/embed_eval.py), on the saved vectors.
    <emb python> offline/embed_eval2.py          -> out/offline/embed/eval2.json, out/offline/embed/report.md

Why: the first pass scored "same item" only. Chunks overlap (~40 tokens), so neighbouring chunks generated
near-identical questions, and many "misses" return an item with the same answer; the threshold rule (<=2% wrong item)
had no solution. This pass adds:
  right answer   top-1 is the item, or an item whose English answer means the same (BGE-M3 cosine of the English
                 answers >= ANS_EQ). This is what a user sees.
  hybrid search  dense cosine + w x lexical cosine (TF-IDF over character 2-4-grams: works for Khmer / Lao without
                 spaces, catches exact qualifiers such as "very high" vs "intermediate"). w is chosen on half of the
                 sections (odd section numbers) and reported on the other half (even).
  curves         per threshold t on the top-1 score: coverage of positives, wrong answers among answered, wrong
                 citation (other chunk) among answered, negatives accepted. Operating point: highest coverage with
                 wrong answers <= TARGET_WRONG and negatives accepted <= TARGET_NEG.
"""
import json, os, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E  # noqa: E402

D = E.D
ANS_EQ = 0.90
TARGET_WRONG, TARGET_NEG = 0.05, 0.05
WEIGHTS = [0.0, 0.1, 0.2, 0.3, 0.5, 0.8]


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def answer_vectors(qa_ids):
    p = os.path.join(D, "answers.BGE-M3.npy")
    if os.path.exists(p):
        return np.load(p)
    qa = {json.loads(l)["qa_id"]: json.loads(l) for l in open(E.QA, encoding="utf-8")}
    m = E.load_model("BGE-M3")
    v = E.encode(m, "BGE-M3", [qa[q]["answer"]["en"] for q in qa_ids])
    np.save(p, v)
    return v


def lexical(pool_texts, query_texts, neg_texts):
    from sklearn.feature_extraction.text import TfidfVectorizer
    vz = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=1)
    P = vz.fit_transform(pool_texts)
    return P, vz.transform(query_texts), vz.transform(neg_texts)


def item_max(S, owner, n_items):
    out = np.full((S.shape[0], n_items), -1.0, dtype=np.float32)
    np.maximum.at(out.T, owner, S.T)
    return out


def run_lang(d, qs, neg, vec, l, eq, idx_of, w_grid):
    items = d["items"]
    ids = sorted({q for q, _ in d["strings"][l]})
    col = {q: i for i, q in enumerate(ids)}
    owner = np.array([col[q] for q, _ in d["strings"][l]])
    dense_q = vec[f"q_{l}"] @ vec[f"pool_{l}"].T
    dense_n = vec[f"neg_{l}"] @ vec[f"pool_{l}"].T
    P, Q, N = lexical([t for _, t in d["strings"][l]], [t for _, _, t in qs[l]], neg[l])
    lex_q = (Q @ P.T).toarray().astype(np.float32)
    lex_n = (N @ P.T).toarray().astype(np.float32)
    pos = [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]]
    held = [k for k, q in enumerate(qs[l]) if not items[q[1]]["pool"]]
    sec = np.array([items[qs[l][k][1]]["section"] for k in pos])
    res = {}
    for w in w_grid:
        S = item_max(dense_q + w * lex_q, owner, len(ids))
        Sn = item_max(dense_n + w * lex_n, owner, len(ids)).max(1)
        top = S.argmax(1)
        score = S[np.arange(len(S)), top]
        tgt = [qs[l][k][1] for k in pos]
        got = [ids[top[k]] for k in pos]
        right_item = np.array([g == t for g, t in zip(got, tgt)])
        right_ans = np.array([g == t or float(eq[idx_of[g]] @ eq[idx_of[t]]) >= ANS_EQ for g, t in zip(got, tgt)])
        right_chunk = np.array([items[g]["chunk"] == items[t]["chunk"] for g, t in zip(got, tgt)])
        right_sec = np.array([items[g]["section"] == items[t]["section"] for g, t in zip(got, tgt)])
        ps = score[pos]
        h_chunk = np.mean([items[ids[top[k]]]["chunk"] == items[qs[l][k][1]]["chunk"] for k in held])
        h_sec = np.mean([items[ids[top[k]]]["section"] == items[qs[l][k][1]]["section"] for k in held])
        r = {"item@1": float(right_item.mean()), "answer@1": float(right_ans.mean()), "chunk@1": float(right_chunk.mean()),
             "section@1": float(right_sec.mean()), "heldout_chunk@1": float(h_chunk), "heldout_section@1": float(h_sec),
             "by_half": {h: float(right_ans[(sec % 2) == (1 if h == "tune" else 0)].mean()) for h in ("tune", "test")}}
        curve, best = [], None
        for t in np.round(np.arange(0.30, 1.001, 0.01), 2):
            a = ps >= t
            n = max(1, a.sum())
            row = {"t": float(t), "coverage": float(a.mean()), "wrong_answer": float((a & ~right_ans).sum() / n),
                   "wrong_citation": float((a & ~right_chunk).sum() / n), "neg_accepted": float((Sn >= t).mean()),
                   "correct_answered": float((a & right_ans).mean())}
            curve.append(row)
            if best is None and row["wrong_answer"] <= TARGET_WRONG and row["neg_accepted"] <= TARGET_NEG:
                best = row
        r["curve"], r["operating_point"] = curve, best
        res[str(w)] = r
    return res


def main():
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, neg = E.query_sets(d, nl)
    qa_ids = sorted(d["items"])
    idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = answer_vectors(qa_ids)
    out = {}
    for name in E.MODELS:
        p = os.path.join(D, f"vec.{name}.npz")
        if not os.path.exists(p):
            continue
        vec = dict(np.load(p))
        out[name] = {}
        for l in E.LANGS:
            out[name][l] = run_lang(d, qs, neg, vec, l, eq, idx_of, WEIGHTS)
            best_w = max(WEIGHTS, key=lambda w: out[name][l][str(w)]["by_half"]["tune"])
            out[name][l]["best_w"] = best_w
            r0, rb = out[name][l]["0.0"], out[name][l][str(best_w)]
            log(f"{name} {l}: answer@1 dense {r0['answer@1']:.3f} -> hybrid(w={best_w}) {rb['answer@1']:.3f} "
                f"(test half {r0['by_half']['test']:.3f} -> {rb['by_half']['test']:.3f}); op {rb['operating_point']}")
        json.dump(out, open(os.path.join(D, "eval2.json"), "w"), indent=0)
    log("wrote eval2.json")


if __name__ == "__main__":
    main()
