#!/usr/bin/env python
"""Fill text_km / text_lo / text_vi of the chunks with SEA-LION-v4-27B-IT (vLLM), plus translated section titles and
citations, so offline answers can show the cited excerpt in the user's language.

    <medbot python> offline/translate_chunks.py                 # all chunks (resumable)
    <medbot python> offline/translate_chunks.py --limit 20      # quick test
    <medbot python> offline/translate_chunks.py --report        # only rebuild the output + report from the cache

Model choice: best EN->km/lo/vi system in out/reverse_mt_report.md (__USERNAME__'s 100-chunk test: 90-95% of chunks pass
all checks, numbers 99.6%, no loops; NLLB is sentence-by-sentence and breaks tables).

Per (chunk, language): greedy first. The translation is checked (every English number and unit present, negation cue
kept, drug names still in Latin script, right script, no loop, not cut off). If a check fails, `--retries` sampled
candidates are drawn and the one with the fewest failed checks is kept. Chunks that still fail keep their best
translation but are listed in the report and marked `metadata.translation.<lang>.ok = false` for native review.

Inputs:  config.yaml `offline.chunks` (default out/pipeline/stage4_chunk/chunks_256.jsonl)
Outputs: out/offline/translate/cache.<lang>.jsonl     one line per chunk (resume)
         out/offline/translate/titles.json            section / subsection / chapter titles per language
         out/offline/chunks_256.translated.jsonl      chunks with text_km/lo/vi + metadata.i18n citations
         out/offline/translate/report.md, report.json
"""
import argparse, collections, json, os, re, sys, time, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mt_safety_test import DRUG_RE, EN_NEG, TGT_NEG, drug_found, multiset_hits, numbers, units  # noqa: E402  (stdlib only)
from pipeline.common import env, read_config  # noqa: E402
from normalize_digits import fix_decimal_commas, fix_units, number_diff, to_western  # noqa: E402


def normalise(en, tr, lang):
    """0-9 digits, safe decimal points, unit abbreviations (offline/normalize_digits.py)."""
    return fix_units(fix_decimal_commas(en, to_western(tr)[0])[0], lang)[0]

LANGS = {"km": ("khm", "Khmer"), "lo": ("lao", "Lao"), "vi": ("vie", "Vietnamese")}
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
SCRIPT_RE = {"km": re.compile(r"[ក-៿]"), "lo": re.compile(r"[຀-໿]")}
VI_MARKS = re.compile(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)


def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)


def read_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


# ---------------------------------------------------------------- checks
def right_script(t, lang):
    letters = [ch for ch in t if ch.isalpha()]
    if not letters:
        return True                                   # numbers / symbols only
    if lang in SCRIPT_RE:
        # tables full of drug names and abbreviations are mostly Latin; ask for target script in >= 30% of letters
        return len(SCRIPT_RE[lang].findall(t)) >= 0.3 * len(letters)
    if len(letters) < 20:                             # short Vietnamese can lack diacritics ("Cho 5 mg.")
        return True
    return len(VI_MARKS.findall(t)) >= 0.05 * len(letters)


def foreign_letters(t, lang):
    """Letters that are neither the target script, Latin nor Greek (e.g. Thai in Lao, Telugu in Khmer)."""
    allowed = {"km": {"KHMER"}, "lo": {"LAO"}, "vi": set()}[lang] | {"LATIN", "GREEK"}
    return sum(1 for ch in t if ch.isalpha() and unicodedata.name(ch, "UNKNOWN").split()[0] not in allowed)


def has_loop(t):
    m = re.search(r"(.{20,}?)\1{3,}", t or "", re.S)
    return bool(m) and bool(re.search(r"[^\W\d_]", m.group(1)))


# same drug, other name (a translation may use the other one, e.g. Vietnamese "adrenalin" for epinephrine)
DRUG_SYNONYMS = [{"epinephrine", "adrenaline", "adrenalin"}, {"norepinephrine", "noradrenaline", "noradrenalin"},
                 {"paracetamol", "acetaminophen"}, {"salbutamol", "albuterol"}, {"nitroglycerin", "nitroglycerine",
                 "glyceryl trinitrate"}, {"acetylcysteine", "n-acetylcysteine", "nac"}, {"lidocaine", "lignocaine"},
                 {"furosemide", "frusemide"}]
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def drug_ok(d, tr):
    names = next((s for s in DRUG_SYNONYMS if d in s), {d})
    return any(drug_found(n, tr) for n in names)


