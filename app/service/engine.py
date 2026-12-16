"""English search engine for the online service. CPU only, no neural models (step 1).

Same structure as the offline search (offline/search.py in the team repo), with lexical similarity in place of
BGE-M3 so it runs on a small server:

    item score     S(q, i)  = max over i's wordings s of lex(q, s) + beta * lex(q, answer_i) + gamma * lex(q, chunk_i)
    section score  SS(q, s) = max over items i in s of S(q, i) + lam * max over chunks c in s of lex(q, c)
    lex = a * word TF-IDF cosine (1-2 grams) + (1 - a) * character TF-IDF cosine (char_wb 3-5)

Step 2 (dense mode, when data/dense/ has vectors): the team's formula with BGE-M3 cosine in place of lex,
    S(q, i)  = max over wordings of cos(q, s) + beta * cos(q, answer_i) + gamma * cos(q, chunk_i)
    SS(q, s) = max over items of S + lam * max over chunks of cos(q, c)
and bge-reranker-v2-m3 on the top 5 items of the chosen section (S += rho * sigmoid), as in offline/search_eval.py.
Default dense weights are the team's tuned English values for base BGE-M3 + rerank (results.base.json, rerank_qa).
"""
import json
import os
import re
from collections import defaultdict

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from . import text as T

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
DEFAULT_PARAMS = {"a": 0.5, "beta": 0.2, "gamma": 0.1, "lam": 0.5, "nb": 0.0, "delta_s": 0.08, "tau_clf": 0.5,
                  "tau_ss": 0.0, "answer_eq": 0.9}
# team repo, out/offline/search/results.base.json, en, rerank_qa (tuned on odd sections)
DENSE_PARAMS = {"beta": 0.4, "gamma": 0.2, "lam": 1.0, "delta_s": 0.13, "tau_ss": 1.4228, "rho": 2.0, "rerank_k": 5,
                "tau_clf": 0.0}
try:   # the corpus build copies the team's latest tuned values (data/corpus/team_params_en.json)
    with open(os.path.join(DATA, "corpus", "team_params_en.json")) as _f:
        DENSE_PARAMS.update({k: v for k, v in json.load(_f).items() if k in ("beta", "gamma", "lam", "delta_s", "tau_ss",
                                                                              "rho")})
except (OSError, ValueError):
    pass
# A question that asks for a number (dose, target, duration ...) prefers stored answers that contain one.
NUM_INTENT = re.compile(r"\b(dose|dosage|doses|dosing|how much|how many|how long|how often|mg|mcg|ml|target|goal|"
                        r"level|rate|threshold|duration|interval|maximum|max|minimum|cut-?off|value|when to repeat)\b")
HAS_NUM = re.compile(r"\d")
STOP = {"a", "an", "the", "of", "in", "on", "for", "to", "and", "or", "is", "are", "what", "which", "how", "should",
        "be", "with", "do", "does", "i", "my", "me", "we", "this", "that", "it", "can", "when", "who", "patient",
        "patients", "guideline", "according"}


