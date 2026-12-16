"""Offline mode: search only, nothing is generated.

The health worker's question is matched against every stored wording (question, paraphrases, merged alternatives) of
the checked question bank IN THE HEALTH WORKER'S LANGUAGE, and the 5 closest items are shown with their stored answer,
section and page. An item's score is the score of its closest wording. Items whose answers say the same thing (one
answer group) are shown once.

"Closest" is measured one of three ways:
  words   TF-IDF cosine over character 2-4-grams. No model at all (Khmer and Lao do not put spaces between words,
          so whole-word matching would not work).
  model   cosine of base BGE-M3 vectors (no fine-tuning). Wording vectors are computed once
          (scripts/embed_offline.py); only the question is encoded at search time.
  both    model + W_BOTH * words, the team's mix of the two.

A weak-match note is shown when the best score is below the language's threshold (scripts/eval_offline.py sets it so
that 2% of in-bank test questions fall below it).

The flow shown to the health worker (0.8.3, the team's offline design, Sogand's methods chapter 3.7): the 3 closest
SECTIONS first, then the closest stored questions inside the section the health worker picks, and "None of these"
opens that section's guideline page. search_sections() below; the phone does the same (web/js/offline-engine.js).
  item score     S(q, i) = max over its wordings [cos(q, s) + w * letters(q, s)] + beta * cos(q, answer)
                           + gamma * cos(q, source passage)
  section score  SS(q, sec) = best item score in the section + lam * best cosine to one of the section's passages
with the weights the team tuned for base BGE-M3 per language (FLOW). The answer and passage vectors come from
scripts/embed_offline.py --extra; without them beta = gamma = lam = 0 (wordings only). Letters only: S = letters score.
"""
import json
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from . import text as T
from .engine import DATA, wordings

LANGS = ("en", "km", "lo", "vi")
MODES = ("words", "model", "both")
W_BOTH = 0.3
SHOW = 5
N_SECTIONS = 3        # sections offered first
N_QUESTIONS = 3       # stored questions shown inside the picked section (team design: 3 + "None of these")
# The team's weights for the section step with base BGE-M3 (offline methods chapter, "Tuned parameters"):
# w letters, beta answer, gamma source passage, lam the section's best passage
FLOW = {"en": {"w": 0.0, "beta": 0.4, "gamma": 0.2, "lam": 1.0},
        "km": {"w": 0.2, "beta": 0.6, "gamma": 0.2, "lam": 1.0},
        "lo": {"w": 0.1, "beta": 0.4, "gamma": 0.2, "lam": 1.0},
        "vi": {"w": 0.0, "beta": 0.4, "gamma": 0.2, "lam": 1.0}}


def extra_store_dir(data_dir, lang):
    """Vectors of the stored answers and guideline passages in one language (scripts/embed_offline.py --extra)."""
    from .dense import store_dir
    return os.path.join(store_dir(data_dir), "extra_" + lang)


def answer_text(r, lang):
    return r["answer"].get(lang) or r["answer"]["en"]


def passage_text(c, lang):
    return c["text"].get(lang) or c["text"]["en"]


def used_chunks(bank, chunks, lang):
    """The passages behind the language's items, in corpus order (the same list as the phone's pack)."""
    used = {r["chunk_id"] for r in bank if r["question"].get(lang)}
    return [c for c in chunks if c["chunk_id"] in used]


def lang_store_dir(data_dir, lang):
    """Where a language's wording vectors live. English uses the online search's store (it holds every English
    wording already)."""
    from .dense import store_dir
    return store_dir(data_dir) if lang == "en" else os.path.join(store_dir(data_dir), "lang_" + lang)