TAG_RE = re.compile(r"</?[a-zA-Z][^<>]{0,20}>")                     # <br>, <i>, <sup>: not comparators
NUM_SEQ = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")


def comparators_lost(en, tr):
    """A comparator symbol of the English is missing from the translation (>= written as 'below' passed every other
    check: s51 p? 'risk of MACE of >=1%' -> vi 'below 1%'). Mutation test 2026-12-10: catches 77% of flipped
    comparators, 2% of passing translations flagged."""
    en, tr = TAG_RE.sub(" ", en), TAG_RE.sub(" ", tr)
    return [x for x in "≥≤<>" if tr.count(x) < en.count(x)]


def number_order_broken(en, tr):
    """Every English number must appear in the translation in the same order (longest common subsequence). Catches
    numbers attached to the wrong drug / row (98% of swapped number pairs; 0.8% of passing translations flagged)."""
    a, b = NUM_SEQ.findall(en), NUM_SEQ.findall(to_western(tr)[0])
    if len(a) < 2:
        return False
    d = [0] * (len(b) + 1)
    for x in a:
        prev = 0
        for j, y in enumerate(b):
            cur = d[j + 1]
            d[j + 1] = prev + 1 if x == y else max(d[j + 1], d[j])
            prev = cur
    return d[-1] < len(a)


def check(en, tr, lang, cut_off):
    """Failed checks (empty list = all pass) + details."""
    code = LANGS[lang][0]
    fails, info = [], {}
    en, tr = en.translate(SUBSCRIPTS), tr.translate(SUBSCRIPTS)          # O₂ = O2
    ref = numbers(en)[0]
    strict, local = numbers(tr, code)
    hit = max(multiset_hits(ref, strict), multiset_hits(ref, local))
    info["numbers"] = f"{hit}/{len(ref)}"
    info["extra_numbers"] = max(0, len(strict) - hit)
    if hit < len(ref):
        fails.append("numbers")
    u_ref, u_tr = units(en), units(tr)
    if multiset_hits(u_ref, u_tr) < len(u_ref):
        fails.append("units")
    if EN_NEG.search(en) and not TGT_NEG[code].search(tr):
        fails.append("negation")
    drugs = sorted({d.lower() for d in DRUG_RE.findall(en)})
    missing = [d for d in drugs if not drug_ok(d, tr)]
    if missing:
        fails.append("drugs")
        info["missing_drugs"] = missing
    if not right_script(tr, lang):
        fails.append("script")
    if foreign_letters(tr, lang):
        fails.append("foreign_script")
    if has_loop(tr):
        fails.append("loop")
    if cut_off:
        fails.append("cut_off")
    if len(en) >= 40 and len(tr) < 0.5 * len(en):                  # normal char ratio 0.8-1.5 for km/lo/vi
        fails.append("too_short")
    # added content: numbers that are not in the English (the model continued a chunk cut mid-table / mid-flowchart,
    # or filled in a known table from memory). Small integers alone are usually words written as digits ("second
    # trimester" -> 2), so they count only when the translation is also much longer than usual.
    extra = number_diff(en, tr, lang)[1]
    big = [x for x in extra if "." in x or not x.isdigit() or int(x) > 10]
    info["extra"] = extra[:10]
    if len(big) >= 2 or (extra and len(en) >= 40 and len(tr) > 1.5 * len(en)):
        fails.append("added_content")
    lost = comparators_lost(en, tr)
    if lost:
        fails.append("comparators")
        info["lost_comparators"] = lost
    if hit == len(ref) and number_order_broken(en, tr):           # only when no number is missing (else 'numbers')
        fails.append("number_order")
    if not tr.strip():
        fails.append("empty")
    return fails, info


def clean(raw):
    t = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
    t = re.sub(r"^```\w*\n|\n```$", "", t).strip()
    t = re.sub(r"^\s*<text>\s*|\s*</text>\s*$", "", t).strip()
    lines = t.split("\n")
    while lines and re.search(r"(translat|here is|here's)[^\n]*:\s*$", lines[0], re.I) and lines[0].isascii():
        lines.pop(0)
    return "\n".join(lines).strip()


