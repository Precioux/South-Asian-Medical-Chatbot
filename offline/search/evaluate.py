#!/usr/bin/env python
"""Tune the search weights and measure the search on the held-out queries (search/data.py), the way the app is used.

Per language, everything tuned on odd sections and reported on even sections:
  section step   base BGE-M3 weights (w, beta, gamma, lam) chosen for "true section among the 3 shown"
  inside step    ft-all weights (w, beta, gamma) chosen for the right answer at #1, lam for the gate's section score
  reranker       rho chosen for the right answer at #1 inside the true section (bge-reranker-v2-m3 on the top 5)
  gate           ft-all section score OR a classifier (in-scope wordings and chunks vs search/offtopic.py's synthetic
                 questions); thresholds set so that 2% of the in-bank tune queries are rejected
Success follows the app: the health worker sees 3 sections and picks the true one if it is there, then 3 questions.
If the bank holds the answer (in_bank kinds), success = true section among the 3 AND a right answer among the 3
questions. If it does not (new kinds), success = true section among the 3, since "None of these" opens its page.

    <emb python> -m offline.search.evaluate        (GPU for the embeddings and missing reranker scores, else CPU)
-> out/offline/search/params.json (what the phone uses), gate_clf.pkl, results.json, report.md
"""
import itertools, math, os, pickle

import numpy as np

from offline.common import (ALL_LANGS, BGE_M3, CHUNKS, OFFLINE, QA, SEARCH, encode, load_embedder, load_reranker, log, natural,
                    read_json, read_jsonl, rerank_scores, write_json, write_text)
from offline.search.searcher import ANS_EQ, RERANK_K, Index, answer_groups, candidate_text, item_strings
from offline.search.finetune import held_out

KINDS = ("in_bank", "in_bank_nllb", "new_sealion", "new_nllb")
NEGATIVES = ("paediatric", "off_topic")
MODELS = {"base": BGE_M3, "ft-all": os.path.join(SEARCH, "model.ft-all")}
SECTION_GRID = {"w": [0.0, 0.3], "beta": [0.0, 0.2, 0.5], "gamma": [0.0, 0.2], "lam": [0.0, 0.25, 0.5, 1.0, 2.0]}
INSIDE_GRID = {"w": [0.0, 0.1, 0.2, 0.3], "beta": [0.0, 0.2, 0.4, 0.6], "gamma": [0.0, 0.1, 0.2], "lam": [0.0, 0.25, 0.5, 1.0]}
RHO_GRID = [0.0, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 4.0]
GATE_IN_SCOPE_REJECTED = 0.02


# ---------------------------------------------------------------- data
def load_data():
    sp = read_json(os.path.join(SEARCH, "split.json"))
    nllb = read_json(os.path.join(SEARCH, "nllb.json"))
    negatives = read_json(os.path.join(OFFLINE, "data", "negatives.json"))
    queries = {}
    for l in ALL_LANGS:
        qs = [tuple(x) for x in sp["queries"][l]]
        qs += [("in_bank_nllb" if sp["items"][q]["pool"] else "new_nllb", q, natural(t, l))
               for q, t in sorted(nllb["t"][l].items()) if q in sp["items"]]
        queries[l] = qs + [(n["kind"], None, n[l]) for n in negatives]
    eqv = np.load(os.path.join(SEARCH, "answers_en.npy"))
    return {"items": sp["items"], "qa": {r["qa_id"]: r for r in read_jsonl(QA)}, "queries": queries,
            "eqv": eqv, "eqi": {q: i for i, q in enumerate(read_json(os.path.join(SEARCH, "answers_en.json")))},
            "chunks": read_jsonl(CHUNKS)}


def bank_strings(data, l):
    """The bank as searched in the test: no new items, no held-out paraphrase."""
    ids = sorted(q for q, it in data["items"].items() if it["pool"] and l in data["qa"][q]["question"])
    strings, owner = [], []
    for k, q in enumerate(ids):
        ss = item_strings(data["qa"][q], l, skip=(held_out(data["qa"][q], data["items"][q]).get(l),))
        strings += ss
        owner += [k] * len(ss)
    return ids, strings, owner


