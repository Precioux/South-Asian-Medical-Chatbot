#!/usr/bin/env python
"""Targeted repair of chunk translations that still fail a rule check, with SEA-LION (no Claude tokens).
    <medbot python> offline/repair_translations.py --quant fp8      then: translate_chunks.py --report

For every chunk-language pair still flagged in out/offline/translate/report.json and not yet reviewed
(fixes.<lang>.jsonl), the model gets the English, the current translation and the concrete problems found by the
checks ("the number 94 is missing", "the comparator ≥ is missing", "drug name heparin must be in Latin letters",
"numbers are not in the English order", "a phrase repeats"), and returns the corrected full translation with the
smallest possible change. Greedy + 4 samples; a candidate is accepted only if it passes every rule check AND stays
close to the current translation (difflib ratio >= MIN_SIM: a minimal edit, not a new translation). Accepted repairs
are appended to fixes.<lang>.jsonl with by = "sealion-repair"; the rest stay flagged for native review.
"""
import argparse, collections, difflib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate_chunks import (LANGS, Model, check, comparators_lost, normalise, number_order_broken,  # noqa: E402
                              read_jsonl)
from mt_safety_test import numbers  # noqa: E402
from pipeline.common import env  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "out", "offline", "translate")
MIN_SIM = 0.80

SYSTEM = """You correct a {lang} translation of a clinical guideline text for health workers. You get the English \
original, the current {lang} translation, and the problems an automatic check found. Fix exactly those problems with \
the smallest possible change and keep everything else as it is: same wording, same markdown layout and table rows. \
Rules: every number, unit, range and comparator symbol (≥ ≤ < >) exactly as in the English, Western digits 0-9; \
never drop a negation; drug names and abbreviations (GCS, SpO2, IV, mg) in Latin letters as in the English; numbers \
attached to the same item as in the English; no repeated phrases; nothing that is not in the English. Output only \
the corrected {lang} translation, nothing else."""


def problems(en, tr, lang, fails, info):
    p = []
    code = LANGS[lang][0]
    if "numbers" in fails:
        ref, hyp = collections.Counter(numbers(en)[0]), collections.Counter(numbers(tr, code)[0])
        miss = sorted((ref - hyp).elements())
        if miss:
            p.append("these numbers of the English are missing or changed: " + ", ".join(miss))
    if "comparators" in fails:
        p.append("these comparator symbols of the English are missing: " + " ".join(comparators_lost(en, tr))
                 + " (write the symbol, do not turn it into a word with another meaning)")
    if "number_order" in fails:
        p.append("some numbers are attached to a different item or row than in the English: check each number")
    if "drugs" in fails and info.get("missing_drugs"):
        p.append("these drug names must appear in Latin letters as in the English: " + ", ".join(info["missing_drugs"]))
    if "units" in fails:
        p.append("a unit of the English (mg, mL, L/min, mmol/L, %, ...) is missing or changed")
    if "loop" in fails:
        p.append("a phrase is repeated many times: keep it only as often as in the English")
    if "added_content" in fails and info.get("extra"):
        p.append("these numbers are not in the English and must be removed: " + ", ".join(info["extra"]))
    if "negation" in fails:
        p.append("a negation (not / no / never / avoid) of the English is missing")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    rep = json.load(open(os.path.join(D, "report.json"), encoding="utf-8"))
    chunks = {c["chunk_id"]: c for c in read_jsonl(os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl"))}
    jobs = []
    for f in rep["flagged"]:
        lang, cid = f["lang"], f["chunk_id"]
        fx_p = os.path.join(D, f"fixes.{lang}.jsonl")
        done = {r["chunk_id"] for r in read_jsonl(fx_p)} if os.path.exists(fx_p) else set()
        if cid in done:
            continue
        c = chunks[cid]
        tr, meta = c[f"text_{lang}"], c["metadata"]["translation"][lang]
        pr = problems(c["text_en"], tr, lang, meta["fails"], meta)
        if pr:
            jobs.append((lang, cid, c["text_en"], tr, pr))
    print(f"repair: {len(jobs)} chunk-language pairs with fixable check failures", flush=True)
    if not jobs:
        return
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    m = Model(os.path.join(env("models_dir"), "Gemma-SEA-LION-v4-27B-IT"), 12288, quant=a.quant)
    stats = collections.Counter()
    for lang in ("km", "lo", "vi"):
        js = [j for j in jobs if j[0] == lang]
        if not js:
            continue
        users = [f"English:\n{en}\n\nCurrent {LANGS[lang][1]} translation:\n{tr}\n\nProblems found:\n- "
                 + "\n- ".join(pr) for _, _, en, tr, pr in js]
        ps = m.prompts(SYSTEM.format(lang=LANGS[lang][1]), users)
        mx = [m.budget(en) for _, _, en, _, _ in js]
        greedy = m.gen(ps, mx, script=lang)
        sampled = m.gen(ps, mx, temperature=0.7, n=4, seed=1, script=lang)
        out = []
        for (_, cid, en, tr, pr), g, s in zip(js, greedy, sampled):
            best = None
            for text, cut in g + s:
                if cut or not text:
                    continue
                text = normalise(en, text, lang)
                sim = difflib.SequenceMatcher(None, tr, text, autojunk=False).ratio()
                if sim >= MIN_SIM and not check(en, text, lang, False)[0]:
                    best = (text, sim)
                    break
            stats[f"{lang}_tried"] += 1
            if best:
                stats[f"{lang}_fixed"] += 1
                out.append({"chunk_id": cid, "verdict": "fixed", "text": best[0], "by": "sealion-repair",
                            "note": f"targeted repair ({'; '.join(pr)[:200]}); similarity to old {best[1]:.2f}"})
        with open(os.path.join(D, f"fixes.{lang}.jsonl"), "a", encoding="utf-8") as f:
            for r in out:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"repair {lang}: {stats[f'{lang}_fixed']}/{stats[f'{lang}_tried']} accepted", flush=True)
    json.dump(dict(stats), open(os.path.join(D, "repair_stats.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