# ---------------------------------------------------------------- model
class Model:
    def __init__(self, path, max_len, gpu_mem=None, kv_dtype="auto", max_seqs=256, quant=None):
        """gpu_mem None = vLLM default (all memory it measures as free). The KV cache is the bottleneck on one
        A100-80GB (51 GB of bf16 weights leave ~36k tokens of bf16 KV); kv_dtype='fp8' doubles it."""
        from vllm import LLM
        from script_mask import ScriptMask                       # bans tokens with letters of other scripts
        kw = {"gpu_memory_utilization": gpu_mem} if gpu_mem else {}
        if quant:
            kw["quantization"] = quant                           # 'fp8' = weight-only FP8 (Marlin) on Ampere
        self.llm = LLM(model=path, dtype="bfloat16", max_model_len=max_len, kv_cache_dtype=kv_dtype,
                       max_num_seqs=max_seqs, limit_mm_per_prompt={"image": 0}, enable_prefix_caching=True,
                       logits_processors=[ScriptMask], **kw)
        self.tok = self.llm.get_tokenizer()

    def prompts(self, system, texts):
        return [self.tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": t}],
                                             tokenize=False, add_generation_prompt=True) for t in texts]

    def gen(self, prompts, max_tokens, temperature=0.0, n=1, seed=0, script=None):
        from vllm import SamplingParams
        sps = [SamplingParams(temperature=temperature, top_p=0.95 if temperature else 1.0, n=n, seed=seed,
                              max_tokens=m, repetition_penalty=1.0, extra_args={"script": script} if script else None)
               for m in max_tokens]
        outs = self.llm.generate(prompts, sps, use_tqdm=True)
        return [[(clean(o.text), o.finish_reason == "length") for o in out.outputs] for out in outs]

    def gen_json(self, system, users, schema, max_tokens, temperature=0.0, n=1, seed=0, script=None):
        """-> per prompt, a list of n parsed dicts (None when the JSON is cut off or invalid). `system` may be a list."""
        from vllm import SamplingParams
        from vllm.sampling_params import StructuredOutputsParams
        schemas = schema if isinstance(schema, list) else [schema] * len(users)
        mts = max_tokens if isinstance(max_tokens, list) else [max_tokens] * len(users)
        sps = [SamplingParams(temperature=temperature, top_p=0.95 if temperature else 1.0, n=n, seed=seed,
                              # no free whitespace between JSON tokens: the model could emit it until the
                              # token limit (audit canaries came back empty, 2026-11-28)
                              max_tokens=m, structured_outputs=StructuredOutputsParams(json=s, disable_any_whitespace=True),
                              extra_args={"script": script} if script else None)
               for s, m in zip(schemas, mts)]
        ps = (self.prompts(system, users) if isinstance(system, str) else
              [self.prompts(s, [u])[0] for s, u in zip(system, users)])
        res = []
        for out in self.llm.generate(ps, sps, use_tqdm=True):
            row = []
            for o in out.outputs:
                try:
                    row.append(json.loads(o.text) if o.finish_reason != "length" else None)
                except json.JSONDecodeError:
                    row.append(None)
            res.append(row)
        return res

    def budget(self, text, factor=8.0, cap=6144):
        """Khmer/Lao use ~3 Gemma tokens per English token; dense tables need more. Cut-offs are retried anyway."""
        return min(cap, max(256, int(factor * len(self.tok(text, add_special_tokens=False)["input_ids"])) + 64))


