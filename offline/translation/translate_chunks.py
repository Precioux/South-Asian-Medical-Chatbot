#!/usr/bin/env python
"""Translate every guideline chunk into Khmer, Lao and Vietnamese with SEA-LION-v4-27B-IT, so an answer on the phone
can show its source excerpt in the health worker's language.

Before the chunks, the model writes a term list per section (English term, its clinical translation, its meaning
here). Without it, "Disability" and "Exposure" in the ABCDE survey came out in their everyday sense. Each chunk is then
translated greedily with the section name and the relevant terms in the prompt, and the output is checked against the
English (checkers/checks.py). A chunk that fails a check gets 3 sampled retries and keeps the candidate with the fewest failures.
Section titles are translated too, for the citations.

Whatever still fails is listed for native review. Fixes for those come from repair_translations.py (or a reviewer)
in translate/fixes.<lang>.jsonl; `--report` applies them, re-runs every check and rebuilds the output without a GPU.

    <vLLM python> -m offline.translation.translate_chunks --quant fp8 [--limit 20]
    <vLLM python> -m offline.translation.translate_chunks --report

In:  config.yaml offline.chunks (prepare_chunks.py)
Out: out/offline/chunks_256.translated.jsonl, out/offline/translate/ (caches, terms, titles, report, review sheet)
"""
import argparse, collections, csv, os, re

from offline.common import CHUNKS, LANGS, LLM, OUT, ROOT, log, read_config, read_json, read_jsonl, write_json, write_jsonl, write_text
from offline.checkers.checks import check, normalise

D = os.path.join(OUT, "translate")
FAILS = ("numbers", "units", "negation", "drugs", "script", "foreign_script", "loop", "cut_off", "too_short",
         "added_content", "comparators", "number_order")

SYSTEM = ("You are a medical translator for Cambodian, Lao and Vietnamese health workers. Translate the user's text "
          "from English into {lang}. Output only the {lang} translation, nothing else. Keep every number, unit, range "
          "and symbol exactly as written, with Western digits (0-9) and '.' as the decimal point. Never drop a "
          "negation (not, no, never, avoid). Keep drug names and abbreviations (e.g. GCS, SpO2, IV) in their original "
          "Latin spelling. Keep the markdown layout (headings, list markers, table pipes) and translate the text "
          "inside table cells. The text to translate is between <text> and </text>; translate all of it, every "
          "sentence, including descriptions of figures or diagrams. Do not output the tags. Translate only that "
          "text and stop where it stops: if it ends in the middle of a sentence, table, list or flowchart, end your "
          "translation at the same point; never complete or extend it, never add rows, steps or numbers.\n"
          "Translate the clinical meaning in context, not word by word: use the term a {lang}-speaking doctor or nurse "
          "would use, never the everyday sense of a word that has a clinical sense here (e.g. in the ABCDE primary "
          "survey, 'Disability' means neurological status and 'Exposure' means undressing the patient to examine "
          "them). The user message gives the guideline section as context (do not translate it) and a term list for "
          "this section: use those translations. Add the English "
          "in brackets after the {lang} term ONLY for named steps of a mnemonic, score or protocol (ABCDE, AVPU, "
          "LOOK/FEEL/LISTEN/MEASURE/DO, ...) and for rare technical terms with no established {lang} term, once per "
          "term. Never add English after common words (patient, emergency, shock, asthma, bleeding, ...).")
TERMS_SYSTEM = ("You prepare the translation of a national clinical practice guideline from English into {lang} for "
                "health workers. From the guideline text below, list the clinical terms whose translation needs care: "
                "technical terms, expansions of abbreviations, named steps of mnemonics, scores and protocols "
                "(e.g. ABCDE, AVPU), and words that have a special clinical meaning in this context (e.g. 'Disability' "
                "in ABCDE = neurological status, 'Exposure' = undressing to examine). For each give the standard {lang} "
                "term a {lang}-speaking doctor or nurse uses, in the clinical meaning of this context, never the "
                "everyday meaning, and a few English words on that meaning. Leave out drug names and abbreviations that "
                "stay in Latin script (GCS, SpO2, IV). At most 40 terms, most important first.")
TERMS_SCHEMA = {"type": "object", "required": ["terms"], "properties": {"terms": {"type": "array", "maxItems": 40, "items": {
    "type": "object", "required": ["en", "translation", "meaning"],
    "properties": {"en": {"type": "string"}, "translation": {"type": "string"}, "meaning": {"type": "string"}}}}}}
TITLE_SYSTEM = ("You are a medical translator. Translate this heading of a clinical practice guideline from English "
                "into {lang}. Output only the translated heading on one line. Keep abbreviations, drug names, Roman "
                "numerals and numbering as written.")


