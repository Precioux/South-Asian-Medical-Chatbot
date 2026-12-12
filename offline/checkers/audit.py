#!/usr/bin/env python
"""Audit a 30% sample of the translations (chunks and bank items), with two signals that catch different errors.

  back-translation  the translation goes back to English with a fresh prompt (no context, no term list) and is
                    compared with the original: chrF++ and numbers lost in the round trip. COMET is added by
                    audit_comet.py. This catches dropped or added content.
  meaning check     the model reads the English and the translation side by side and rates the difference none /
                    minor / major. This catches a word in the wrong sense ("dose" written as "price") that a
                    back-translation can hide. Known errors are fed in first as canaries (data/qe_canaries.json);
                    one correct canary gets "minor", so only "major" counts.

The report ranks texts for native review: tier 1 = both signals, 2 = meaning check only, 3 = round trip only.
The sample is stratified (chunk source type, item type) with seed 0, and is the same in every language.

    <vLLM python> -m offline.checkers.audit --part chunks --quant fp8     after translate_chunks.py
    <vLLM python> -m offline.checkers.audit --part qa --quant fp8         after clean_bank.py
    <vLLM python> -m offline.checkers.audit --part report                 no model
"""
import argparse, collections, csv, json, os, random, re

from offline.common import CHUNKS, LANGS, LLM, OFFLINE, OUT, QA, log, read_json, read_jsonl, write_json, write_jsonl, write_text
from offline.checkers.checks import number_diff

D = os.path.join(OUT, "audit")
FRAC, LOW_CHRF = 0.30, 40.0
KINDS = {"chunk": ("chunk",), "Q&A question": ("qa_q", "qa_qr"), "Q&A paraphrase": ("qa_p0", "qa_p1", "qa_pr0", "qa_pr1"),
         "Q&A answer": ("qa_a",)}
BT_SYSTEM = ("Translate the user's text from {lang} into English. Output only the English translation, nothing else. "
             "Keep numbers, units and the markdown layout as they are.")
QE_SYSTEM = """You are a bilingual medical reviewer for {lang}. Compare an English text from a clinical guideline \
or its question bank with its {lang} translation, and report meaning errors that could mislead a health worker: a word \
used in the wrong sense (e.g. "dose" translated as "price", "Disability" in the ABCDE survey as "handicap"), a wrong \
route or action (e.g. "swallow" for an intravenous drug), information added or missing, a changed number, unit or \
negation. Ignore style, word order and English kept in brackets. severity: "none" if the meaning is the same, \
"minor" if slightly off but not misleading, "major" if a health worker could act wrongly. errors: at most 5, each \
under 25 words, quoting the {lang} words. Give the severity first."""
# maxLength bounds the output: without it the model sometimes wrote one error string until the token limit
QE_SCHEMA = {"type": "object", "required": ["severity", "errors"],
             "properties": {"severity": {"type": "string", "enum": ["none", "minor", "major"]},
                            "errors": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 160}}}}
SEV_RE = re.compile(r'"severity"\s*:\s*"(none|minor|major)"')
ERR_RE = re.compile(r'"((?:[^"\\]|\\.){3,})"')


def stratified(items, key, idkey):
    rnd, groups, out = random.Random(0), collections.defaultdict(list), []
    for x in items:
        groups[key(x)].append(x)
    for k in sorted(groups):
        g = sorted(groups[k], key=lambda x: x[idkey])
        rnd.shuffle(g)
        out += g[:max(1, round(FRAC * len(g)))]
    return out


def sample(part):
    """(key, lang, English, translation) of the sampled texts. Rewritten questions (clean_bank.py) get their own keys
    (qa_qr / qa_pr) so the old question's cached result is not reused."""
    jobs = []
    if part == "chunks":
        for c in stratified(read_jsonl(CHUNKS), lambda c: c["source_type"], "chunk_id"):
            jobs += [(f"chunk|{c['chunk_id']}|{l}", l, c["text_en"], c[f"text_{l}"]) for l in LANGS if c.get(f"text_{l}")]
        return jobs
    for r in stratified(read_jsonl(QA), lambda r: r["type"], "qa_id"):
        for l in (l for l in LANGS if l in r["answer"]):
            rq = "r" if l in r.get("rewritten", []) else ""
            jobs += [(f"qa_q{rq}|{r['qa_id']}|{l}", l, r["question"]["en"], r["question"][l]),
                     (f"qa_a|{r['qa_id']}|{l}", l, r["answer"]["en"], r["answer"][l])]
            jobs += [(f"qa_p{rq}{k}|{r['qa_id']}|{l}", l, pe, p)
                     for k, (pe, p) in enumerate(zip(r["paraphrases"]["en"], r["paraphrases"].get(l, [])))]
    return jobs