def rj(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def load_corpus(data_dir=DATA):
    chunks = rj(os.path.join(data_dir, "corpus", "chunks.jsonl"))
    bank = rj(os.path.join(data_dir, "corpus", "bank.jsonl"))
    with open(os.path.join(data_dir, "corpus", "sections.json"), encoding="utf-8") as f:
        sections = {int(k): v for k, v in json.load(f).items()}
    return chunks, bank, sections


def chunk_text(c, sections):
    """The text a chunk is searched (and embedded) by: section title, subsection, chunk text."""
    return f"{sections[c['section']]['title']['en']}. {c.get('subsection', '')}. {c['text'].get('en', '')}"


def wordings(r, lang="en", skip=()):
    out = [r["question"].get(lang)] + list(r.get("paraphrases", {}).get(lang, [])) + \
        list(r.get("alt_questions", {}).get(lang, []))
    return [t for t in dict.fromkeys(out) if t and t not in skip]


class Engine:
    def __init__(self, chunks, bank, sections, params=None, skip=None, lang="en", gate_negatives=None, dense=None):
        skip = skip or {}   # qa_id -> wordings to leave out (held-out test queries)
        self.lang = lang
        self.dense = dense
        self.mode = "dense" if dense is not None else "lex"
        base = dict(DEFAULT_PARAMS, **DENSE_PARAMS) if dense is not None else dict(DEFAULT_PARAMS)
        self.p = dict(base, **(params or {}))
        self.chunks, self.sections = chunks, sections
        self.cidx = {c["chunk_id"]: k for k, c in enumerate(chunks)}
        self.bank = [r for r in bank if r["question"].get(lang)]
        self.qidx = {r["qa_id"]: k for k, r in enumerate(self.bank)}
        self.isec = np.array([r["section"] for r in self.bank])
        self.ichunk = np.array([self.cidx[r["chunk_id"]] for r in self.bank])
        self.csec = np.array([c["section"] for c in chunks])
        self.secs = np.array(sorted(sections))

        strings, owner = [], []
        for k, r in enumerate(self.bank):
            for s in wordings(r, lang, skip.get(r["qa_id"], ())):
                strings.append(s)
                owner.append(k)
        self.strings, self.owner = strings, np.array(owner)
        assert len(set(owner)) == len(self.bank), "every item needs at least one wording"
        self.starts = np.r_[0, np.flatnonzero(np.diff(self.owner)) + 1]   # wordings are stored item by item
        self.answers = [r["answer"].get(lang, r["answer"]["en"]) for r in self.bank]
        self.ctexts = [self._chunk_text(c) for c in chunks]

        corpus = [T.expand(s) for s in strings] + [T.norm(a) for a in self.answers] + [T.norm(c) for c in self.ctexts]
        self.vw = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=1,
                                  token_pattern=r"(?u)\b[\w][\w.\-/%]*\b", stop_words=sorted(STOP))
        self.vc = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)
        self.vw.fit(corpus)
        self.vc.fit(corpus)
        es = [T.expand(s) for s in strings]
        self.Sw, self.Sc = self.vw.transform(es), self.vc.transform(es)
        na = [T.norm(a) for a in self.answers]
        self.Aw = self.vw.transform(na)
        nc = [T.norm(c) for c in self.ctexts]
        self.Cw, self.Cc = self.vw.transform(nc), self.vc.transform(nc)
        self.groups = self._answer_groups()
        self.has_num = np.array([bool(HAS_NUM.search(a)) for a in self.answers], dtype=np.float32)
        self.gate = self._train_gate(gate_negatives) if gate_negatives else None
        if dense is not None:
            self.Pv, self.Av, self.Cv = dense.vec(strings), dense.vec(self.answers), dense.vec(self.ctexts)

    # ------------------------------------------------------------------ index pieces
    def _chunk_text(self, c):
        return chunk_text(c, self.sections)

    def _answer_groups(self):
        """Items with the same answer (answer TF-IDF cosine >= answer_eq AND the same numbers) share a group."""
        n = len(self.bank)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        nums = [T.numbers(a) for a in self.answers]
        sim = (self.Aw @ self.Aw.T).tocoo()
        for i, j, v in zip(sim.row, sim.col, sim.data):
            if i < j and v >= self.p["answer_eq"] and nums[i] == nums[j]:
                ri, rj_ = find(i), find(j)
                if ri != rj_:
                    parent[ri] = rj_
        return np.array([find(i) for i in range(n)])

    def _features(self, texts):
        e = [T.expand(t) for t in texts]
        return sparse.hstack([self.vw.transform(e), self.vc.transform(e)]).tocsr()

    def _train_gate(self, negatives):
        """In-scope classifier: bank wordings + chunk sentences (in scope) vs synthetic out-of-scope questions."""
        pos = list(self.strings) + [t[:400] for t in self.ctexts]
        X = sparse.vstack([self._features(pos), self._features(negatives)])
        y = np.r_[np.ones(len(pos)), np.zeros(len(negatives))]
        clf = LogisticRegression(C=4.0, max_iter=2000, class_weight="balanced")
        clf.fit(X, y)
        return clf

    # ------------------------------------------------------------------ scoring
    def raw(self, queries):
        """Per-query similarity parts, reused across parameter settings (the tuning grid)."""
        e = [T.expand(q) for q in queries]
        qw, qc = self.vw.transform(e), self.vc.transform(e)
        return {
            "sw": (qw @ self.Sw.T).toarray().astype(np.float32),
            "sc": (qc @ self.Sc.T).toarray().astype(np.float32),
            "ans": (qw @ self.Aw.T).toarray().astype(np.float32),
            "cw": (qw @ self.Cw.T).toarray().astype(np.float32),
            "cc": (qc @ self.Cc.T).toarray().astype(np.float32),
            "intent": self.num_intent(queries),
            **(self.dense_raw(queries) if self.dense is not None else {}),
        }

    def dense_raw(self, queries, qv=None):
        qv = self.dense.encode(queries) if qv is None else qv
        return {"dw": qv @ self.Pv.T, "dans": qv @ self.Av.T, "dc": qv @ self.Cv.T}

    def dense_item_scores(self, R, beta, gamma):
        S = np.maximum.reduceat(R["dw"], self.starts, axis=1) + beta * R["dans"] + gamma * R["dc"][:, self.ichunk]
        return S, R["dc"]

    def item_lex(self, R, a):
        """Best wording similarity per item."""
        return np.maximum.reduceat(a * R["sw"] + (1 - a) * R["sc"], self.starts, axis=1)

    def num_intent(self, queries):
        return np.array([bool(NUM_INTENT.search(T.norm(q))) for q in queries], dtype=np.float32)

    def item_scores(self, R, a, beta, gamma, nb=0.0):
        chunk = a * R["cw"] + (1 - a) * R["cc"]
        S = self.item_lex(R, a) + beta * R["ans"] + gamma * chunk[:, self.ichunk]
        if nb and "intent" in R:
            S = S + nb * R["intent"][:, None] * self.has_num[None, :]
        return S, chunk

    def section_scores(self, S, chunk, lam):
        SI = np.stack([S[:, self.isec == s].max(1) if (self.isec == s).any() else np.full(len(S), -1.0)
                       for s in self.secs], 1)
        SP = np.stack([chunk[:, self.csec == s].max(1) for s in self.secs], 1)
        return SI + lam * SP

    def scores(self, queries, p=None):
        p = p or self.p
        R = self.raw(queries)
        if self.mode == "dense":
            S, chunk = self.dense_item_scores(R, p["beta"], p["gamma"])
        else:
            S, chunk = self.item_scores(R, p["a"], p["beta"], p["gamma"], p.get("nb", 0.0))
        return S, chunk, self.section_scores(S, chunk, p["lam"])

    def rerank_in_section(self, query, S_row, section):
        """Cross-encoder on the top rerank_k items of the section (question + answer), as the offline team."""
        if self.mode != "dense" or not self.p.get("rho"):
            return S_row
        m = np.where(self.isec == section)[0]
        top = m[np.argsort(-S_row[m])[: int(self.p.get("rerank_k", 5))]]
        cands = [self.bank[j]["question"][self.lang] + "\n" + self.answers[j] for j in top]
        S_row = S_row.copy()
        S_row[top] += self.p["rho"] * self.dense.rerank(query, cands)
        return S_row

    def in_scope_prob(self, queries):
        if self.gate is None:
            return np.ones(len(queries))
        return self.gate.predict_proba(self._features(queries))[:, 1]

    # ------------------------------------------------------------------ flow pieces
    def top_items(self, S_row, section, n=3):
        """First n items of a section by score, with pairwise different answers."""
        m = np.where(self.isec == section)[0]
        out, seen = [], set()
        for j in m[np.argsort(-S_row[m])]:
            if self.groups[j] not in seen:
                out.append(int(j))
                seen.add(self.groups[j])
            if len(out) == n:
                break
        return out

    def top_chunks(self, chunk_row, section, n=3):
        m = np.where(self.csec == section)[0]
        return [int(j) for j in m[np.argsort(-chunk_row[m])[:n]]]

    def lookalikes(self, k, n=3, min_sim=0.55):
        """Items in OTHER sections whose question reads almost the same but whose answer differs: shown as
        'Not this situation?' on an answer card."""
        q = self.vw.transform([T.expand(self.bank[k]["question"][self.lang])])
        sims = (q @ self.Sw.T).toarray()[0]
        best = defaultdict(float)
        for s, o in zip(sims, self.owner):
            if s > best[o]:
                best[o] = s
        cand = sorted(((v, o) for o, v in best.items() if v >= min_sim and self.isec[o] != self.isec[k]
                       and self.groups[o] != self.groups[k]), reverse=True)
        out, secs = [], set()
        for v, o in cand:
            if self.isec[o] not in secs:
                out.append(int(o))
                secs.add(self.isec[o])
            if len(out) == n:
                break
        return out
