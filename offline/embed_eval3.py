#!/usr/bin/env python
"""Third pass: ambiguity margin + duplicate audit (saved vectors, CPU).   <emb python> offline/embed_eval3.py

eval2 showed that a score threshold rejects the negatives (<= 3.5% accepted from t = 0.80) but cannot remove wrong
answers: even at score 1.0 (an identical question string) the top item is wrong-chunk 24% of the time, because the
bank holds the same or near-identical questions with different answers (duplicates across overlapping chunks, close
siblings such as "very high-risk" vs "intermediate-risk NSTEMI").

1. Duplicate audit: pairs of items whose English questions are near-identical (BGE-M3 cosine >= 0.95), split into
   same answer (answer cosine >= 0.90: redundant, merge) and different answer (ambiguous: needs disambiguation).
2. Margin rule at match time: answer only if top1 >= t AND top1 - (best item whose answer differs from top1's) >= delta;
   otherwise fall back to showing the passage. Grid over t and delta; operating point = highest coverage with
   wrong answers <= 5% and negatives accepted <= 5%; reported on both halves of the sections (tune odd, test even).
"""
import json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed_eval as E  # noqa: E402
import embed_eval2 as E2  # noqa: E402

D = E.D
K = 20
TS = np.round(np.arange(0.60, 0.981, 0.01), 2)
DELTAS = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12]


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def duplicates(d, eq, idx_of):
    qa = {json.loads(l)["qa_id"]: json.loads(l) for l in open(E.QA, encoding="utf-8")}
    ids = sorted(qa)
    m = E.load_model("BGE-M3")
    qv = E.encode(m, "BGE-M3", [qa[q]["question"]["en"] for q in ids])
    S = qv @ qv.T
    np.fill_diagonal(S, 0)
    i, j = np.where(np.triu(S >= 0.95))
    same = [(ids[a], ids[b]) for a, b in zip(i, j) if float(eq[idx_of[ids[a]]] @ eq[idx_of[ids[b]]]) >= E2.ANS_EQ]
    diff = [(ids[a], ids[b]) for a, b in zip(i, j) if float(eq[idx_of[ids[a]]] @ eq[idx_of[ids[b]]]) < E2.ANS_EQ]
    cross = sum(qa[a]["chunk_id"] != qa[b]["chunk_id"] for a, b in same + diff)
    ex = [{"q1": qa[a]["question"]["en"], "a1": qa[a]["answer"]["en"][:160], "c1": qa[a]["chunk_id"],
           "q2": qa[b]["question"]["en"], "a2": qa[b]["answer"]["en"][:160], "c2": qa[b]["chunk_id"]} for a, b in diff[:12]]
    items_in = len({x for p in same + diff for x in p})
    return {"pairs": len(i), "same_answer_pairs": len(same), "different_answer_pairs": len(diff),
            "cross_chunk_pairs": int(cross), "items_involved": items_in, "examples_different": ex}