def cached(name):
    return {r["key"]: r for r in read_jsonl(os.path.join(D, name))}


def back_translate(m, jobs):
    import sacrebleu
    done = cached("bt.jsonl")
    for lang in LANGS:
        todo = [j for j in jobs if j[1] == lang and j[0] not in done]
        for s in range(0, len(todo), 2000):
            b = todo[s:s + 2000]
            outs = m.gen(m.prompts(BT_SYSTEM.format(lang=LANGS[lang][1]), [t for *_, t in b]),
                         [m.budget(t, factor=3.0) for *_, t in b], script="vi")
            recs = []
            for (key, l, en, tr), ((bt, cut),) in zip(b, outs):
                miss, extra = number_diff(en, bt, "vi")             # English vs English: plain decimal points
                recs.append({"key": key, "lang": l, "en": en, "tr": tr, "bt": bt, "cut_off": cut,
                             "chrf": round(sacrebleu.sentence_chrf(bt, [en], word_order=2).score, 2),
                             "bt_missing_numbers": miss, "bt_extra_numbers": extra})
            write_jsonl(os.path.join(D, "bt.jsonl"), recs, mode="a")
            log(f"back-translation {lang}: {s + len(b)}/{len(todo)}")


def meaning_check(m, lang, pairs, max_tokens=1500):
    """(English, translation) pairs -> [{"severity", "errors"}]. Severity is the first JSON field, so when Khmer quotes
    use up the token budget it is still read from the cut-off text. No script mask: the reviewer quotes the translation."""
    from vllm import SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    sp = SamplingParams(temperature=0, max_tokens=max_tokens,
                        structured_outputs=StructuredOutputsParams(json=QE_SCHEMA, disable_any_whitespace=True))
    users = [f"English:\n{en}\n\n{LANGS[lang][1]} translation:\n{tr}" for en, tr in pairs]
    res = []
    for o in m.llm.generate(m.prompts(QE_SYSTEM.format(lang=LANGS[lang][1]), users), [sp] * len(users), use_tqdm=True):
        t = o.outputs[0].text
        try:
            j = json.loads(t)
            res.append({"severity": j["severity"], "errors": j.get("errors", [])})
        except (json.JSONDecodeError, KeyError):
            sev = SEV_RE.search(t)
            errs = ERR_RE.findall(t.split('"errors"', 1)[1]) if '"errors"' in t else []
            res.append({"severity": sev.group(1) if sev else "invalid", "errors": errs, "recovered": True})
    return res


def run_meaning_check(m, jobs):
    canaries = read_json(os.path.join(OFFLINE, "data", "qe_canaries.json"))
    got = [meaning_check(m, c["lang"], [(c["en"], c["tr"])])[0] for c in canaries]
    write_json(os.path.join(D, "qe_canaries.json"), [{**c, "got": g["severity"], "errors": g["errors"]}
                                                     for c, g in zip(canaries, got)])
    for c, g in zip(canaries, got):
        log(f"canary '{c['name']}': expected {c['expect']}, got {g['severity']}")
    done = cached("qe.jsonl")
    for lang in LANGS:
        todo = [j for j in jobs if j[1] == lang and j[0] not in done]
        for s in range(0, len(todo), 4000):
            b = todo[s:s + 4000]
            outs = meaning_check(m, lang, [(en, tr) for _, _, en, tr in b])
            write_jsonl(os.path.join(D, "qe.jsonl"), [{"key": k, "lang": l, **r} for (k, l, _, _), r in zip(b, outs)], mode="a")
            log(f"meaning check {lang}: {s + len(b)}/{len(todo)}")


