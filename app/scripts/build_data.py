#!/usr/bin/env python3
"""Build the online service's corpus from the team repo (Precioux/South-Asian-Medical-Chatbot).

    python scripts/build_data.py --repo /path/to/South-Asian-Medical-Chatbot

Reads (all produced and checked by the team's pipeline):
    out/offline/chunks_256.translated.jsonl   guideline chunks (1,022 in v2), text in en/km/lo/vi, printed-page citations
    out/offline/qa_bank.clean.jsonl           Q&A items in en/km/lo/vi (5,445 in v2), each with its chunk and evidence
    out/offline/search/split.json             the leakage-free test split + the 57 real out-of-scope questions
    out/offline/search/offtopic_gen.jsonl     2,255 synthetic out-of-scope questions (gate training)
    out/offline/search/nllb.json              NLLB round-trip wordings of the test queries (harder test)
    out/offline/search/results.base.json      the team's tuned search weights (base BGE-M3 + reranker)
    guideline_extraction_pipeline/out/guideline_errata_v5.csv   known errors printed in the guideline (chunks carry
                                              metadata.errata_ids; the folder was called phase2/ before)
Writes data/corpus/ (served) and data/eval/ (tests only).
"""
import argparse, collections, csv, json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["en", "km", "lo", "vi"]


