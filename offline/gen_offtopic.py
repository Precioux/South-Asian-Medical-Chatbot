#!/usr/bin/env python
"""Synthetic out-of-scope questions for training the off-topic gate (offline/search_offtopic.py --classifier).
    <medbot python> offline/gen_offtopic.py --quant fp8      -> out/offline/search/offtopic_gen.jsonl

SEA-LION gets the list of the guideline's 51 sections and writes questions a health worker in Cambodia might type that
this guideline does NOT answer, per category (other medical fields, near misses such as children / pregnancy /
chronic care, non-medical, unsafe requests). Then each is translated into km/lo/vi (same script mask as the bank).
The 57 real negatives of the evaluation (expert paediatric sheet + embed_eval.EXTRA_NEG) are NOT shown to the model.
"""
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "offline", "search", "offtopic_gen.jsonl")
CHUNKS = os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
CATS = {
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
    from pipeline.common import env
    from translate_chunks import LANGS, Model
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    ap.add_argument("--rounds", type=int, default=8)
    a = ap.parse_args()
    titles = {}
    for l in open(CHUNKS, encoding="utf-8"):
        c = json.loads(l)
        titles[c["section_number"]] = c["section_title"]
    secs = "\n".join(f"- {t}" for _, t in sorted(titles.items()))
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 8192, quant=a.quant)
    sys_p = GEN_SYSTEM.format(sections=secs, n=30)
    users, cats = [], []
    for c, desc in CATS.items():
        users.append(f"Topic: {desc}")
        cats.append(c)
    qs = []
    for r in range(a.rounds):                       # several samples per category (temperature) for variety
        for c, (o,) in zip(cats, m.gen_json(sys_p, users, SCHEMA, 2500, temperature=0.9, seed=r, script="vi")):
            qs += [(c, q.strip()) for q in (o or {}).get("questions", []) if q.strip()]
    seen, uniq = set(), []
    for c, q in qs:
        k = re.sub(r"\W+", " ", q.lower()).strip()
        if k not in seen:
            seen.add(k); uniq.append({"cat": c, "en": q})
    print(f"generated {len(qs)}, unique {len(uniq)}", flush=True)
    for lang in ("km", "lo", "vi"):
        ps = m.prompts(TR_SYSTEM.format(lang=LANGS[lang][1]), [x["en"] for x in uniq])
        for x, ((t, _),) in zip(uniq, m.gen(ps, [200] * len(ps), script=lang)):
            x[lang] = t.strip()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)       # out/offline/search/ may not exist yet (2026-12-10)
    with open(OUT, "w", encoding="utf-8") as f:
        for x in uniq:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