def embed(data, name):
    path = os.path.join(SEARCH, f"vec.{name}.npz")
    if os.path.exists(path):
        return
    m, z = load_embedder(MODELS[name]), {}
    for l in ALL_LANGS:
        ids, strings, _ = bank_strings(data, l)
        z[f"pool_{l}"] = encode(m, strings)
        z[f"q_{l}"] = encode(m, [t for _, _, t in data["queries"][l]])
        z[f"ans_{l}"] = encode(m, [data["qa"][q]["answer"].get(l) or data["qa"][q]["answer"]["en"] for q in ids])
        z[f"chunk_{l}"] = encode(m, [c.get(f"text_{l}") or c["text_en"] for c in data["chunks"]], bs=32)
        log(f"embed {name} {l}: {len(strings)} strings, {len(data['queries'][l])} queries")
    np.savez(path, **z)


class LangData:
    """One language, one model: the test bank, the queries and every query-to-bank similarity."""

    def __init__(self, data, l, vec):
        ids, strings, owner = bank_strings(data, l)
        self.eq = data["eqv"][[data["eqi"][q] for q in ids]]
        self.idx = Index(ids, [data["items"][q]["chunk"] for q in ids], strings, owner, vec[f"pool_{l}"], vec[f"ans_{l}"],
                         [c["chunk_id"] for c in data["chunks"]], vec[f"chunk_{l}"], answer_groups(self.eq))
        qs = data["queries"][l]
        self.kind = np.array([k for k, _, _ in qs])
        self.texts = [t for _, _, t in qs]
        self.tid = [q for _, q, _ in qs]
        self.tsec = np.array([data["items"][q]["section"] if q else -1 for q in self.tid])
        self.tune = (self.tsec > 0) & (self.tsec % 2 == 1)
        self.test = (self.tsec > 0) & (self.tsec % 2 == 0)
        self.teq = np.stack([data["eqv"][data["eqi"][q]] if q else np.zeros(self.eq.shape[1], np.float32) for q in self.tid])
        self.qv = vec[f"q_{l}"]
        ps = [self.idx.parts(self.qv[s:s + 1024], self.texts[s:s + 1024]) for s in range(0, len(qs), 1024)]
        self.parts = [np.concatenate(x) for x in zip(*ps)]

    def scores(self, p):
        return self.idx.item_scores(self.parts, p["w"], p["beta"], p["gamma"])

    def right(self, ks, js):
        """Is item js[i] a right answer to query ks[i]: the item itself or one with an equivalent English answer."""
        ks, js = np.atleast_1d(ks), np.atleast_1d(js)
        same = np.array([self.idx.ids[j] == self.tid[k] for k, j in zip(ks, js)])
        return same | ((self.eq[js] * self.teq[ks]).sum(1) >= ANS_EQ)


# ---------------------------------------------------------------- tuning
def in_top3(idx, SS, tsec):
    return (idx.top_sections(SS) == tsec[:, None]).any(1)


def tune_section(b):
    ks = np.where(b.tune & np.isin(b.kind, KINDS))[0]
    chk = b.parts[3][ks]
    best = None
    for w, beta, gamma in itertools.product(SECTION_GRID["w"], SECTION_GRID["beta"], SECTION_GRID["gamma"]):
        S = b.scores({"w": w, "beta": beta, "gamma": gamma})[ks]
        for lam in SECTION_GRID["lam"]:
            v = in_top3(b.idx, b.idx.section_scores(S, chk, lam), b.tsec[ks]).mean()
            if best is None or v > best[0]:
                best = (v, {"w": w, "beta": beta, "gamma": gamma, "lam": lam})
    return best[1]


def tune_inside(f):
    ks = np.where(f.tune & np.isin(f.kind, KINDS[:2]))[0]
    best = None
    for w, beta, gamma in itertools.product(INSIDE_GRID["w"], INSIDE_GRID["beta"], INSIDE_GRID["gamma"]):
        acc = f.right(ks, f.scores({"w": w, "beta": beta, "gamma": gamma})[ks].argmax(1)).mean()
        if best is None or acc > best[0]:
            best = (acc, {"w": w, "beta": beta, "gamma": gamma})
    p = best[1]
    ks = np.where(f.tune & np.isin(f.kind, KINDS))[0]
    S, chk = f.scores(p)[ks], f.parts[3][ks]
    p["lam"] = max(INSIDE_GRID["lam"], key=lambda lam: (f.idx.secs[f.idx.section_scores(S, chk, lam).argmax(1)]
                                                       == f.tsec[ks]).mean())
    return p