def report():
    current = {j[0] for part in ("chunks", "qa") for j in sample(part)}     # drop results of texts no longer in use
    bt = {k: v for k, v in cached("bt.jsonl").items() if k in current}
    qe = {k: v for k, v in cached("qe.jsonl").items() if k in current}
    comet = read_json(os.path.join(D, "comet.json"), {})
    kind_of = lambda key: next(n for n, pre in KINDS.items() if key.split("|")[0] in pre)
    L = ["# Translation audit (30% sample)", "",
         "## Back-translation", "", "chrF++ of the back-translation against the English (0-100); COMET wmt22-comet-da "
         "with src = translation, mt = back-translation, ref = English.", "",
         "| lang | kind | texts | mean chrF++ | median | < 40 | numbers lost | mean COMET |", "|---|---|---|---|---|---|---|---|"]
    for lang in LANGS:
        for kind in KINDS:
            xs = [v for k, v in bt.items() if v["lang"] == lang and kind_of(k) == kind]
            if xs:
                sc, cm = sorted(x["chrf"] for x in xs), [comet[x["key"]] for x in xs if x["key"] in comet]
                L.append(f"| {lang} | {kind} | {len(xs)} | {sum(sc) / len(sc):.1f} | {sc[len(sc) // 2]:.1f} | "
                         f"{sum(s < LOW_CHRF for s in sc)} | {sum(bool(x['bt_missing_numbers']) for x in xs)} | "
                         + (f"{sum(cm) / len(cm):.3f}" if cm else "-") + " |")
    L += ["", "## Meaning-check canaries", "", "| canary | expected | got |", "|---|---|---|"]
    L += [f"| {c['name']} | {c['expect']} | {c['got']} |" for c in read_json(os.path.join(D, "qe_canaries.json"), [])]
    L += ["", "## Meaning check", "", "| lang | kind | texts | none | minor | major |", "|---|---|---|---|---|---|"]
    for lang in LANGS:
        for kind in KINDS:
            c = collections.Counter(v["severity"] for k, v in qe.items() if v["lang"] == lang and kind_of(k) == kind)
            if c:
                L.append(f"| {lang} | {kind} | {sum(c.values())} | {c['none']} | {c['minor']} | {c['major']} |")

    def tier(x):
        q = qe.get(x["key"], {}).get("severity") == "major"
        b = x["chrf"] < LOW_CHRF or bool(x["bt_missing_numbers"])
        return 1 if q and b else 2 if q else 3 if b else 0
    flagged = sorted((x for x in bt.values() if tier(x)), key=lambda x: (tier(x), x["chrf"]))
    cites = {c["chunk_id"]: c["citation"] for c in read_jsonl(CHUNKS)}
    tc = collections.Counter((x["lang"], tier(x)) for x in flagged)
    L += ["", "## Review list", "", "| lang | tier 1: both signals | tier 2: meaning check only | tier 3: round trip only |",
          "|---|---|---|---|"] + [f"| {l} | {tc[(l, 1)]} | {tc[(l, 2)]} | {tc[(l, 3)]} |" for l in LANGS]
    L += ["", f"{len(flagged)} texts -> `bt_review.csv` (English / translation / back-translation side by side)."]
    with open(os.path.join(D, "bt_review.csv"), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["tier", "key", "lang", "guideline section", "meaning check", "meaning errors", "chrF++", "COMET",
                    "numbers lost", "english", "translation", "back_translation", "reviewer_ok", "reviewer_correction",
                    "reviewer_notes"])
        for x in flagged:
            q = qe.get(x["key"], {})
            cid = re.sub(r"_q\d+$", "", x["key"].split("|")[1])
            w.writerow([tier(x), x["key"], x["lang"], cites.get(cid, ""), q.get("severity", ""), " | ".join(q.get("errors", [])),
                        x["chrf"], comet.get(x["key"], ""), " ".join(x["bt_missing_numbers"]), x["en"], x["tr"], x["bt"], "", "", ""])
    write_text(os.path.join(D, "report.md"), L)
    log(f"wrote {D}/report.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=["chunks", "qa", "report"], required=True)
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    if a.part != "report":
        jobs = sample(a.part)
        log(f"audit {a.part}: {len(jobs)} texts")
        m = LLM(quant=a.quant)
        back_translate(m, jobs)
        run_meaning_check(m, jobs)
    report()


if __name__ == "__main__":
    main()
