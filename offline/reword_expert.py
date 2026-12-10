#!/usr/bin/env python
"""Rewordings of the 20 expert validation questions, for a harder and less style-biased test of the search.
    <medbot python> offline/reword_expert.py        -> out/offline/validation/rewordings.json

TEST SET ONLY (see offline/expert_common.py). The rewordings are written by Llama-3.1-8B-Instruct, a different model
family from SEA-LION (Gemma), which wrote the bank's stored questions and paraphrases: the held-out SEA-LION
paraphrases of search_eval.py share the bank's style, these should not. Five styles per question; the model gets the
expected answer only to keep the rewording asking for the same thing (it must not put the answer in the question).
A rewording is dropped if it contains a number of the expected answer that the original question does not contain.
Translation into km/lo/vi (NLLB, not SEA-LION) is done by offline/validate_expert.py.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expert_common import expert_questions, rj, wj  # noqa: E402

STYLES = {
    "keyword": "keyword style as typed quickly on a phone: 3 to 7 words, no full sentence, no question mark needed",
    "typo": "a natural sentence with one or two realistic typos or abbreviations (e.g. 'pt' for patient, 'mins')",
    "colloquial": "how a busy nurse would say it to a colleague, informal, different words from the original",
    "scenario": "a short concrete patient case (age, one or two findings) followed by the question, still asking "
                "for exactly the same information",
    "synonyms": "the same question with the key terms replaced by synonyms or lay descriptions where natural",
}
SYSTEM = """You rewrite test questions for a medical question-answering system used by health workers in Cambodia. \
Each rewording must ask for exactly the same information as the original question, so that the same expected \
answer is fully correct for it. Never include the answer or any of its numbers in the question. Do not add new \
conditions that would change the answer. Write in English."""
SCHEMA = {"type": "object", "required": list(STYLES), "properties": {k: {"type": "string"} for k in STYLES}}
NUM = re.compile(r"\d+(?:\.\d+)?")


def main():
    from translate_chunks import Model
    from pipeline.common import env
    qs = expert_questions()
    m = Model(os.path.join(env("models_dir"), "Llama-3.1-8B-Instruct"), 4096, gpu_mem=0.85)
    users = [f"Original question: {q['en']}\nExpected answer (do not reveal it): {q['expected_en']}\n\nWrite one "
             "rewording in each style:\n" + "\n".join(f"- {k}: {v}" for k, v in STYLES.items()) for q in qs]
    outs = m.gen_json(SYSTEM, users, SCHEMA, 600, temperature=0.7, seed=0)
    res, dropped = [], 0
    for q, (o,) in zip(qs, outs):
        ans_nums = set(NUM.findall(q["expected_en"])) - set(NUM.findall(q["en"]))
        rw = {}
        for k, t in (o or {}).items():
            t = (t or "").strip()
            if not t or t.lower() == q["en"].lower() or set(NUM.findall(t)) & ans_nums:
                dropped += 1
                continue
            rw[k] = t
        res.append({"id": q["id"], "rewordings": rw})
    wj("rewordings.json", {"model": "Llama-3.1-8B-Instruct", "dropped": dropped, "items": res})
    print(f"rewordings: {sum(len(r['rewordings']) for r in res)} kept, {dropped} dropped")
    for r in res[:3]:
        print(r)


if __name__ == "__main__":
    main()