def translate_titles(m, chunks, path):
    titles = read_json(path, {})
    src = sorted({c["section_title"] for c in chunks} | {c["subsection"] for c in chunks if c.get("subsection")})
    for lang, (_, name) in LANGS.items():
        have = titles.setdefault(lang, {})
        todo = [s for s in src if s not in have]
        if todo:
            outs = m.gen(m.prompts(TITLE_SYSTEM.format(lang=name), todo), 128, script=lang)
            have.update({s: o[0][0].split("\n")[0].strip() for s, o in zip(todo, outs)})
            write_json(path, titles)
    return titles


def section_terms(m, all_chunks, sections, lang, path, window=12000):
    """Term list per section, read from the section's whole English text in windows; the first translation of a term
    wins. Saved for native review."""
    terms = read_json(path, {})
    jobs = []
    for s in sorted(set(sections) - {int(k) for k in terms}):
        cs = [c for c in all_chunks if c["section_number"] == s]
        text, last = "", ""
        for c in cs:                                                    # chunks overlap: skip the repeated text
            t = c["text_en"]
            text += "\n\n" + (t if not last or last not in t else t.split(last, 1)[1])
            last = t[-200:]
        head = f"Section: {cs[0]['citation'].split(', p')[0]}\n\n"
        jobs += [(s, head + text[i:i + window]) for i in range(0, len(text), window)]
    if not jobs:
        return terms
    log(f"terms {lang}: {len(jobs)} prompts")
    outs = m.gen_json(TERMS_SYSTEM.format(lang=LANGS[lang][1]), [u for _, u in jobs], TERMS_SCHEMA, 3000, script=lang)
    for (s, _), (o,) in zip(jobs, outs):
        have = terms.setdefault(str(s), [])
        seen = {t["en"].lower() for t in have}
        for t in (o or {}).get("terms", []):
            if t["en"].strip() and t["translation"].strip() and t["en"].lower() not in seen:
                have.append(t)
                seen.add(t["en"].lower())
    write_json(path, terms)
    return terms


def user_msg(c, terms):
    """Section as context + the section's terms that occur in this chunk + the text. The previous chunk is not given:
    the model translated it as part of the excerpt."""
    parts = [f"Context, do not translate. Guideline section: {c['citation'].split(', p')[0]}"
             + (f" > {c['subsection']}" if c.get("subsection") else "")]
    low = c["text_en"].lower()
    use = [t for t in terms if re.search(r"(?<![a-z])" + re.escape(t["en"].lower()) + r"(?![a-z])", low)]
    if use:
        parts.append("Term list for this section (use these translations):\n"
                     + "\n".join(f"- {t['en']} = {t['translation']}" for t in use))
    return "\n\n".join(parts) + f"\n\n<text>\n{c['text_en']}\n</text>"


def translate_lang(m, chunks, lang, terms, retries, batch=512):
    path = os.path.join(D, f"cache.{lang}.jsonl")
    done = {r["chunk_id"] for r in read_jsonl(path)}
    todo = [c for c in chunks if c["chunk_id"] not in done]
    log(f"{lang}: {len(todo)} chunks to translate ({len(done)} cached)")
    for s in range(0, len(todo), batch):
        part = todo[s:s + batch]
        ps = m.prompts(SYSTEM.format(lang=LANGS[lang][1]),
                       [user_msg(c, terms.get(str(c["section_number"]), [])) for c in part])
        mx = [m.budget(c["text_en"]) for c in part]
        recs = []
        for c, ((text, cut),) in zip(part, m.gen(ps, mx, script=lang)):
            fails, info = check(c["text_en"], text, lang, cut)
            recs.append({"chunk_id": c["chunk_id"], "text": text, "fails": fails, "info": info, "attempt": "greedy"})
        bad = [i for i, r in enumerate(recs) if r["fails"]]
        if bad and retries:
            log(f"{lang}: {len(bad)}/{len(part)} failed a check, sampling {retries} more each")
            samples = m.gen([ps[i] for i in bad], [mx[i] for i in bad], temperature=0.4, n=retries, seed=s + 1, script=lang)
            for i, cands in zip(bad, samples):
                for k, (text, cut) in enumerate(cands):
                    fails, info = check(part[i]["text_en"], text, lang, cut)
                    if len(fails) < len(recs[i]["fails"]):
                        recs[i].update(text=text, fails=fails, info=info, attempt=f"sample{k + 1}")
        write_jsonl(path, recs, mode="a")
        log(f"{lang}: batch done, {sum(bool(r['fails']) for r in recs)} still failing")


