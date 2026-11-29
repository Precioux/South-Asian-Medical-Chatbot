#!/usr/bin/env python
"""Quality audit of the offline outputs, after offline/run_all.sh. SEA-LION-v4-27B-IT via vLLM (same env).

    <medbot python> offline/audit.py --quant fp8                    # both stages (resumable)
    <medbot python> offline/audit.py --stages consistency
    <medbot python> offline/audit.py --stages report                 # no model: rebuild reports from the caches

Stages (out/offline/audit/):
  consistency  Every yes/no question in the Q&A bank (Can/Is/Should/Does ...): does the English answer's yes/no
               agree with the rest of the answer and with the question? (The judge passed "Q: head injury 2 months
               ago, can they get tPA? A: Yes, recent injury is a contraindication".) Inconsistent items are listed
               in consistency.jsonl; offline/generate_qa.py --stages build drops them.
  bt           Back-translation check on a 30% sample (seed 0, same ids in every language, stratified by chunk
               source_type / Q&A type): translation -> English with a fresh prompt (no context, no term list,
               output limited to Latin script), compared with the English original: chrF++ (sacrebleu, word order 2)
               and numbers. COMET is added by offline/comet_scores.py (separate env). Low scores ->
               bt_review.csv with English / translation / back-translation side by side.
  report       audit/report.md + numbers for the final report.
"""
import argparse, collections, csv, json, os, random, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_chunks import LANGS, Model, log, read_jsonl  # noqa: E402
from normalize_digits import number_diff  # noqa: E402
from pipeline.common import env  # noqa: E402

D = os.path.join(ROOT, "out", "offline", "audit")
CHUNKS = os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl")
QA = os.path.join(ROOT, "out", "offline", "qa_bank.jsonl")
YESNO = re.compile(r"^\s*(can|could|is|are|should|does|do|did|must|may|will|would|has|have|was|were)\b", re.I)

CONS_SYSTEM = """You check question-answer pairs of a medical assistant for logical consistency. The question is a \
yes/no question. Read the answer as a whole. consistent = true if what the answer says (taken as a whole) gives a \
clear, non-contradictory answer to the question; false if the answer starts with "Yes" but the rest means "no" (or \
the reverse), or the answer contradicts itself. Judge only the logic, not the medical facts."""
CONS_SCHEMA = {"type": "object", "required": ["consistent", "reason"],
               "properties": {"consistent": {"type": "boolean"}, "reason": {"type": "string"}}}
QE_SYSTEM = """You are a bilingual medical reviewer for {lang}. Compare an English text from a clinical guideline \
or its question bank with its {lang} translation, and report meaning errors that could mislead a health worker: a word \
used in the wrong sense (e.g. "dose" translated as "price", "Disability" in the ABCDE survey as "handicap"), a wrong \
route or action (e.g. "swallow" for an intravenous drug), information added or missing, a changed number, unit or \
negation. Ignore style, word order and English kept in brackets. severity: "none" if the meaning is the same, \
"minor" if slightly off but not misleading, "major" if a health worker could act wrongly. errors: at most 5, each \
under 25 words, quoting the {lang} words. Give the severity first."""
QE_SCHEMA = {"type": "object", "required": ["severity", "errors"],
             "properties": {"severity": {"type": "string", "enum": ["none", "minor", "major"]},
                            "errors": {"type": "array", "maxItems": 5, "items": {"type": "string", "maxLength": 160}}}}
# maxLength bounds the output: without it the model sometimes wrote one error string until the token limit
# (2026-11-28: 2 of 6 canaries came back as invalid JSON)
BT_SYSTEM = ("Translate the user's text from {lang} into English. Output only the English translation, nothing else. "
             "Keep numbers, units and the markdown layout as they are.")


def chrf(hyp, ref):
    import sacrebleu
    return sacrebleu.sentence_chrf(hyp, [ref], word_order=2).score