class Store:
    """texts.json + vectors.npy (float16, L2-normalised), looked up by exact text."""

    def __init__(self, d):
        with open(os.path.join(d, "texts.json"), encoding="utf-8") as f:
            texts = json.load(f)
        self.row = {t: k for k, t in enumerate(texts)}
        self.V = np.load(os.path.join(d, "vectors.npy"))

    @staticmethod
    def exists(d):
        return os.path.exists(os.path.join(d, "vectors.npy")) and os.path.exists(os.path.join(d, "texts.json"))

    def vec(self, texts):
        missing = [t for t in texts if t not in self.row]
        if missing:
            raise KeyError(f"{len(missing)} texts have no stored vector (run scripts/embed_offline.py), "
                           f"e.g. {missing[0][:80]!r}")
        return self.V[[self.row[t] for t in texts]].astype(np.float32)

    def has(self, t):
        return t in self.row


def answer_groups(bank, eq=0.9):
    """qa_id -> group id. Two items share a group when their ENGLISH answers have word TF-IDF cosine >= eq and the same
    numbers (the same rule as the online test, eval_en.py), so the group is the same in every language."""
    ans = [T.norm(r["answer"]["en"]) for r in bank]
    vz = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b[\w][\w.\-/%]*\b")
    A = vz.fit_transform(ans)
    nums = [T.numbers(a) for a in ans]
    parent = list(range(len(bank)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    sim = (A @ A.T).tocoo()
    for i, j, v in zip(sim.row, sim.col, sim.data):
        if i < j and v >= eq and nums[i] == nums[j]:
            ri, rj_ = find(i), find(j)
            if ri != rj_:
                parent[ri] = rj_
    return {r["qa_id"]: find(k) for k, r in enumerate(bank)}


class OfflineSearch:
    """One language's bank. `store`: anything with .vec(texts) for the wording vectors (None: words only).
    `encode`: callable(list of questions) -> vectors, for questions that are not in the store."""

    def __init__(self, bank, lang, store=None, encode=None, skip=None, groups=None, chunks=None, extra=None):
        """`chunks`: the corpus passages (for the section flow); `extra`: vectors of answers and passages."""
        skip = skip or {}
        self.lang = lang
        self.bank = [r for r in bank if r["question"].get(lang)]
        self.qidx = {r["qa_id"]: k for k, r in enumerate(self.bank)}
        strings, owner = [], []
        for k, r in enumerate(self.bank):
            for s in wordings(r, lang, skip.get(r["qa_id"], ())):
                strings.append(s)
                owner.append(k)
        self.strings, self.owner = strings, np.array(owner)
        assert len(set(owner)) == len(self.bank), "every item needs at least one wording"
        self.starts = np.r_[0, np.flatnonzero(np.diff(self.owner)) + 1]
        self.vz = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        self.P = self.vz.fit_transform([T.norm(s) for s in strings])
        groups = groups or answer_groups(bank)
        self.group = np.array([groups[r["qa_id"]] for r in self.bank])
        self.store, self._encode = store, encode
        self.Pv = store.vec(strings) if store is not None else None
        self.flow = dict(FLOW.get(lang, FLOW["en"]))
        self.isec = np.array([r["section"] for r in self.bank])
        self.cl = used_chunks(self.bank, chunks, lang) if chunks is not None else []
        ck = {c["chunk_id"]: k for k, c in enumerate(self.cl)}
        self.ichunk = np.array([ck.get(r["chunk_id"], -1) for r in self.bank])
        self.csec = np.array([c["section"] for c in self.cl])
        self.Av = self.Cv = None
        if extra is not None and self.Pv is not None and self.cl and (self.ichunk >= 0).all():
            try:
                self.Av = extra.vec([answer_text(r, lang) for r in self.bank])
                self.Cv = extra.vec([passage_text(c, lang) for c in self.cl])
            except KeyError:
                self.Av = self.Cv = None          # vectors made for another bank: wordings only

    @property
    def modes(self):
        return list(MODES) if self.Pv is not None else ["words"]

    # ------------------------------------------------------------------ scores: queries x items
    def words_scores(self, queries):
        Q = self.vz.transform([T.norm(q) for q in queries])
        return np.maximum.reduceat((Q @ self.P.T).toarray().astype(np.float32), self.starts, axis=1)

    def query_vectors(self, queries):
        out = np.zeros((len(queries), self.Pv.shape[1]), dtype=np.float32)
        stored = getattr(self.store, "row", {})       # Store and the online Dense both keep text -> row
        todo = []
        for k, q in enumerate(queries):
            if q in stored:
                out[k] = self.store.vec([q])[0]
            else:
                todo.append(k)
        if todo:
            if self._encode is None:
                raise RuntimeError("no encoder for questions that are not stored")
            out[todo] = self._encode([queries[k] for k in todo])
        return out

    def model_scores(self, queries, qv=None):
        qv = self.query_vectors(queries) if qv is None else qv
        return np.maximum.reduceat(qv @ self.Pv.T, self.starts, axis=1)

    def scores(self, queries, mode="model"):
        if mode == "words" or self.Pv is None:
            return self.words_scores(queries)
        if mode == "model":
            return self.model_scores(queries)
        return self.model_scores(queries) + W_BOTH * self.words_scores(queries)

    # ------------------------------------------------------------------ results
    def top(self, row, k=SHOW):
        """Indices of the k best items, one per answer group."""
        out, seen = [], set()
        for j in np.argsort(-row, kind="stable"):
            g = self.group[j]
            if g in seen:
                continue
            out.append(int(j))
            seen.add(g)
            if len(out) == k:
                break
        return out

    def search(self, query, mode="model", k=SHOW):
        mode = mode if mode in self.modes else "words"
        row = self.scores([query], mode)[0]
        return mode, [(j, float(row[j])) for j in self.top(row, k)]

    # ------------------------------------------------------------------ section flow (what the health worker sees)
    def flow_scores(self, queries, mode="model"):
        """(item scores S, best-wording score for the weak-match note, passage cosines or None), queries x ..."""
        if mode == "words" or self.Pv is None:
            L = self.words_scores(queries)
            return L, L, None
        qv = self.query_vectors(queries)
        per = qv @ self.Pv.T
        base = np.maximum.reduceat(per, self.starts, axis=1)
        w = W_BOTH if mode == "both" else self.flow["w"]
        if w:
            Q = self.vz.transform([T.norm(q) for q in queries])
            per = per + w * (Q @ self.P.T).toarray().astype(np.float32)
        S = np.maximum.reduceat(per, self.starts, axis=1)
        C = None
        if self.Av is not None:
            C = qv @ self.Cv.T
            S = S + self.flow["beta"] * (qv @ self.Av.T) + self.flow["gamma"] * C[:, self.ichunk]
        return S, base, C

    def section_scores(self, S_row, C_row=None):
        """section -> score, for the sections that have stored questions."""
        out = {}
        for sec in np.unique(self.isec):
            v = float(S_row[self.isec == sec].max())
            if C_row is not None and (self.csec == sec).any():
                v += self.flow["lam"] * float(C_row[self.csec == sec].max())
            out[int(sec)] = v
        return out

    def in_section(self, S_row, sec, n=N_QUESTIONS):
        """The n best items of a section, one per answer group."""
        m = np.where(self.isec == sec)[0]
        out, seen = [], set()
        for j in m[np.argsort(-S_row[m], kind="stable")]:
            if self.group[j] in seen:
                continue
            out.append(int(j))
            seen.add(self.group[j])
            if len(out) == n:
                break
        return out

    def search_sections(self, query, mode="model", n_sec=N_SECTIONS, n_q=N_QUESTIONS):
        """-> mode, best wording score, [(section, section score, [(item, item score), ...]), ...]"""
        mode = mode if mode in self.modes else "words"
        S, base, C = self.flow_scores([query], mode)
        S, base = S[0], base[0]
        ss = self.section_scores(S, None if C is None else C[0])
        secs = sorted(ss, key=lambda k: (-ss[k], k))[:n_sec]
        return mode, float(base.max()), [(k, ss[k], [(j, float(S[j])) for j in self.in_section(S, k, n_q)]) for k in secs]
