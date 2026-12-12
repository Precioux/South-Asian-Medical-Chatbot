#!/usr/bin/env python
"""Run the expert queries (expert_queries.py) through the phone's search (search/searcher.py, Searcher) on the whole bank.

Per query: the 3 sections shown, whether the expert question's true section is among them (taken from the sheet's
"Guideline section" column, matched to the section titles), the 3 questions shown inside the true section (what the
health worker sees after picking it), and whether the gate would reject the query. expert_grade.py then grades the
shown answers against the expert answer key.

    <emb python> -m offline.validation.expert_search        -> out/offline/validation/retrieved.json
"""
import difflib, os

from offline.common import ALL_LANGS, CHUNKS, OUT, QA, log, read_json, read_jsonl, write_json
from offline.validation.expert_queries import expert_questions
from offline.search.searcher import Searcher, load_models

D = os.path.join(OUT, "validation")


def true_sections(chunks):
    titles = {c["section_number"]: c["section_title"] for c in chunks}
    match = lambda name: max(titles, key=lambda s: difflib.SequenceMatcher(None, name.lower(), titles[s].lower()).ratio())
    return {q["id"]: match(q["section"]) for q in expert_questions()}


def main():
    rows, chunks = read_jsonl(QA), read_jsonl(CHUNKS)
    tsec = true_sections(chunks)
    queries = read_json(os.path.join(D, "queries.json"))["queries"]
    byid = {r["qa_id"]: r for r in rows}
    models, results = load_models(rows), []
    for l in ALL_LANGS:
        search = Searcher(l, rows, chunks, **models)
        for q in (q for q in queries if q["lang"] == l):
            off, sections, shown = search(q["text"], section=tsec[q["id"]])
            results.append({**q, "true_section": tsec[q["id"]], "sections_top3": sections,
                            "section_in_3": tsec[q["id"]] in sections, "rejected_by_gate": off,
                            "shown": [{"qa_id": i, "question": byid[i]["question"]["en"], "answer": byid[i]["answer"]["en"]}
                                      for i in shown]})
        log(f"{l}: true section in 3 for {sum(r['section_in_3'] for r in results if r['lang'] == l)}"
            f"/{sum(r['lang'] == l for r in results)}")
    write_json(os.path.join(D, "retrieved.json"), {"true_sections": tsec, "results": results})


if __name__ == "__main__":
    main()
