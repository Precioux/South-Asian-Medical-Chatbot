"""Answer flow for the online service (English, step 1). Same safety rules as the offline flow:

 0. gate: in-scope classifier below tau_clf OR best section score below tau_ss  -> not_covered
 1. section: top-1 beats top-2 by >= delta_s -> that section; else the user picks one of the top 3 sections
 2. suggestions: the 3 best stored questions of the section with DIFFERENT answers, plus "None of these"
    (-> the section's best passages). Never a single direct answer: the matched question is always visible before a
    dose is read.
 3. item card: the stored answer, its evidence, the full chunk text, the citation, and look-alike questions from
    other sections whose answer differs.
"""
import json
import os
import re

import numpy as np

from .audit import check_item
from .engine import DATA, Engine, load_corpus

MAX_Q = 300


class Service:
    def __init__(self, engine, chunks, sections, quarantine):
        self.E, self.chunks, self.sections, self.quarantine = engine, chunks, sections, quarantine
        self.cbyid = {c["chunk_id"]: c for c in chunks}
        self.sec_chunks = {}
        for c in chunks:
            self.sec_chunks.setdefault(c["section"], []).append(c)

    # ------------------------------------------------------------------ building
    @classmethod
    def build(cls, data_dir=DATA, params=None, dense="auto"):
        """dense: "auto" uses data/dense/ vectors when present (step 2), None forces lexical (step 1)."""
        chunks, bank, sections = load_corpus(data_dir)
        cid = {c["chunk_id"]: c for c in chunks}
        quarantine, ok = [], []
        for r in bank:
            f = check_item(r, cid[r["chunk_id"]], sections[r["section"]]["title"]["en"])
            (quarantine.append({"qa_id": r["qa_id"], "fails": f, "question": r["question"]["en"],
                                "answer": r["answer"]["en"], "evidence_en": r.get("evidence_en", "")})
             if f else ok.append(r))
        dobj = None
        if dense == "auto":
            from .dense import Dense, store_dir
            if os.path.exists(os.path.join(store_dir(data_dir), "vectors.npy")):
                dobj = Dense(data_dir)
        elif dense is not None:
            dobj = dense
        if params is None:
            pl, pd = os.path.join(data_dir, "params_en.json"), os.path.join(data_dir, "params_en_dense.json")
            lexp = json.load(open(pl)) if os.path.exists(pl) else {}
            if dobj is None:
                params = lexp or None
            elif os.path.exists(pd):
                params = json.load(open(pd))
            else:   # team's dense weights; the text classifier keeps its threshold from the lexical tuning
                params = {"tau_clf": lexp.get("tau_clf", 0.0)}
        negs = [json.loads(l)["en"] for l in open(os.path.join(data_dir, "eval", "offtopic_synthetic.jsonl"),
                                                   encoding="utf-8")]
        E = Engine(chunks, ok, sections, params=params, gate_negatives=negs, dense=dobj)
        return cls(E, chunks, sections, quarantine)

    # ------------------------------------------------------------------ helpers
    def section_info(self, n, lang="en"):
        s = self.sections[int(n)]
        return {"section": int(n), "chapter": s["chapter"], "title": s["title"].get(lang) or s["title"]["en"],
                "title_en": s["title"]["en"], "first_page": s["first_page"], "last_page": s["last_page"]}

    def chunk_view(self, c, lang="en"):
        return {"chunk_id": c["chunk_id"], "citation": c["citation"].get(lang) or c["citation"]["en"],
                "text": c["text"].get(lang) or c["text"]["en"], "text_en": c["text"]["en"],
                "subsection": c.get("subsection", ""), "pages": c["printed_pages"], "source_type": c["source_type"],
                "numbers_verified": c["numbers_verified"]}

    def item_brief(self, k, lang="en"):
        r = self.E.bank[k]
        return {"qa_id": r["qa_id"], "question": r["question"].get(lang) or r["question"]["en"], "type": r.get("type"),
                "section": int(r["section"]), "section_title": self.sections[r["section"]]["title"]["en"],
                "citation": (r.get("citation") or {}).get(lang) or self.cbyid[r["chunk_id"]]["citation"]["en"]}

    @staticmethod
    def clean(q):
        q = re.sub(r"[\x00-\x1f\x7f]", " ", q or "").strip()
        return re.sub(r"\s+", " ", q)[:MAX_Q]

    # ------------------------------------------------------------------ API operations
    def ask(self, q, section=None, lang="en"):
        q = self.clean(q)
        if len(q) < 2:
            return {"type": "error", "message": "empty question"}
        p = self.E.p
        S, chunk, SS = self.E.scores([q])
        S, chunk, SS = S[0], chunk[0], SS[0]
        order = np.argsort(-SS)
        if section is None:
            prob = float(self.E.in_scope_prob([q])[0])
            top_ss = float(SS[order[0]])
            if prob < p["tau_clf"] or top_ss < p["tau_ss"]:
                return {"type": "not_covered", "query": q,
                        "debug": {"in_scope": round(prob, 3), "top_section_score": round(top_ss, 3)}}
            lead = float(SS[order[0]] - SS[order[1]])
            if lead < p["delta_s"]:
                return {"type": "pick_section", "query": q,
                        "options": [self.section_info(self.E.secs[j]) for j in order[:3]]}
            section = int(self.E.secs[order[0]])
        section = int(section)
        if section not in self.sections:
            return {"type": "error", "message": "unknown section"}
        S = self.E.rerank_in_section(q, S, section)
        top = self.E.top_items(S, section, 3)
        return {"type": "suggestions", "query": q, "section": self.section_info(section, lang),
                "items": [self.item_brief(k, lang) for k in top]}

    def item(self, qa_id, lang="en"):
        k = self.E.qidx.get(qa_id)
        if k is None:
            return None
        r = self.E.bank[k]
        c = self.cbyid[r["chunk_id"]]
        warnings = []
        if not c["numbers_verified"]:
            warnings.append("numbers_not_verified")
        if lang != "en" and (r.get("checks", {}).get(lang)):
            warnings.append("translation_flagged")
        return {"type": "item", "qa_id": qa_id, "lang": lang,
                "question": r["question"].get(lang) or r["question"]["en"],
                "answer": r["answer"].get(lang) or r["answer"]["en"], "answer_en": r["answer"]["en"],
                "evidence_en": r.get("evidence_en", ""), "item_type": r.get("type"),
                "section": self.section_info(r["section"], lang), "chunk": self.chunk_view(c, lang),
                "citation": (r.get("citation") or {}).get(lang) or c["citation"]["en"],
                "lookalikes": [self.item_brief(j, lang) for j in self.E.lookalikes(k)], "warnings": warnings}

    def section(self, n, q=None, lang="en", k=4):
        n = int(n)
        if n not in self.sections:
            return None
        cs = self.sec_chunks.get(n, [])
        out = {"type": "section", **self.section_info(n, lang), "chunks": [self.chunk_view(c, lang) for c in cs]}
        if q:
            _, chunk, _ = self.E.scores([self.clean(q)])
            m = [self.E.cidx[c["chunk_id"]] for c in cs]
            best = sorted(m, key=lambda j: -chunk[0][j])[:k]
            out["best"] = [self.chunks[j]["chunk_id"] for j in best]
        return out

    def section_list(self, lang="en"):
        return [self.section_info(n, lang) for n in sorted(self.sections)]