def stratified(items, key, frac, seed=0):
    rnd = random.Random(seed)
    groups = collections.defaultdict(list)
    for x in items:
        groups[key(x)].append(x)
    out = []
    for k in sorted(groups):
        g = sorted(groups[k], key=lambda x: x["_id"])
        rnd.shuffle(g)
        out += g[:max(1, round(frac * len(g)))]
    return out


def load(name):
    p = os.path.join(D, name)
    return {r["key"]: r for r in read_jsonl(p)} if os.path.exists(p) else {}


def append(name, recs):
    with open(os.path.join(D, name), "a", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def stage_consistency(m, qa):
    done = load("consistency.jsonl")
    todo = [r for r in qa if YESNO.match(r["question"]["en"]) and r["qa_id"] not in done]
    log(f"consistency: {len(todo)} yes/no items ({len(done)} cached)")
    if not todo:
        return
    users = [f"Question: {r['question']['en']}\nAnswer: {r['answer']['en']}" for r in todo]
    outs = m.gen_json(CONS_SYSTEM, users, CONS_SCHEMA, 200, script="vi")          # 'vi' mask = Latin/Greek only
    append("consistency.jsonl", [{"key": r["qa_id"], "consistent": (o or {}).get("consistent", True),
                                  "reason": (o or {}).get("reason", "invalid json")} for r, (o,) in zip(todo, outs)])


EXTRA_IDS = set()          # --add-new: items audited in full on top of the frozen sample (set in main)


def bt_jobs(chunks, qa, frac):
    """(key, lang, english, translation) for the sample; same ids in every language. With --add-new the Q&A sample is
    the one already in bt.jsonl (frozen: a bigger bank would shift the stratified draw) plus EXTRA_IDS. Rewritten
    questions (offline/clean_bank.py) get new keys (qa_qr / qa_pr), so the old question's cached result is not reused."""
    for c in chunks:
        c["_id"] = c["chunk_id"]
    for r in qa:
        r["_id"] = r["qa_id"]
    sc = stratified(chunks, lambda c: c["source_type"], frac)
    if EXTRA_IDS:
        cached = {k.split("|")[1] for k in load("bt.jsonl") if k.startswith("qa_")}
        sq = [r for r in qa if r["qa_id"] in cached or r["qa_id"] in EXTRA_IDS]
    else:
        sq = stratified(qa, lambda r: r["type"], frac)
    jobs = []
    for lang in LANGS:
        for c in sc:
            if c.get(f"text_{lang}"):
                jobs.append((f"chunk|{c['chunk_id']}|{lang}", lang, c["text_en"], c[f"text_{lang}"]))
        for r in sq:
            if lang not in r["answer"]:
                continue
            rq = "r" if lang in r.get("rewritten", []) else ""
            jobs.append((f"qa_q{rq}|{r['qa_id']}|{lang}", lang, r["question"]["en"], r["question"][lang]))
            jobs.append((f"qa_a|{r['qa_id']}|{lang}", lang, r["answer"]["en"], r["answer"][lang]))
            for k, (pe, p) in enumerate(zip(r["paraphrases"]["en"], r["paraphrases"].get(lang, []))):
                jobs.append((f"qa_p{rq}{k}|{r['qa_id']}|{lang}", lang, pe, p))
    return jobs, len(sc), len(sq)


def stage_bt(m, chunks, qa, frac):
    done = load("bt.jsonl")
    jobs, nc, nq = bt_jobs(chunks, qa, frac)
    todo = [j for j in jobs if j[0] not in done]
    log(f"bt: sample {nc} chunks + {nq} Q&A items per language = {len(jobs)} texts ({len(done)} cached)")
    for lang in LANGS:
        part = [j for j in todo if j[1] == lang]
        for s in range(0, len(part), 2000):
            b = part[s:s + 2000]
            ps = m.prompts(BT_SYSTEM.format(lang=LANGS[lang][1]), [t for _, _, _, t in b])
            outs = m.gen(ps, [m.budget(t, factor=3.0) for _, _, _, t in b], script="vi")
            recs = []
            for (key, l, en, tr), ((bt, cut),) in zip(b, outs):
                miss, extra = number_diff(en, bt, "vi")             # English vs English: plain decimal points
                recs.append({"key": key, "lang": l, "en": en, "tr": tr, "bt": bt, "cut_off": cut,
                             "chrf": round(chrf(bt, en), 2), "bt_missing_numbers": miss, "bt_extra_numbers": extra})
            append("bt.jsonl", recs)
            log(f"bt {lang}: {s + len(b)}/{len(part)}")


SEV_RE = re.compile(r'"severity"\s*:\s*"(none|minor|major)"')
ERR_RE = re.compile(r'"((?:[^"\\]|\\.){3,})"')


def qe_run(m, lang, users, max_tokens=1500):
    """Meaning check with a recovery path: severity is the first JSON field, so when the output is cut off (Khmer
    quoted inside JSON strings costs many tokens) the severity and the complete error strings are read from the raw
    text. -> list of {"severity", "errors", "recovered"}."""
    from vllm import SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    # no script mask here: the reviewer quotes Khmer/Lao words; with the Latin-only mask it could only emit
    # zero-width / no-break spaces where the quote should be, and looped on them until the token limit (2026-11-28)
    sp = SamplingParams(temperature=0, max_tokens=max_tokens,
                        structured_outputs=StructuredOutputsParams(json=QE_SCHEMA, disable_any_whitespace=True))
    outs = m.llm.generate(m.prompts(QE_SYSTEM.format(lang=LANGS[lang][1]), users), [sp] * len(users), use_tqdm=True)
    res = []
    for o in outs:
        t = o.outputs[0].text
        try:
            j = json.loads(t)
            res.append({"severity": j["severity"], "errors": j.get("errors", []), "recovered": False})
        except Exception:
            mm = SEV_RE.search(t)
            errs = [e for e in ERR_RE.findall(t.split('"errors"', 1)[1])] if '"errors"' in t else []
            res.append({"severity": mm.group(1) if mm else "invalid", "errors": errs,      # only complete strings match
                        "recovered": True})
    return res


def stage_qe(m, chunks, qa, frac):
    """Direct meaning check of the same sample as the back-translation (an LLM reading both sides catches word-sense
    errors such as dose -> price that a back-translation hides)."""
    # canaries: real errors found on 2026-11-28 that the check must flag (and correct texts it must pass)
    cn = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qe_canaries.json"), encoding="utf-8"))
    res = []
    for c in cn:
        r, = qe_run(m, c["lang"], [f"English:\n{c['en']}\n\n{LANGS[c['lang']][1]} translation:\n{c['tr']}"])
        res.append({**c, "got": r["severity"], "errors": r["errors"], "recovered": r["recovered"]})
        log(f"qe canary '{c['name']}': expected {c['expect']}, got {res[-1]['got']}")
    json.dump(res, open(os.path.join(D, "qe_canaries.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    done = load("qe.jsonl")
    jobs, _, _ = bt_jobs(chunks, qa, frac)
    todo = [j for j in jobs if j[0] not in done]
    log(f"qe: {len(todo)} texts ({len(done)} cached)")
    for lang in LANGS:
        part = [j for j in todo if j[1] == lang]
        for s in range(0, len(part), 4000):
            b = part[s:s + 4000]
            users = [f"English:\n{en}\n\n{LANGS[lang][1]} translation:\n{tr}" for _, _, en, tr in b]
            outs = qe_run(m, lang, users)
            append("qe.jsonl", [{"key": k, "lang": l, **r} for (k, l, _, _), r in zip(b, outs)])
            log(f"qe {lang}: {s + len(b)}/{len(part)}")


def stage_report(qa, low=40.0, frac=0.30):
    cons, bt, qe = load("consistency.jsonl"), load("bt.jsonl"), load("qe.jsonl")
    # only the texts of the current bank (dropped / merged items and old versions of rewritten questions left out)
    cur = {j[0] for j in bt_jobs(read_jsonl(CHUNKS), qa, frac)[0]}
    bt, qe = {k: v for k, v in bt.items() if k in cur}, {k: v for k, v in qe.items() if k in cur}
    comet = json.load(open(os.path.join(D, "comet.json"))) if os.path.exists(os.path.join(D, "comet.json")) else {}
    lines = ["# Offline audit", ""]
    yn = [r for r in qa if YESNO.match(r["question"]["en"])]
    bad = [k for k, v in cons.items() if not v["consistent"]]
    lines += [f"## Yes/no consistency", "", f"{len(yn)} yes/no questions checked, {len(bad)} inconsistent "
              f"(dropped from the bank at build).", ""] + [f"- `{k}`: {cons[k]['reason']}" for k in bad[:40]]
    lines += ["", "## Back-translation (30% sample)", "",
              "chrF++ of the back-translation against the English original (0-100). COMET: wmt22-comet-da with "
              "src = translation, mt = back-translation, ref = English.", "",
              "| lang | kind | texts | mean chrF++ | median | < 40 | numbers lost in round trip | mean COMET |",
              "|---|---|---|---|---|---|---|---|"]
    rows = []
    for lang in LANGS:
        for kind, pref in (("chunk", ("chunk",)), ("Q&A question", ("qa_q", "qa_qr")), ("Q&A paraphrase", ("qa_p0", "qa_p1", "qa_pr0", "qa_pr1")),
                           ("Q&A answer", ("qa_a",))):
            xs = [v for k, v in bt.items() if v["lang"] == lang and k.split("|")[0] in pref]
            if not xs:
                continue
            sc = sorted(x["chrf"] for x in xs)
            cm = [comet[x["key"]] for x in xs if x["key"] in comet]
            lines.append(f"| {lang} | {kind} | {len(xs)} | {sum(sc) / len(sc):.1f} | {sc[len(sc) // 2]:.1f} | "
                         f"{sum(s < low for s in sc)} | {sum(bool(x['bt_missing_numbers']) for x in xs)} | "
                         + (f"{sum(cm) / len(cm):.3f}" if cm else "-") + " |")
            rows += xs
    cpath = os.path.join(D, "qe_canaries.json")
    if os.path.exists(cpath):
        cn = json.load(open(cpath, encoding="utf-8"))
        lines += ["", "## Meaning-check canaries (known errors it must catch)", "", "| canary | expected | got |",
                  "|---|---|---|"] + [f"| {c['name']} | {c['expect']} | {c['got']} |" for c in cn]
    lines += ["", "## Direct meaning check (same sample)", "",
              "The model reads the English and the translation side by side (severity none / minor / major).", "",
              "| lang | kind | texts | none | minor | major |", "|---|---|---|---|---|---|"]
    for lang in LANGS:
        for kind, pref in (("chunk", ("chunk",)), ("Q&A question", ("qa_q", "qa_qr")), ("Q&A paraphrase", ("qa_p0", "qa_p1", "qa_pr0", "qa_pr1")),
                           ("Q&A answer", ("qa_a",))):
            xs = [v for k, v in qe.items() if v["lang"] == lang and k.split("|")[0] in pref]
            if xs:
                c = collections.Counter(x["severity"] for x in xs)
                lines.append(f"| {lang} | {kind} | {len(xs)} | {c['none']} | {c['minor']} | {c['major']} |")
    if EXTRA_IDS:
        lines += ["", "## Items new since the judge fix + rewritten questions (audited in full)", "",
                  "| lang | texts | mean chrF++ | meaning check none / minor / major |", "|---|---|---|---|"]
        for lang in LANGS:
            xs = [v for k, v in bt.items() if v["lang"] == lang and k.split("|")[1] in EXTRA_IDS]
            ys = collections.Counter(v["severity"] for k, v in qe.items() if v["lang"] == lang and k.split("|")[1] in EXTRA_IDS)
            if xs:
                lines.append(f"| {lang} | {len(xs)} | {sum(x['chrf'] for x in xs) / len(xs):.1f} | "
                             f"{ys['none']} / {ys['minor']} / {ys['major']} |")
    # review tiers: 1 = both signals (meaning check major AND low round trip / numbers lost), 2 = meaning check
    # major only, 3 = round trip only. The two signals see different errors (word sense vs dropped content).
    def tier(x):
        q = qe.get(x["key"], {}).get("severity") == "major"
        b = x["chrf"] < low or bool(x["bt_missing_numbers"])
        return 1 if q and b else 2 if q else 3 if b else 0
    flagged = sorted([x for x in bt.values() if tier(x)], key=lambda x: (tier(x), x["chrf"]))
    cites = {}
    for c in read_jsonl(CHUNKS):
        cites[c["chunk_id"]] = c["citation"]
    cite = lambda key: cites.get(re.sub(r"_q\d+$", "", key.split("|")[1]), "")
    tc = collections.Counter((x["lang"], tier(x)) for x in flagged)
    lines += ["", "## Review list (tiers)", "", "| lang | tier 1: both signals | tier 2: meaning check only | "
              "tier 3: round trip only |", "|---|---|---|---|"]
    lines += [f"| {l} | {tc[(l, 1)]} | {tc[(l, 2)]} | {tc[(l, 3)]} |" for l in LANGS]
    with open(os.path.join(D, "bt_review.csv"), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["tier", "key", "lang", "guideline section", "meaning check", "meaning errors", "chrF++", "COMET",
                    "numbers lost", "english", "translation", "back_translation", "reviewer_ok", "reviewer_correction",
                    "reviewer_notes"])
        for x in flagged:
            q = qe.get(x["key"], {})
            w.writerow([tier(x), x["key"], x["lang"], cite(x["key"]), q.get("severity", ""), " | ".join(q.get("errors", [])), x["chrf"],
                        comet.get(x["key"], ""), " ".join(x["bt_missing_numbers"]), x["en"], x["tr"], x["bt"], "", "", ""])
    lines += ["", f"{len(flagged)} texts with chrF++ < {low}, numbers lost in the round trip or a major meaning error -> "
              "`out/offline/audit/bt_review.csv` (English / translation / back-translation side by side)."]
    open(os.path.join(D, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log(f"wrote {os.path.join(D, 'report.md')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", default="consistency,bt,report")
    ap.add_argument("--frac", type=float, default=0.30)
    ap.add_argument("--quant", default=None)
    ap.add_argument("--max-len", type=int, default=12288)
    ap.add_argument("--bank", default=QA, help="Q&A bank (default qa_bank.jsonl; the cleaned one: qa_bank.clean.jsonl)")
    ap.add_argument("--add-new", action="store_true",
                    help="keep the cached Q&A sample and add, in full, the items new since the judge fix and the "
                         "rewritten ones (out/offline/clean/plan.json, clean bank)")
    a = ap.parse_args()
    os.makedirs(D, exist_ok=True)
    chunks, qa = read_jsonl(CHUNKS), read_jsonl(a.bank)
    if a.add_new:
        plan = json.load(open(os.path.join(ROOT, "out", "offline", "clean", "plan.json")))
        EXTRA_IDS.update(plan["new_items"])
        EXTRA_IDS.update(r["qa_id"] for r in qa if r.get("rewritten"))
    stages = a.stages.split(",")
    m = None
    if {"consistency", "bt"} & set(stages):
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), a.max_len, quant=a.quant)
    if "consistency" in stages:
        stage_consistency(m, qa)
    if "bt" in stages:
        stage_bt(m, chunks, qa, a.frac)
        stage_qe(m, chunks, qa, a.frac)                      # same sample, direct meaning check
    if "report" in stages:
        stage_report(qa, frac=a.frac)


if __name__ == "__main__":
    main()
