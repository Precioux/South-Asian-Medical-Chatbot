#!/usr/bin/env python
"""How a health worker's question reaches a stored answer on the phone. Nothing is generated on the phone: each
language searches only its own bank, with small models.

  0. Gate. The question is rejected as out of scope ("this guideline does not cover it") when the fine-tuned model's
     best section score or a logistic classifier on its embedding is below its threshold (set so that 2% of in-scope
     questions are rejected).
  1. Sections. Base BGE-M3 scores the 51 sections and the 3 best are shown; the health worker picks one.
  2. Inside the section. BGE-M3 fine-tuned on the bank (ft-all) ranks the section's items, bge-reranker-v2-m3
     re-scores the top 5 (query vs question + answer), and the 3 best with different answers are shown, then "None of
     these", which opens the section page. There is never a single direct answer: no score threshold gave direct
     answers with <= 5% wrong, and showing the matched question makes a wrong match visible before a dose is read.

Scores, per language (an item's strings = its question, paraphrases and merged alternatives in that language):
  item     S(q, i) = max over strings s of [cos(q, s) + w * lex(q, s)] + beta * cos(q, answer) + gamma * cos(q, chunk)
           lex = TF-IDF cosine over character 2-4-grams (Khmer and Lao have no spaces)
  section  SS(q, sec) = max over items of S + lam * max over the section's chunks of cos(q, chunk)
  rerank   S += rho * reranker probability, for the top 5 items inside the section
Weights per language come from search/evaluate.py (tuned on odd sections): the section step for "right section among 3",
the inside step for the right answer.

    <emb python> -m offline.search.searcher --lang km --query "..."        (after search/evaluate.py)
"""
import argparse, os, pickle

import numpy as np

from offline.common import (ALL_LANGS, QA, SEARCH, CHUNKS, encode, load_embedder, load_reranker, read_json, read_jsonl,
                    rerank_scores, section_of)

ANS_EQ = 0.90                 # English answers this similar count as the same answer
RERANK_K = 5
SHOWN = 3


def item_strings(r, lang, skip=()):
    """Every stored wording of an item in one language, minus `skip` (a held-out test paraphrase)."""
    if lang not in r["question"]:
        return []
    out = [r["question"][lang], *r["paraphrases"].get(lang, []), *r.get("alt_questions", {}).get(lang, [])]
    return [t for t in dict.fromkeys(out) if t and t not in skip]