def rj(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def wj(p, rows):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_errata(R):
    # the folder was called phase2/ before it was renamed guideline_extraction_pipeline/
    p = next((q for q in (os.path.join(R, d, "out/guideline_errata_v5.csv")
                          for d in ("guideline_extraction_pipeline", "phase2")) if os.path.exists(q)), None)
    if p is None:
        print("!! guideline_errata_v5.csv not found: chunks get no errata ids")
        return {}
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    return {f"E{i:02d}": {"printed_page": r.get("printed_page"), "where": r.get("table_or_text"),
                          "printed": r.get("printed"), "note": r.get("conflicts_with")}
            for i, r in enumerate(rows, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    a = ap.parse_args()
    R = a.repo
    chunks = rj(os.path.join(R, "out/offline/chunks_256.translated.jsonl"))
    bank = rj(os.path.join(R, "out/offline/qa_bank.clean.jsonl"))
    split = json.load(open(os.path.join(R, "out/offline/search/split.json"), encoding="utf-8"))
    offt = rj(os.path.join(R, "out/offline/search/offtopic_gen.jsonl"))
    errata = load_errata(R)

    out_chunks, secs = [], {}
    for c in chunks:
        md = c.get("metadata", {})
        i18n = md.get("i18n", {})
        pp = md.get("printed_pages") or [p - 13 for p in c["pages"]]
        n = c["section_number"]
        cit = {"en": c["citation"]}
        title = {"en": c["section_title"]}
        for l in LANGS[1:]:
            if i18n.get(l, {}).get("citation"):
                cit[l] = i18n[l]["citation"]
            if i18n.get(l, {}).get("section_title"):
                title[l] = i18n[l]["section_title"]
        out_chunks.append({
            "chunk_id": c["chunk_id"], "section": n, "chapter": c["chapter"],
            "subsection": c.get("subsection") or "", "pages": c["pages"], "printed_pages": pp,
            "source_type": c["source_type"], "numbers_verified": bool(c.get("numbers_verified")),
            "citation": cit, "text": {l: c.get(f"text_{l}") for l in LANGS if c.get(f"text_{l}")},
            "translation_flags": {l: (md.get("translation", {}).get(l, {}) or {}).get("failed", [])
                                  for l in LANGS[1:]} if md.get("translation") else {},
            "errata": [dict(id=e, **errata[e]) for e in md.get("errata_ids", []) if e in errata],
        })
        s = secs.setdefault(n, {"section": n, "chapter": c["chapter"], "title": title, "first_page": min(pp),
                                "last_page": max(pp), "chunks": 0})
        s["first_page"], s["last_page"] = min(s["first_page"], min(pp)), max(s["last_page"], max(pp))
        s["chunks"] += 1
        for l, v in title.items():
            s["title"].setdefault(l, v)

    cid = {c["chunk_id"]: c for c in out_chunks}
    out_bank, missing = [], 0
    for r in bank:
        c = cid.get(r["chunk_id"])
        if not c:
            missing += 1
            continue
        out_bank.append({
            "qa_id": r["qa_id"], "chunk_id": r["chunk_id"], "section": c["section"], "type": r.get("type"),
            "question": r["question"], "paraphrases": r.get("paraphrases", {}),
            "alt_questions": r.get("alt_questions", {}), "original_question": r.get("original_question"),
            "answer": r["answer"], "evidence_en": r.get("evidence_en", ""), "citation": r.get("citation") or c["citation"],
            "checks": r.get("checks", {}),
        })

    D = os.path.join(HERE, "data")
    wj(os.path.join(D, "corpus/chunks.jsonl"), out_chunks)
    wj(os.path.join(D, "corpus/bank.jsonl"), out_bank)
    json.dump({str(k): v for k, v in sorted(secs.items())}, open(os.path.join(D, "corpus/sections.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)
    import subprocess
    try:
        head = subprocess.run(["git", "-C", R, "log", "-1", "--format=%h %cs"], capture_output=True, text=True).stdout.strip()
    except OSError:
        head = ""
    json.dump({"repo": os.path.basename(os.path.abspath(R)), "commit": head, "chunks": len(out_chunks),
               "bank": len(out_bank)}, open(os.path.join(D, "corpus/source.json"), "w"), indent=1)
    os.makedirs(os.path.join(D, "eval"), exist_ok=True)
    json.dump(split, open(os.path.join(D, "eval/split.json"), "w", encoding="utf-8"), ensure_ascii=False)
    wj(os.path.join(D, "eval/offtopic_synthetic.jsonl"), offt)
    nl = os.path.join(R, "out/offline/search/nllb.json")
    if os.path.exists(nl):
        n = json.load(open(nl, encoding="utf-8"))
        en = n["t"]["en"] if "t" in n else n["en"]
        json.dump({"en": en}, open(os.path.join(D, "eval/nllb_en.json"), "w", encoding="utf-8"), ensure_ascii=False)
        if "t" in n:   # every language's NLLB wording (offline test, scripts/eval_offline.py)
            json.dump(n["t"], open(os.path.join(D, "eval/nllb.json"), "w", encoding="utf-8"), ensure_ascii=False)
    # the team's own offline numbers, for comparison: phone flow (fine-tuned model, section step, 2-3 suggestions)
    # and base BGE-M3 metrics (flat ranking and section-first)
    ref = {}
    fl = os.path.join(R, "out/offline/search/flow.json")
    if os.path.exists(fl):
        F = json.load(open(fl, encoding="utf-8"))
        ref["flow_ft_3"] = {lang: F[lang]["3"] for lang in F if "3" in F[lang]}
    rb0 = os.path.join(R, "out/offline/search/results.base.json")
    if os.path.exists(rb0):
        B = json.load(open(rb0, encoding="utf-8"))
        ref["base_rerank_qa"] = {lang: B[lang]["rerank_qa"]["metrics"] for lang in B}
        ref["base_norerank"] = {lang: B[lang]["norerank"]["metrics"] for lang in B if "norerank" in B[lang]}
    if ref:
        json.dump(ref, open(os.path.join(D, "eval/team_reference.json"), "w", encoding="utf-8"), indent=1)
    rb = os.path.join(R, "out/offline/search/results.base.json")
    if os.path.exists(rb):   # the team's tuned weights for base BGE-M3 + reranker, English
        tp = json.load(open(rb, encoding="utf-8"))["en"]["rerank_qa"]["params"]
        json.dump({"beta": tp["beta"], "gamma": tp["gamma"], "lam": tp["lam"], "delta_s": tp["delta_s"],
                   "tau_ss": tp["tau_off"], "rho": tp["rho"], "w": tp.get("w", 0.0), "source": rb.split(R)[-1]},
                  open(os.path.join(D, "corpus/team_params_en.json"), "w"), indent=1)
    print(f"chunks {len(out_chunks)}  bank {len(out_bank)} (missing chunk: {missing})  sections {len(secs)}  "
          f"offtopic {len(offt)}  real negatives {len(split['negatives']['en'])}")
    print("types:", collections.Counter(r["type"] for r in out_bank).most_common())
    print("chunks with errata:", sum(1 for c in out_chunks if c["errata"]))


if __name__ == "__main__":
    main()
