#!/usr/bin/env python
"""Offline search mechanism: question in en/km/lo/vi -> stored answer, suggestions, section page or "not covered".
Shared by the evaluation (offline/search_eval.py, vectorised over many queries) and the demo below.

    <emb python> offline/search.py --lang km --query "..."        # after search_eval.py (index + tuned params)

Item score (one language's bank; an item = its question, paraphrases and alt_questions, all in that language):
    S(q, i) = max over i's strings of [cos(q, s) + w * lexical(q, s)] + beta * cos(q, answer_i) + gamma * cos(q, chunk_i)
    lexical = TF-IDF cosine over character 2-4-grams (works for Khmer/Lao without spaces, catches exact qualifiers).
Section score: SS(q, s) = max_{i in s} S(q, i) + lam * max_{chunk c in s} cos(q, c).
Optional cross-encoder rerank of the top RERANK_K items inside the chosen section: S += rho * sigmoid(logit).

Flow (suggestion-only; thresholds per language, tuned on odd sections by offline/search_eval.py / search_flow.py;
the measured outcomes and the reasons for this design are in out/offline/search/flow.md):
 0. off-topic gate: ft-all section score OR the in-scope classifier (offline/search_offtopic.py) below its 2% quantile
    of in-bank questions                                           -> OFF_TOPIC ("not in this guideline")
 1. section (base BGE-M3): top-1 beats top-2 by >= delta_s         -> that section; else the user picks among the top
    3 section titles, or "None of these" -> NOT_COVERED
 2. inside the section (ft-all + rerank): NEVER a single direct answer. The top 3 stored questions with DIFFERENT
    answers, then "None of these" -> the section page marked "not covered in the question bank". The answer, its
    citation and the guideline excerpt are shown only after the health worker picks a question. Why: no score
    threshold gives direct answers with <= 5% wrong (siblings differ in one qualifier); showing the matched question
    makes a wrong match visible, and the right answer is among 3 suggestions for ~90-93% of in-bank questions.
"""
import json, os, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["en", "km", "lo", "vi"]
ANS_EQ = 0.90
RERANK_K = 5


# ---------------------------------------------------------------- bank
def item_strings(r, lang, skip=()):
    """All stored wordings of an item in one language (minus `skip`, e.g. a held-out paraphrase)."""
    if lang not in r["question"]:
        return []
    out = [r["question"][lang]] + list(r["paraphrases"].get(lang, [])) + list(r.get("alt_questions", {}).get(lang, []))
    return [t for t in dict.fromkeys(out) if t and t not in skip]


def answer_groups(eqv, thr=ANS_EQ):
    """Items whose English answers mean the same (cosine >= thr) share a group id (union-find)."""
    n = len(eqv)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for s in range(0, n, 2048):
        sim = eqv[s:s + 2048] @ eqv.T
        for a, b in zip(*np.where(sim >= thr)):
            ra, rb = find(s + a), find(b)
            if ra != rb:
                parent[ra] = rb
    return np.array([find(i) for i in range(n)])


class Index:
    """One language: item strings + vectors, answer/chunk vectors, lexical model, section map."""

    def __init__(self, ids, isec, ichunk, strings, owner, pv, av, chunk_ids, cv, groups):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.ids, self.isec, self.strings, self.owner = list(ids), np.asarray(isec), strings, np.asarray(owner)
        self.pv, self.av = pv, av
        self.chunk_ids, self.cv = list(chunk_ids), cv
        cidx = {c: k for k, c in enumerate(self.chunk_ids)}
        self.ichunk = np.array([cidx[c] for c in ichunk])
        self.csec = np.array([int(c[1:3]) for c in self.chunk_ids])
        self.secs = np.unique(self.isec)
        self.groups = np.asarray(groups)
        self.vz = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True, min_df=1)
        self.P = self.vz.fit_transform(strings)

    def parts(self, qv, qtexts):
        """Per query batch: cos to every string, lexical similarity to every string, cos to every item's answer,
        cos to every chunk."""
        dense = qv @ self.pv.T
        lex = (self.vz.transform(qtexts) @ self.P.T).toarray().astype(np.float32)
        return dense, lex, qv @ self.av.T, qv @ self.cv.T

    def item_scores(self, dense, lex, ans, chk, w, beta, gamma):
        n = len(self.ids)
        out = np.full((dense.shape[0], n), -9.0, dtype=np.float32)
        np.maximum.at(out.T, self.owner, (dense + w * lex).T)
        return out + beta * ans + gamma * chk[:, self.ichunk]

    def section_scores(self, S, chk, lam):
        SI = np.stack([S[:, self.isec == s].max(1) for s in self.secs], 1)
        SP = np.stack([chk[:, self.csec == s].max(1) if (self.csec == s).any() else np.full(len(chk), -1.0)
                       for s in self.secs], 1)
        return SI + lam * SP