def answer_groups(eqv, thr=ANS_EQ):
    """Items whose English answers have cosine >= thr share a group id (union-find): two items of one group are never
    shown together, and either counts as right."""
    parent = list(range(len(eqv)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for s in range(0, len(eqv), 2048):
        for a, b in zip(*np.where(eqv[s:s + 2048] @ eqv.T >= thr)):
            ra, rb = find(s + a), find(b)
            if ra != rb:
                parent[ra] = rb
    return np.array([find(i) for i in range(len(eqv))])


class Index:
    """One language's bank for one embedding model: item strings, answer and chunk vectors, the lexical model."""

    def __init__(self, ids, ichunk, strings, owner, pv, av, chunk_ids, cv, groups):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.ids, self.owner, self.pv, self.av, self.cv = list(ids), np.asarray(owner), pv, av, cv
        self.chunk_ids = list(chunk_ids)
        cpos = {c: k for k, c in enumerate(self.chunk_ids)}
        self.ichunk = np.array([cpos[c] for c in ichunk])
        self.isec = np.array([section_of(c) for c in ichunk])
        self.csec = np.array([section_of(c) for c in self.chunk_ids])
        self.secs = np.unique(self.isec)
        self.groups = np.asarray(groups)
        self.vz = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self.P = self.vz.fit_transform(strings)

    def parts(self, qv, texts):
        """cos to every string, lexical similarity to every string, cos to every answer, cos to every chunk."""
        lex = (self.vz.transform(texts) @ self.P.T).toarray().astype(np.float32)
        return qv @ self.pv.T, lex, qv @ self.av.T, qv @ self.cv.T

    def item_scores(self, parts, w, beta, gamma):
        dense, lex, ans, chk = parts
        S = np.full((dense.shape[0], len(self.ids)), -9.0, dtype=np.float32)
        np.maximum.at(S.T, self.owner, (dense + w * lex).T)
        return S + beta * ans + gamma * chk[:, self.ichunk]

    def section_scores(self, S, chk, lam):
        best_item = np.stack([S[:, self.isec == s].max(1) for s in self.secs], 1)
        best_chunk = np.stack([chk[:, self.csec == s].max(1) if (self.csec == s).any() else np.full(len(chk), -1.0)
                               for s in self.secs], 1)
        return best_item + lam * best_chunk

    def top_sections(self, SS, n=SHOWN):
        return self.secs[np.argsort(-SS, axis=-1)[..., :n]]

    def ranked(self, row, section):
        items = np.where(self.isec == section)[0]
        return items[np.argsort(-row[items], kind="stable")]

    def suggestions(self, row, section, rerank=None, rho=0.0):
        """Item indices shown inside `section`: the top RERANK_K by score get rho * rerank(indices) added, then the
        first SHOWN with different answers."""
        order = self.ranked(row, section)
        if rerank is not None and rho:
            row = row.copy()
            top = order[:RERANK_K]
            row[top] += rho * np.asarray(rerank(top), dtype=np.float32)
            order = self.ranked(row, section)
        shown, seen = [], set()
        for j in order:
            if self.groups[j] not in seen:
                shown.append(j)
                seen.add(self.groups[j])
            if len(shown) == SHOWN:
                break
        return shown


def build_index(model, rows, chunks, lang, groups):
    """Index of the whole bank (deployment, expert test); `groups` aligned with `rows`."""
    keep = [k for k, r in enumerate(rows) if item_strings(r, lang)]
    strings, owner = [], []
    for n, k in enumerate(keep):
        ss = item_strings(rows[k], lang)
        strings += ss
        owner += [n] * len(ss)
    return Index([rows[k]["qa_id"] for k in keep], [rows[k]["chunk_id"] for k in keep], strings, owner,
                 encode(model, strings), encode(model, [rows[k]["answer"].get(lang) or rows[k]["answer"]["en"] for k in keep]),
                 [c["chunk_id"] for c in chunks], encode(model, [c.get(f"text_{lang}") or c["text_en"] for c in chunks], bs=32),
                 np.asarray(groups)[keep])


def candidate_text(r, lang):
    """What the reranker reads for an item: its question and answer in the query language."""
    return r["question"].get(lang, r["question"]["en"]) + "\n" + r["answer"].get(lang, r["answer"]["en"])


class Searcher:
    """The phone's flow for one language, on the whole bank, with the tuned weights in search/params.json."""

    def __init__(self, lang, rows, chunks, base, ft, reranker, params, clf, groups):
        self.lang, self.p, self.clf = lang, params[lang], clf
        self.base, self.ft, self.ce = base, ft, reranker
        self.rows = {r["qa_id"]: r for r in rows}
        self.ib = build_index(base, rows, chunks, lang, groups)
        self.if_ = build_index(ft, rows, chunks, lang, groups)

    def __call__(self, query, section=None):
        """-> (off_topic, top 3 sections, qa_ids shown inside `section`, default: the first of the 3)."""
        ps, pi, g = self.p["section"], self.p["inside"], self.p["gate"]
        qb, qf = encode(self.base, [query]), encode(self.ft, [query])
        parts_b, parts_f = self.ib.parts(qb, [query]), self.if_.parts(qf, [query])
        SS = self.ib.section_scores(self.ib.item_scores(parts_b, ps["w"], ps["beta"], ps["gamma"]), parts_b[3], ps["lam"])
        S = self.if_.item_scores(parts_f, pi["w"], pi["beta"], pi["gamma"])
        ft_sec = self.if_.section_scores(S, parts_f[3], pi["lam"]).max()
        off = ft_sec <= g["ft_sec"] or self.clf.decision_function(qf)[0] <= g["clf"]
        sections = [int(s) for s in self.ib.top_sections(SS[0])]
        rerank = lambda js: rerank_scores(self.ce, [(query, candidate_text(self.rows[self.if_.ids[j]], self.lang)) for j in js])
        shown = self.if_.suggestions(S[0], sections[0] if section is None else section, rerank, pi["rho"])
        return bool(off), sections, [self.if_.ids[j] for j in shown]


def load_models(rows):
    """What every language's Searcher shares: both embedders, the reranker, the tuned weights, the gate classifier and
    the answer groups."""
    base = load_embedder()
    return {"base": base, "ft": load_embedder(os.path.join(SEARCH, "model.ft-all")), "reranker": load_reranker(),
            "params": read_json(os.path.join(SEARCH, "params.json")),
            "clf": pickle.load(open(os.path.join(SEARCH, "gate_clf.pkl"), "rb")),
            "groups": answer_groups(encode(base, [r["answer"]["en"] for r in rows]))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lang", default="en", choices=ALL_LANGS)
    ap.add_argument("--query", required=True)
    a = ap.parse_args()
    rows, chunks = read_jsonl(QA), read_jsonl(CHUNKS)
    s = Searcher(a.lang, rows, chunks, **load_models(rows))
    off, sections, shown = s(a.query)
    titles = {c["section_number"]: c["section_title"] for c in chunks}
    if off:
        print("(the gate would say: not covered by this guideline)")
    print("sections: " + " | ".join(f"[{k + 1}] {titles[x]}" for k, x in enumerate(sections)))
    print(f"inside [1] {titles[sections[0]]}:")
    for k, q in enumerate(shown):
        print(f"  [{k + 1}] {s.rows[q]['question'].get(a.lang, s.rows[q]['question']['en'])}")
    print(f"  [{len(shown) + 1}] None of these -> section page")


if __name__ == "__main__":
    main()