def build(chunks, titles, cache, fixes):
    """Cache + fixes -> output file, with every text normalised and checked again."""
    stats = {lang: collections.Counter() for lang in LANGS}
    flagged, out = [], []
    for c in chunks:
        c = {**c, "metadata": {**c.get("metadata", {}), "translation": {"model": "Gemma-SEA-LION-v4-27B-IT"}, "i18n": {}}}
        meta = c["metadata"]
        for lang in LANGS:
            r = cache[lang].get(c["chunk_id"])
            if r is None:
                continue
            fx = fixes[lang].get(c["chunk_id"])
            if fx and fx["verdict"] == "fixed" and fx.get("text"):
                r = {**r, "text": fx["text"], "attempt": "review_fix", "fails": []}
            text = normalise(c["text_en"], r["text"], lang)
            fails, info = check(c["text_en"], text, lang, "cut_off" in r["fails"])
            c[f"text_{lang}"] = text
            meta["translation"][lang] = {"ok": not fails, "fails": fails, "attempt": r["attempt"], **info}
            if fx:
                meta["translation"][lang]["review"] = {"by": fx.get("by", "claude"), "verdict": fx["verdict"],
                                                       "note": fx.get("note", "")}
                stats[lang][f"review_{fx['verdict']}"] += 1
            t = titles.get(lang, {})
            meta["i18n"][lang] = {"section_title": t.get(c["section_title"]), "subsection": t.get(c.get("subsection") or ""),
                                  "citation": c["citation"].replace(c["section_title"], t.get(c["section_title"], c["section_title"]), 1)}
            s = stats[lang]
            s["chunks"] += 1
            s["ok"] += not fails
            s["greedy"] += r["attempt"] == "greedy"
            s.update(fails)
            if fails:
                flagged.append({"chunk_id": c["chunk_id"], "lang": lang, "citation": c["citation"],
                                "failed_checks": ", ".join(fails), "extra_numbers": " ".join(info.get("extra", [])),
                                "missing_drugs": " ".join(info.get("missing_drugs", [])), "text_en": c["text_en"],
                                "translation": text, "reviewer_ok": "", "reviewer_correction": "", "reviewer_notes": ""})
        out.append(c)
    write_jsonl(CHUNKS, out)
    return stats, flagged


def report(chunks, stats, flagged):
    with open(os.path.join(D, "review_flagged.csv"), "w", encoding="utf-8-sig", newline="") as fh:   # BOM: Excel
        w = csv.DictWriter(fh, fieldnames=list(flagged[0]) if flagged else ["chunk_id"])
        w.writeheader()
        w.writerows(sorted(flagged, key=lambda x: (x["lang"], x["chunk_id"])))
    write_json(os.path.join(D, "report.json"), {"chunks": len(chunks), "stats": {k: dict(v) for k, v in stats.items()},
               "flagged": [{"chunk_id": f["chunk_id"], "lang": f["lang"], "fails": f["failed_checks"].split(", "),
                            "citation": f["citation"]} for f in flagged]})
    L = [f"# Chunk translation ({len(chunks)} chunks, SEA-LION-v4-27B-IT)", "",
         "| lang | translated | all checks pass | greedy kept | " + " | ".join(x.replace("_", " ") for x in FAILS) + " |",
         "|---" * (4 + len(FAILS)) + "|"]
    for lang, s in stats.items():
        L.append(f"| {lang} | {s['chunks']} | {s['ok']} ({100 * s['ok'] / max(1, s['chunks']):.1f}%) | {s['greedy']} | "
                 + " | ".join(str(s[x]) for x in FAILS) + " |")
    L += ["", "Failure columns count chunks that still fail that check after retries and fixes.", "",
          "Fixes (fixes.<lang>.jsonl): " + "; ".join(f"{l} fixed {s['review_fixed']}, false alarm {s['review_false_alarm']}, "
                                                     f"cannot fix {s['review_cannot_fix']}" for l, s in stats.items()),
          "", f"## For native review ({len(flagged)}, also in review_flagged.csv)", ""]
    L += [f"- `{f['chunk_id']}` {f['lang']}: {f['failed_checks']} ({f['citation']})" for f in flagged[:300]]
    write_text(os.path.join(D, "report.md"), L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quant", default=None, help="fp8 = weight-only FP8 (twice the KV cache on one A100)")
    ap.add_argument("--limit", type=int, default=0, help="first N chunks only (quick test)")
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--report", action="store_true", help="no model: apply fixes, re-check, rebuild output + report")
    a = ap.parse_args()
    all_chunks = read_jsonl(os.path.join(ROOT, read_config()["offline"]["chunks"]))
    chunks = all_chunks[: a.limit or None]
    os.makedirs(D, exist_ok=True)
    titles_path = os.path.join(D, "titles.json")
    if not a.report:
        m = LLM(quant=a.quant)
        translate_titles(m, chunks, titles_path)
        for lang in LANGS:
            terms = section_terms(m, all_chunks, {c["section_number"] for c in chunks}, lang,
                                  os.path.join(D, f"terms.{lang}.json"))
            translate_lang(m, chunks, lang, terms, a.retries)
    cache = {l: {r["chunk_id"]: r for r in read_jsonl(os.path.join(D, f"cache.{l}.jsonl"))} for l in LANGS}
    fixes = {l: {r["chunk_id"]: r for r in read_jsonl(os.path.join(D, f"fixes.{l}.jsonl"))} for l in LANGS}  # last wins
    stats, flagged = build(chunks, read_json(titles_path, {}), cache, fixes)
    report(chunks, stats, flagged)
    log(f"wrote {CHUNKS} and {D}/report.md")


if __name__ == "__main__":
    main()