def in_section_ranking(S_row, idx, section, groups, k=20):
    """Top-k item indices of one section by score, the top-1 score, and its margin over the best item whose answer
    is in a different group."""
    m = np.where(idx.isec == section)[0]
    o = m[np.argsort(-S_row[m])[:k]]
    s1 = S_row[o[0]]
    diff = [S_row[j] for j in o[1:] if groups[j] != groups[o[0]]]
    return o, float(s1), float(s1 - diff[0]) if diff else 9.0


def distinct_top(o, groups, n=2):
    """First n items with pairwise different answer groups."""
    out, seen = [], set()
    for j in o:
        if groups[j] not in seen:
            out.append(j); seen.add(groups[j])
        if len(out) == n:
            break
    return out


WORD = re.compile(r"[\w'-]+", re.U)


def differing_words(questions):
    """For a disambiguating prompt: the words of each question that the others do not have (Latin-script languages;
    Khmer/Lao have no spaces, so their questions are shown whole)."""
    toks = [WORD.findall(q.lower()) for q in questions]
    out = []
    for k, t in enumerate(toks):
        others = set().union(*[set(x) for j, x in enumerate(toks) if j != k]) if len(toks) > 1 else set()
        out.append(" ".join(w for w in t if w not in others))
    return out


# ---------------------------------------------------------------- demo (single query; one model + the tau_off gate only:
# the full split-model / classifier / rerank flow is simulated in search_flow.py, its phone bundle is TODO 8)
def demo(lang, query, model_dir=None):
    import pickle
    from sentence_transformers import SentenceTransformer
    d = os.path.join(ROOT, "out", "offline", "search")
    bundle = pickle.load(open(os.path.join(d, f"index.{lang}.pkl"), "rb"))
    idx, prm, rows, titles = bundle["index"], bundle["params"], bundle["rows"], bundle["section_titles"]
    m = SentenceTransformer(model_dir or bundle["model"], cache_folder="/scratch/__USERNAME__/hf_cache/hub", device="cpu")
    qv = m.encode([query], normalize_embeddings=True)
    dense, lex, ans, chk = idx.parts(qv, [query])
    S = idx.item_scores(dense, lex, ans, chk, prm["w"], prm["beta"], prm["gamma"])
    SS = idx.section_scores(S, chk, prm["lam"])[0]
    rk = np.argsort(-SS)
    if SS[rk[0]] < prm["tau_off"]:
        print("OFF_TOPIC: this guideline does not cover the question."); return
    if SS[rk[0]] - SS[rk[1]] >= prm["delta_s"]:
        sec = idx.secs[rk[0]]
        print(f"section (auto): {titles[str(sec)]}")
    else:
        print("which topic?  " + " | ".join(f"[{k + 1}] {titles[str(idx.secs[j])]}" for k, j in enumerate(rk[:3])))
        sec = idx.secs[rk[0]]
        print(f"   (demo: taking [1])")
    o, _, _ = in_section_ranking(S[0], idx, sec, idx.groups)
    top = distinct_top(o, idx.groups, 3)
    qs = [rows[idx.ids[j]]["question"].get(lang, "") for j in top]
    print("did you mean:")
    for k, (q, dw) in enumerate(zip(qs, differing_words(qs))):
        print(f"   [{k + 1}] {q}" + (f"   ({dw})" if dw and lang in ("en", "vi") else ""))
    print(f"   [{len(qs) + 1}] None of these -> section page (not covered in the question bank)")
    # picked item k -> rows[idx.ids[top[k]]]["answer"][lang] + citation + excerpt


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--query", required=True)
    a = ap.parse_args()
    demo(a.lang, a.query)
