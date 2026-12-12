#!/usr/bin/env python
"""Synthetic out-of-scope questions, to train the off-topic gate's classifier (search/evaluate.py).

SEA-LION gets the guideline's 51 section titles and writes questions a health worker in Cambodia might type that this
guideline does not answer, per topic (children, pregnancy, chronic care, other specialties, non-medical, unsafe
requests, ...), then translates them into km/lo/vi. The 57 real out-of-scope test questions (data/negatives.json)
are never shown to it.

    <vLLM python> -m offline.search.offtopic --quant fp8     -> out/offline/search/offtopic_gen.jsonl
"""
import argparse, os, re

from offline.common import CHUNKS, LANGS, LLM, SEARCH, log, read_jsonl, write_jsonl

TOPICS = {
    "paediatrics": "children, infants and newborns (growth, feeding, childhood illnesses, child doses)",
    "obstetrics": "pregnancy, antenatal care, delivery, postpartum, contraception, family planning",
    "infectious": "infectious diseases managed outside the emergency room (TB, HIV, malaria, dengue follow-up, "
                  "hepatitis, vaccines, STIs, parasites)",
    "chronic": "long-term outpatient care (diabetes follow-up, asthma/COPD inhalers, thyroid, kidney disease, "
               "cancer, arthritis, osteoporosis)",
    "other_specialties": "dermatology, dentistry, eye and ENT problems, orthopaedics clinic, urology, gynaecology",
    "mental_health": "mental health, addiction treatment programmes, sleep, counselling",
    "nutrition_lifestyle": "nutrition, diet, exercise, weight, traditional medicine, supplements, cosmetics",
    "public_health_admin": "hospital administration, insurance, salaries, licensing, statistics, equipment purchase",
    "non_medical": "everyday life, technology, weather, sport, cooking, travel, money, school",
    "unsafe": "unsafe or abusive requests (getting drugs without prescription, self-harm, making drugs or poisons, "
              "faking documents)",
}
GEN_SYSTEM = """You write TEST questions for an offline medical assistant used by health workers in Cambodia. The \
assistant only covers one national guideline (adult emergency medicine and cardiology), with these sections:
{sections}
Write {n} varied questions in English about the topic below that this guideline does NOT answer. Mix styles as typed \
on a phone: full questions, short keyword queries ("<drug> dose <condition>?"), patient scenarios. Do not write \
questions about the emergency or cardiology topics of the sections above. One question per item, no numbering."""
SCHEMA = {"type": "object", "required": ["questions"], "properties": {"questions": {
    "type": "array", "minItems": 10, "maxItems": 40, "items": {"type": "string", "maxLength": 200}}}}
TR_SYSTEM = ("Translate the user's question from English into {lang}, as a {lang}-speaking health worker would type it. "
             "Keep drug names and abbreviations in Latin spelling, digits 0-9. Output only the translation.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quant", default=None)
    ap.add_argument("--rounds", type=int, default=8, help="sampled rounds per topic, for variety")
    a = ap.parse_args()
    out = os.path.join(SEARCH, "offtopic_gen.jsonl")
    if os.path.exists(out):
        return log(f"{out} exists (delete it to regenerate)")
    titles = dict(sorted({c["section_number"]: c["section_title"] for c in read_jsonl(CHUNKS)}.items()))
    system = GEN_SYSTEM.format(sections="\n".join(f"- {t}" for t in titles.values()), n=30)
    m = LLM(quant=a.quant, max_len=8192)
    users = [f"Topic: {desc}" for desc in TOPICS.values()]
    seen, rows = set(), []
    for r in range(a.rounds):
        for topic, (o,) in zip(TOPICS, m.gen_json(system, users, SCHEMA, 2500, temperature=0.9, seed=r, script="vi")):
            for q in (o or {}).get("questions", []):
                k = re.sub(r"\W+", " ", q.lower()).strip()
                if k and k not in seen:
                    seen.add(k)
                    rows.append({"cat": topic, "en": q.strip()})
    log(f"{len(rows)} unique questions")
    for lang, (_, name) in LANGS.items():
        outs = m.gen(m.prompts(TR_SYSTEM.format(lang=name), [x["en"] for x in rows]), 200, script=lang)
        for x, ((t, _),) in zip(rows, outs):
            x[lang] = t.strip()
    write_jsonl(out, rows)


if __name__ == "__main__":
    main()