def fill_rerank_cache(f, S, lang, qa, cache, ce):
    """Reranker scores, cached by (query, qa_id), for the top RERANK_K items of every query's true section. The model
    is loaded only when a score is missing; returns it for the next language."""
    ks = np.where(np.isin(f.kind, KINDS))[0]
    pairs = sorted({(f.texts[k], f.idx.ids[j]) for k in ks for j in f.idx.ranked(S[k], f.tsec[k])[:RERANK_K]})
    todo = [p for p in pairs if p not in cache]
    if todo:
        log(f"reranker {lang}: {len(todo)} new pairs")
        ce = ce or load_reranker()
        cache.update(zip(todo, map(float, rerank_scores(ce, [(q, candidate_text(qa[i], lang)) for q, i in todo]))))
    return ce


def shown(f, S, k, p, cache):
    """Item indices shown inside query k's true section."""
    rerank = lambda js: [cache[(f.texts[k], f.idx.ids[j])] for j in js]
    return f.idx.suggestions(S[k], f.tsec[k], rerank, p.get("rho", 0.0))


def tune_rho(f, S, p, cache):
    ks = np.where(f.tune & np.isin(f.kind, KINDS))[0]
    acc = {rho: np.mean([f.right(k, shown(f, S, k, {"rho": rho}, cache)[0])[0] for k in ks]) for rho in RHO_GRID}
    return max(acc, key=acc.get)


def train_gate_classifier(vec_ft):
    """Logistic regression on ft-all embeddings: the bank's wordings and the chunks (in scope) vs 80% of the synthetic
    out-of-scope questions; the other 20% measure it."""
    from sklearn.linear_model import LogisticRegression
    gen = read_jsonl(os.path.join(SEARCH, "offtopic_gen.jsonl"))
    texts = [(i, x[l]) for i, x in enumerate(gen) for l in ALL_LANGS if x.get(l)]
    cache = os.path.join(SEARCH, "offtopic_gen.ft-all.npy")
    if not os.path.exists(cache):
        np.save(cache, encode(load_embedder(MODELS["ft-all"]), [t for _, t in texts]))
    G, gid = np.load(cache), np.array([i for i, _ in texts])
    held = np.random.default_rng(0).random(len(gen)) < 0.2
    pos = np.vstack([vec_ft[f"pool_{l}"] for l in ALL_LANGS] + [vec_ft[f"chunk_{l}"] for l in ALL_LANGS])
    neg = G[~held[gid]]
    clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000).fit(
        np.vstack([pos, neg]), np.r_[np.ones(len(pos)), np.zeros(len(neg))])
    log(f"gate classifier: {len(pos)} in scope, {len(neg)} synthetic out of scope; held-out synthetic rejected "
        f"{(clf.predict(G[held[gid]]) == 0).mean():.3f}")
    return clf


def gate_features(f, S, lam, clf):
    return {"ft_sec": f.idx.section_scores(S, f.parts[3], lam).max(1), "clf": clf.decision_function(f.qv)}


def tune_gate(feats, ref):
    """A query is rejected when any feature's percentile among the reference (in-scope) queries is below q, with q
    set so that GATE_IN_SCOPE_REJECTED of the reference is rejected. Stored as one raw threshold per feature:
    rejected if value <= threshold."""
    srt = {k: np.sort(v[ref]) for k, v in feats.items()}
    pct = np.min([np.searchsorted(srt[k], v) / ref.sum() for k, v in feats.items()], 0)
    c = math.ceil(np.quantile(pct[ref], GATE_IN_SCOPE_REJECTED) * ref.sum() - 1e-9)
    return {k: float(s[c - 1]) if c >= 1 else -1e9 for k, s in srt.items()}


