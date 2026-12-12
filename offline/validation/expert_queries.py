#!/usr/bin/env python
"""Test queries from the 20 expert validation questions (Medicine Part 1, English + the experts' Khmer).

The expert questions are a TEST SET ONLY: never in a prompt, never used for training, tuning or thresholds.
  reword     Llama-3.1-8B-Instruct, a different model family from the one that wrote the bank, rewrites each question
             in 5 styles (keyword, typo, colloquial, scenario, synonyms). It sees the expected answer only to keep the
             question the same; a rewording containing a number of the answer is dropped.
  translate  SEA-LION translates the originals and rewordings into km/lo/vi. Lao and Vietnamese have no human-written
             questions, and SEA-LION also translated the bank, so these queries are somewhat optimistic.

    <vLLM python> -m offline.validation.expert_queries --step reword
    <vLLM python> -m offline.validation.expert_queries --step translate --quant fp8
-> out/offline/validation/rewordings.json, queries.json
"""
import argparse, html, os, re, zipfile

from offline.common import EXPERT_XLSX, LANGS, LLM, OUT, log, read_json, write_json

D = os.path.join(OUT, "validation")
STYLES = {
    "keyword": "keyword style as typed quickly on a phone: 3 to 7 words, no full sentence, no question mark needed",
    "typo": "a natural sentence with one or two realistic typos or abbreviations (e.g. 'pt' for patient, 'mins')",
    "colloquial": "how a busy nurse would say it to a colleague, informal, different words from the original",
    "scenario": "a short concrete patient case (age, one or two findings) followed by the question, still asking "
                "for exactly the same information",
    "synonyms": "the same question with the key terms replaced by synonyms or lay descriptions where natural",
}
REWORD_SYSTEM = """You rewrite test questions for a medical question-answering system used by health workers in Cambodia. \
Each rewording must ask for exactly the same information as the original question, so that the same expected \
answer is fully correct for it. Never include the answer or any of its numbers in the question. Do not add new \
conditions that would change the answer. Write in English."""
TR_SYSTEM = ("Translate the health worker's question from English into {lang}, as a {lang}-speaking doctor or nurse "
             "would ask it. Output only the translation. Keep numbers as written (Western digits), and keep drug names "
             "and abbreviations (e.g. GCS, SpO2, IV, CT) in Latin spelling.")
NUM = re.compile(r"\d+(?:\.\d+)?")


def expert_questions():
    """-> [{id, en, km, expected_en, expected_km, section}], columns found by header name. Stdlib xlsx reader
    (openpyxl is not in the envs)."""
    z = zipfile.ZipFile(EXPERT_XLSX)
    shared = [html.unescape(re.sub("<[^>]+>", "", m))
              for m in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    rows = []
    for r in re.findall(r"<row [^>]*>(.*?)</row>", z.read("xl/worksheets/sheet1.xml").decode(), re.S):
        row = []
        for attrs, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", r, re.S):
            v = re.search(r"<v>(.*?)</v>", body or "")
            row.append((shared[int(v.group(1))] if 't="s"' in attrs else v.group(1)) if v else "")
        rows.append(row)
    h = rows[0]
    col = {"id": h.index("ID"), "en": h.index("Question (English)"), "km": h.index("សំណួរ (ខ្មែរ)"),
           "expected_en": h.index("Expected answer (English)"), "expected_km": h.index("ចម្លើយរំពឹងទុក (ខ្មែរ)"),
           "section": h.index("Guideline section")}
    rows = [r + [""] * (len(h) - len(r)) for r in rows[1:]]
    return [{k: r[i].strip() for k, i in col.items()} for r in rows if r[col["en"]].strip()]


def reword(qs):
    if os.path.exists(os.path.join(D, "rewordings.json")):     # sampled: a rerun would change the test set
        return log("rewordings.json exists (delete it to reword again)")
    m = LLM("Llama-3.1-8B-Instruct", max_len=4096, gpu_mem=0.85)
    users = [f"Original question: {q['en']}\nExpected answer (do not reveal it): {q['expected_en']}\n\nWrite one "
             "rewording in each style:\n" + "\n".join(f"- {k}: {v}" for k, v in STYLES.items()) for q in qs]
    schema = {"type": "object", "required": list(STYLES), "properties": {k: {"type": "string"} for k in STYLES}}
    items, dropped = [], 0
    for q, (o,) in zip(qs, m.gen_json(REWORD_SYSTEM, users, schema, 600, temperature=0.7, seed=0)):
        answer_numbers = set(NUM.findall(q["expected_en"])) - set(NUM.findall(q["en"]))
        rw = {k: t.strip() for k, t in (o or {}).items() if (t or "").strip()}
        keep = {k: t for k, t in rw.items() if t.lower() != q["en"].lower() and not set(NUM.findall(t)) & answer_numbers}
        dropped += len(rw) - len(keep)
        items.append({"id": q["id"], "rewordings": keep})
    write_json(os.path.join(D, "rewordings.json"), {"model": "Llama-3.1-8B-Instruct", "dropped": dropped, "items": items})
    log(f"rewordings: {sum(len(r['rewordings']) for r in items)} kept, {dropped} dropped")


def translate(qs, quant):
    rw = {r["id"]: r["rewordings"] for r in read_json(os.path.join(D, "rewordings.json"))["items"]}
    src = [x for q in qs for x in [(q["id"], "original", q["en"])] + [(q["id"], f"reword_{k}", t)
                                                                      for k, t in rw.get(q["id"], {}).items()]]
    old = read_json(os.path.join(D, "queries.json"), {})
    sealion = old.get("sealion", {})
    todo = sorted({t for _, _, t in src if len(sealion.get(t, {})) < len(LANGS)})
    if todo:
        m = LLM(max_len=4096, gpu_mem=0.85, quant=quant)
        for l, (_, name) in LANGS.items():
            for t, o in zip(todo, m.gen(m.prompts(TR_SYSTEM.format(lang=name), todo), 200, script=l)):
                sealion.setdefault(t, {})[l] = o[0][0].strip().split("\n")[0].strip()
    queries = []
    for i, kind, t in src:
        queries.append({"id": i, "lang": "en", "kind": kind, "text": t})
        queries += [{"id": i, "lang": l, "kind": kind + "_sealion", "text": sealion[t][l]} for l in LANGS]
    queries += [{"id": q["id"], "lang": "km", "kind": "original_expert_km", "text": q["km"]} for q in qs if q["km"]]
    write_json(os.path.join(D, "queries.json"), {"sealion": sealion, "queries": queries})
    log(f"{len(queries)} queries")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", choices=["reword", "translate"], required=True)
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    qs = expert_questions()
    if a.step == "reword":
        reword(qs)
    else:
        translate(qs, a.quant)


if __name__ == "__main__":
    main()