def margin_eval(d, qs, neg, vec, l, eq, idx_of, w):
    items = d["items"]
    ids = sorted({q for q, _ in d["strings"][l]})
    col = {q: i for i, q in enumerate(ids)}
    owner = np.array([col[q] for q, _ in d["strings"][l]])
    P, Q, N = E2.lexical([t for _, t in d["strings"][l]], [t for _, _, t in qs[l]], neg[l])
    S = E2.item_max(vec[f"q_{l}"] @ vec[f"pool_{l}"].T + w * (Q @ P.T).toarray().astype(np.float32), owner, len(ids))
    Sn = E2.item_max(vec[f"neg_{l}"] @ vec[f"pool_{l}"].T + w * (N @ P.T).toarray().astype(np.float32), owner, len(ids))
    eqi = eq[[idx_of[q] for q in ids]]                                        # answer vectors in pool order

    def top_and_margin(M):
        top = np.argsort(-M, axis=1)[:, :K]
        s1 = M[np.arange(len(M)), top[:, 0]]
        same = (eqi[top] @ eqi[top[:, 0]][:, :, None])[:, :, 0] >= E2.ANS_EQ  # [Q, K]: answer equivalent to top1
        comp = np.where(same, -np.inf, M[np.arange(len(M))[:, None], top])
        return top[:, 0], s1, s1 - np.max(comp, axis=1)                       # margin = inf if all K are equivalent
    pos = [k for k, q in enumerate(qs[l]) if q[0] in ("paraphrase", "nllb") and items[q[1]]["pool"]]
    t1, s1, mg = top_and_margin(S[pos])
    _, sn, mgn = top_and_margin(Sn)
    tgt = [qs[l][k][1] for k in pos]
    right = np.array([ids[g] == t or float(eqi[g] @ eq[idx_of[t]]) >= E2.ANS_EQ for g, t in zip(t1, tgt)])
    sec = np.array([items[t]["section"] for t in tgt])
    grid = []
    for t in TS:
        for dl in DELTAS:
            a = (s1 >= t) & (mg >= dl)
            na = (sn >= t) & (mgn >= dl)
            row = {"t": float(t), "delta": dl}
            for h, msk in (("all", np.ones_like(a)), ("tune", sec % 2 == 1), ("test", sec % 2 == 0)):
                aa = a & msk
                row[h] = {"coverage": float(aa.sum() / max(1, msk.sum())),
                          "wrong_answer": float((aa & ~right).sum() / max(1, aa.sum())),
                          "correct_answered": float((aa & right).sum() / max(1, msk.sum()))}
            row["neg_accepted"] = float(na.mean())
            grid.append(row)
    ok = lambda r, h: r[h]["wrong_answer"] <= 0.05 and r["neg_accepted"] <= 0.05
    best_tune = max([r for r in grid if ok(r, "tune")], key=lambda r: r["tune"]["coverage"], default=None)
    best_nomargin = max([r for r in grid if r["delta"] == 0 and ok(r, "tune")], key=lambda r: r["tune"]["coverage"], default=None)
    return {"grid": grid, "operating_point": best_tune, "operating_point_no_margin": best_nomargin,
            "answer@1": float(right.mean())}


def main():
    d = json.load(open(os.path.join(D, "data.json"), encoding="utf-8"))
    nl = json.load(open(os.path.join(D, "nllb.json"), encoding="utf-8"))
    qs, neg = E.query_sets(d, nl)
    qa_ids = sorted(d["items"])
    idx_of = {q: i for i, q in enumerate(qa_ids)}
    eq = np.load(os.path.join(D, "answers.BGE-M3.npy"))
    out = {"duplicates": duplicates(d, eq, idx_of)}
    log(f"duplicates: {({k: v for k, v in out['duplicates'].items() if k != 'examples_different'})}")
    e2 = json.load(open(os.path.join(D, "eval2.json")))
    for name in ("BGE-M3", "SEA-LION-Embed-300M", "EmbeddingGemma-2"):
        vec = dict(np.load(os.path.join(D, f"vec.{name}.npz")))
        out[name] = {}
        for l in E.LANGS:
            w = e2.get(name, {}).get(l, {}).get("best_w", 0.0)
            r = margin_eval(d, qs, neg, vec, l, eq, idx_of, w)
            r["w"] = w
            out[name][l] = r
            op, op0 = r["operating_point"], r["operating_point_no_margin"]
            f = lambda o: (f"t={o['t']} delta={o['delta']} coverage tune {o['tune']['coverage']:.3f} / test "
                           f"{o['test']['coverage']:.3f}, wrong test {o['test']['wrong_answer']:.3f}, neg {o['neg_accepted']:.3f}") if o else "none"
            log(f"{name} {l}: with margin: {f(op)} | no margin: {f(op0)}")
        json.dump(out, open(os.path.join(D, "eval3.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