# ---------------------------------------------------------------- evaluation
def evaluate(b, f, S, p, cache, feats):
    SS = b.idx.section_scores(b.scores(p["section"]), b.parts[3], p["section"]["lam"])
    in3 = in_top3(b.idx, SS, b.tsec)
    right3 = np.zeros(len(S), bool)
    for k in np.where(np.isin(f.kind, KINDS))[0]:
        js = shown(f, S, k, p["inside"], cache)
        right3[k] = f.right([k] * len(js), js).any()
    success = np.where(np.isin(f.kind, KINDS[:2]), in3 & right3, in3)
    rejected = np.any([feats[k] <= t for k, t in p["gate"].items()], 0)
    out = {}
    for kd in KINDS:
        m = f.test & (f.kind == kd)
        out[kd] = {"n": int(m.sum()), "section_in_3": float(in3[m].mean()), "answer_in_3": float(right3[m].mean()),
                   "success": float(success[m].mean()), "rejected": float(rejected[m].mean()),
                   "success_after_gate": float((success & ~rejected)[m].mean())}
    for kd in NEGATIVES:
        m = f.kind == kd
        out[kd] = {"n": int(m.sum()), "rejected": float(rejected[m].mean())}
    return out


def report(params, results):
    L = ["# Offline search: held-out evaluation", "",
         "Even sections (every weight tuned on odd sections). `section in 3` = the true section is among the 3 shown; "
         "`answer in 3` = a right answer is among the 3 questions shown inside the true section; `success` = both for "
         "in_bank kinds, the section alone for new kinds (the bank has no twin; \"None of these\" opens the section "
         "page); `rejected` = share the off-topic gate turns away. Negatives: 57 real out-of-scope questions.", ""]
    for l, r in results.items():
        L += [f"## {l}", "", f"params: `{params[l]}`", "",
              "| queries | n | section in 3 | answer in 3 | success | rejected by gate | success after gate |",
              "|---|---|---|---|---|---|---|"]
        L += [f"| {kd} | {x['n']} | {x['section_in_3']:.3f} | {x['answer_in_3']:.3f} | **{x['success']:.3f}** | "
              f"{x['rejected']:.3f} | {x['success_after_gate']:.3f} |" for kd, x in r.items() if kd in KINDS]
        L += [f"| {kd} (out of scope) | {x['n']} | | | | {x['rejected']:.2f} | |" for kd, x in r.items() if kd in NEGATIVES]
        L.append("")
    write_text(os.path.join(SEARCH, "report.md"), L)


def main():
    data = load_data()
    for name in MODELS:
        embed(data, name)
    vec = {name: dict(np.load(os.path.join(SEARCH, f"vec.{name}.npz"))) for name in MODELS}
    clf = train_gate_classifier(vec["ft-all"])
    pickle.dump(clf, open(os.path.join(SEARCH, "gate_clf.pkl"), "wb"))
    cache_path = os.path.join(SEARCH, "rerank.pkl")
    cache = pickle.load(open(cache_path, "rb")) if os.path.exists(cache_path) else {}
    params, results, ce = {}, {}, None
    for l in ALL_LANGS:
        b, f = LangData(data, l, vec["base"]), LangData(data, l, vec["ft-all"])
        p = {"section": tune_section(b), "inside": tune_inside(f)}
        S = f.scores(p["inside"])
        ce = fill_rerank_cache(f, S, l, data["qa"], cache.setdefault(l, {}), ce)
        pickle.dump(cache, open(cache_path, "wb"))
        p["inside"]["rho"] = tune_rho(f, S, p["inside"], cache[l])
        feats = gate_features(f, S, p["inside"]["lam"], clf)
        p["gate"] = tune_gate(feats, f.tune & np.isin(f.kind, KINDS[:2]))
        params[l], results[l] = p, evaluate(b, f, S, p, cache[l], feats)
        log(f"{l}: {p}\n" + "\n".join(f"   {kd}: {x}" for kd, x in results[l].items()))
    write_json(os.path.join(SEARCH, "params.json"), params)
    write_json(os.path.join(SEARCH, "results.json"), results)
    report(params, results)


if __name__ == "__main__":
    main()