# ---------------------------------------------------------------- run
def translate_titles(model, chunks, path):
    titles = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    src = sorted({c["section_title"] for c in chunks} | {c["subsection"] for c in chunks if c.get("subsection")}
                 | {c["metadata"].get("chapter_title") for c in chunks if c["metadata"].get("chapter_title")})
    for lang, (_, lname) in LANGS.items():
        have = titles.setdefault(lang, {})
        todo = [s for s in src if s not in have]
        if not todo:
            continue
        log(f"titles {lang}: {len(todo)}")
        outs = model.gen(model.prompts(TITLE_SYSTEM.format(lang=lname), todo), [128] * len(todo), script=lang)
        for s, o in zip(todo, outs):
            have[s] = o[0][0].split("\n")[0].strip()
        json.dump(titles, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return titles


def section_terms(model, all_chunks, sections, lang, path, window=12000):
    """Per-section term list (EN -> lang, clinical meaning in context), from the section's whole English text in
    windows of `window` characters; first translation of a term wins. Saved for native review."""
    terms = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    todo = [s for s in sections if str(s) not in terms]
    if not todo:
        return terms
    jobs = []
    for s in todo:
        cs = [c for c in all_chunks if c["section_number"] == s]
        text, last = "", ""
        for c in cs:                                              # chunks overlap; skip text already added
            t = c["text_en"]
            text += "\n\n" + (t if not last or last not in t else t.split(last, 1)[1])
            last = t[-200:]
        head = f"Section: {cs[0]['citation'].split(', p')[0]}\n\n"
        for i in range(0, len(text), window):
            jobs.append((s, head + text[i:i + window]))
    log(f"terms {lang}: {len(todo)} sections, {len(jobs)} prompts")
    outs = model.gen_json(TERMS_SYSTEM.format(lang=LANGS[lang][1]), [u for _, u in jobs], TERMS_SCHEMA, 3000, script=lang)
    for (s, _), (o,) in zip(jobs, outs):
        have = terms.setdefault(str(s), [])
        seen = {t["en"].lower() for t in have}
        for t in (o or {}).get("terms", []):
            if t["en"].strip() and t["en"].lower() not in seen and t["translation"].strip():
                have.append(t)
                seen.add(t["en"].lower())
    json.dump(terms, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return terms


def user_msg(c, prev, terms):
    """Context (section + end of the previous chunk) + this section's terms that occur in the chunk + the text."""
    parts = [f"Context, do not translate. Guideline section: {c['citation'].split(', p')[0]}"
             + (f" > {c['subsection']}" if c.get("subsection") else "")]
    # The previous chunk's text is NOT given: the model translated it as part of the excerpt (2026-11-28, e.g.
    # s01_0007 began with Triage Levels IV-V from the context). The section term list carries the terminology.
    low = c["text_en"].lower()
    use = [t for t in terms if re.search(r"(?<![a-z])" + re.escape(t["en"].lower()) + r"(?![a-z])", low)]
    if use:
        parts.append("Term list for this section (use these translations):\n" +
                     "\n".join(f"- {t['en']} = {t['translation']}" for t in use))
    return "\n\n".join(parts) + f"\n\n<text>\n{c['text_en']}\n</text>"


def translate_lang(model, chunks, lang, cache_path, retries, prev=None, terms=None):
    done = {r["chunk_id"]: r for r in read_jsonl(cache_path)} if os.path.exists(cache_path) else {}
    todo = [c for c in chunks if c["chunk_id"] not in done]
    if not todo:
        return done
    lname = LANGS[lang][1]
    system = SYSTEM.format(lang=lname)
    log(f"{lang}: {len(todo)} chunks to translate ({len(done)} cached)")
    for s in range(0, len(todo), 512):                                  # write the cache every 512 chunks
        part = todo[s:s + 512]
        ps = model.prompts(system, [user_msg(c, (prev or {}).get(c["chunk_id"]),
                                            (terms or {}).get(str(c["section_number"]), [])) for c in part])
        mx = [model.budget(c["text_en"]) for c in part]
        greedy = model.gen(ps, mx, script=lang)
        recs = []
        for c, (cand,) in zip(part, greedy):
            fails, info = check(c["text_en"], cand[0], lang, cand[1])
            recs.append({"chunk_id": c["chunk_id"], "text": cand[0], "fails": fails, "info": info, "attempt": "greedy"})
        bad = [i for i, r in enumerate(recs) if r["fails"]]
        if bad and retries:
            log(f"{lang}: {len(bad)}/{len(part)} failed a check, sampling {retries} more each")
            samples = model.gen([ps[i] for i in bad], [mx[i] for i in bad], temperature=0.4, n=retries, seed=s + 1, script=lang)
            for i, cands in zip(bad, samples):
                for k, (txt, cut) in enumerate(cands):
                    fails, info = check(part[i]["text_en"], txt, lang, cut)
                    if len(fails) < len(recs[i]["fails"]):
                        recs[i].update(text=txt, fails=fails, info=info, attempt=f"sample{k + 1}")
        with open(cache_path, "a", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                done[r["chunk_id"]] = r
        log(f"{lang}: {len(done)}/{len(chunks)} done; failing after retries in this batch: "
            f"{sum(bool(r['fails']) for r in recs)}")
    return done


def citation(c, titles, lang):
    """Same format as the English citation (Ch. I §10 <title>, p. 87), with the section title translated."""
    t = titles.get(lang, {}).get(c["section_title"], c["section_title"])
    return c["citation"].replace(c["section_title"], t, 1) if c["section_title"] in c["citation"] else c["citation"]


def load_fixes(lang):
    """Reviewed fixes of flagged translations (out/offline/translate/fixes.<lang>.jsonl, written by a Claude review agent):
    {chunk_id, verdict: fixed | false_alarm | cannot_fix, text (only for fixed), note}. A fixed text replaces the cached
    translation and goes through the same checks; every fix is tagged in metadata.translation.<lang>.review so it stays
    visible for native review. Later lines win."""
    p = os.path.join(ROOT, "out", "offline", "translate", f"fixes.{lang}.jsonl")
    return {r["chunk_id"]: r for r in read_jsonl(p)} if os.path.exists(p) else {}


def build(chunks, caches, titles, out_path, model_name):
    stats = {lang: collections.Counter() for lang in LANGS}
    fixes = {lang: load_fixes(lang) for lang in LANGS}
    flagged, review = [], []
    with open(out_path, "w", encoding="utf-8") as f:
        for c in chunks:
            c = json.loads(json.dumps(c))
            meta = c.setdefault("metadata", {})
            meta["translation"] = {"model": model_name}
            meta["i18n"] = {}
            for lang in LANGS:
                r = caches[lang].get(c["chunk_id"])
                if r is None:
                    continue
                fx = fixes[lang].get(c["chunk_id"])
                if fx and fx.get("verdict") == "fixed" and fx.get("text"):
                    r = {**r, "text": fx["text"], "attempt": "review_fix", "fails": []}
                # normalise, then re-run the checks on the result (check fixes apply without the GPU)
                text = normalise(c["text_en"], r["text"], lang)
                fails, info = check(c["text_en"], text, lang, "cut_off" in r["fails"])
                r = {**r, "text": text, "fails": fails, "info": info}
                c[f"text_{lang}"] = r["text"]
                meta["translation"][lang] = {"ok": not r["fails"], "fails": r["fails"], "attempt": r["attempt"], **r["info"]}
                if fx:
                    meta["translation"][lang]["review"] = {"by": fx.get("by", "claude"), "verdict": fx["verdict"],
                                                           "note": fx.get("note", "")}
                    stats[lang][f"review_{fx['verdict']}"] += 1
                meta["i18n"][lang] = {"section_title": titles.get(lang, {}).get(c["section_title"]),
                                      "subsection": titles.get(lang, {}).get(c.get("subsection") or ""),
                                      "citation": citation(c, titles, lang)}
                stats[lang]["chunks"] += 1
                stats[lang]["ok"] += not r["fails"]
                stats[lang][f"attempt_{r['attempt']}"] += 1
                for x in r["fails"]:
                    stats[lang][f"fail_{x}"] += 1
                if r["fails"]:
                    flagged.append((c["chunk_id"], lang, r["fails"], c["citation"]))
                    review.append({"chunk_id": c["chunk_id"], "lang": lang, "citation": c["citation"],
                                   "failed_checks": ", ".join(r["fails"]),
                                   "extra_numbers": " ".join(r["info"].get("extra", [])),
                                   "missing_drugs": " ".join(r["info"].get("missing_drugs", [])),
                                   "text_en": c["text_en"], "translation": c[f"text_{lang}"],
                                   "reviewer_ok": "", "reviewer_correction": "", "reviewer_notes": ""})
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    # native-review sheet: one row per flagged chunk and language (UTF-8 with BOM so Excel shows Khmer/Lao)
    import csv
    path = os.path.join(os.path.dirname(out_path), "translate", "review_flagged.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(review[0]) if review else ["chunk_id"])
        w.writeheader()
        w.writerows(sorted(review, key=lambda x: (x["lang"], x["chunk_id"])))
    return stats, flagged


def main():
    cfg = read_config()
    oc = cfg.get("offline", {})
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", default=oc.get("chunks", "out/pipeline/stage4_chunk/chunks_256.jsonl"))
    ap.add_argument("--model", default=None, help="default: <env.models_dir>/Gemma-SEA-LION-v4-27B-IT")
    ap.add_argument("--langs", default="km,lo,vi")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--gpu-mem", type=float, default=None, help="default: vLLM default")
    ap.add_argument("--kv-dtype", default="auto", help="auto (bf16) or fp8")
    ap.add_argument("--quant", default=None, help="e.g. fp8 (weight-only on A100: half the weight memory, more KV)")
    ap.add_argument("--report", action="store_true", help="no model: rebuild output + report from the cache")
    ap.add_argument("--redo", default="", help="comma list of checks (e.g. added_content,numbers): cached "
                    "translations failing them now are moved to cache.<lang>.redo_backup.jsonl and translated again")
    a = ap.parse_args()
    a.model = a.model or os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT")
    src = a.chunks if os.path.isabs(a.chunks) else os.path.join(ROOT, a.chunks)
    all_chunks = read_jsonl(src)
    chunks = all_chunks[: a.limit or None]
    prev = {}                                                     # chunk_id -> previous chunk's text, same section
    for p_, c in zip([None] + all_chunks[:-1], all_chunks):
        if p_ and p_["section_number"] == c["section_number"]:
            prev[c["chunk_id"]] = p_["text_en"]
    base = os.path.splitext(os.path.basename(src))[0]
    D = os.path.join(ROOT, "out", "offline", "translate")
    os.makedirs(D, exist_ok=True)
    langs = a.langs.split(",")
    titles_path = os.path.join(D, "titles.json")
    if a.redo and not a.report:
        want, by_id = set(a.redo.split(",")), {c["chunk_id"]: c for c in chunks}
        for lang in langs:
            p = os.path.join(D, f"cache.{lang}.jsonl")
            if not os.path.exists(p):
                continue
            keep, redo = [], []
            for r in read_jsonl(p):
                c = by_id.get(r["chunk_id"])
                f = check(c["text_en"], r["text"], lang, "cut_off" in r["fails"])[0] if c else []
                (redo if want & set(f) else keep).append(r)
            with open(os.path.join(D, f"cache.{lang}.redo_backup.jsonl"), "a", encoding="utf-8") as fh:
                for r in redo:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            with open(p + ".tmp", "w", encoding="utf-8") as fh:
                for r in keep:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(p + ".tmp", p)
            log(f"redo {lang}: {len(redo)} chunks fail {sorted(want)}, translating them again")
    if not a.report:
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        model = Model(a.model, a.max_len, a.gpu_mem, a.kv_dtype, quant=a.quant)
        log(f"loaded {a.model}")
        translate_titles(model, chunks, titles_path)
        sections = sorted({c["section_number"] for c in chunks})
        for lang in langs:
            terms = section_terms(model, all_chunks, sections, lang, os.path.join(D, f"terms.{lang}.json"))
            translate_lang(model, chunks, lang, os.path.join(D, f"cache.{lang}.jsonl"), a.retries, prev, terms)
    titles = json.load(open(titles_path, encoding="utf-8")) if os.path.exists(titles_path) else {}
    caches = {lang: ({r["chunk_id"]: r for r in read_jsonl(p)} if os.path.exists(p := os.path.join(D, f"cache.{lang}.jsonl")) else {})
              for lang in LANGS}
    out_path = os.path.join(ROOT, "out", "offline", f"{base}.translated.jsonl")
    stats, flagged = build(chunks, caches, titles, out_path, os.path.basename(a.model.rstrip("/")))
    json.dump({"chunks": len(chunks), "stats": {k: dict(v) for k, v in stats.items()},
               "flagged": [{"chunk_id": i, "lang": l, "fails": f, "citation": c} for i, l, f, c in flagged]},
              open(os.path.join(D, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lines = [f"# Chunk translation ({base}, {len(chunks)} chunks, {os.path.basename(a.model.rstrip('/'))})", "",
             "| lang | translated | all checks pass | greedy ok | fixed by sampling | numbers | units | negation | drugs | script | foreign script | loop | cut off | too short | added content | comparators | number order |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for lang, s in stats.items():
        n = s["chunks"] or 1
        lines.append(f"| {lang} | {s['chunks']} | {s['ok']} ({100 * s['ok'] / n:.1f}%) | {s['attempt_greedy']} | "
                     f"{s['chunks'] - s['attempt_greedy']} | " + " | ".join(str(s[f'fail_{x}']) for x in
                     ("numbers", "units", "negation", "drugs", "script", "foreign_script", "loop", "cut_off", "too_short",
                      "added_content", "comparators", "number_order")) + " |")
    lines += ["", "Failure columns count chunks that still fail that check after retries. "
              "\"fixed by sampling\" = the kept translation is a sampled one (it had fewer failed checks than greedy).",
              "", "Review agent (fixes.<lang>.jsonl): " + "; ".join(
                  f"{lang} fixed {s['review_fixed']}, false alarm {s['review_false_alarm']}, cannot fix {s['review_cannot_fix']}"
                  for lang, s in stats.items()),
              "", f"## Chunks for native review ({len(flagged)})", ""]
    lines += [f"- `{i}` {l}: {', '.join(f)} ({c})" for i, l, f, c in flagged[:300]]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log(f"wrote {out_path} and {os.path.join(D, 'report.md')}")


if __name__ == "__main__":
    main()
