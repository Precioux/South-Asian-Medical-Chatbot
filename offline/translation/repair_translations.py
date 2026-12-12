#!/usr/bin/env python
"""Targeted repair of chunk translations that still fail a rule check after translate_chunks.py.

The model gets the English, the current translation and the exact problems the checks found ("the number 94 is
missing", "the comparator ≥ is missing", "heparin must be in Latin letters") and returns the corrected translation.
Greedy plus 4 samples; the first candidate that passes every check and stays at least 80% similar to the current text
is kept, so the repair fixes the error without rewriting the chunk. Accepted repairs are appended to
translate/fixes.<lang>.jsonl; `translate_chunks.py --report` then applies and re-checks them.

    <vLLM python> -m offline.translation.repair_translations --quant fp8
"""
import argparse, collections, difflib, os

from offline.common import CHUNKS, LANGS, LLM, OUT, log, read_json, read_jsonl, write_json, write_jsonl
from offline.checkers.checks import check, comparators_lost, normalise
from mt_safety_test import numbers

D = os.path.join(OUT, "translate")
MIN_SIM = 0.80
SYSTEM = """You correct a {lang} translation of a clinical guideline text for health workers. You get the English \
original, the current {lang} translation, and the problems an automatic check found. Fix exactly those problems with \
the smallest possible change and keep everything else as it is: same wording, same markdown layout and table rows. \
Rules: every number, unit, range and comparator symbol (≥ ≤ < >) exactly as in the English, Western digits 0-9; \
never drop a negation; drug names and abbreviations (GCS, SpO2, IV, mg) in Latin letters as in the English; numbers \
attached to the same item as in the English; no repeated phrases; nothing that is not in the English. Output only \
the corrected {lang} translation, nothing else."""


def problems(en, tr, lang, meta):
    """The failed checks in words the model can act on."""
    fails, p = meta["fails"], []
    if "numbers" in fails:
        miss = sorted((collections.Counter(numbers(en)[0]) - collections.Counter(numbers(tr, LANGS[lang][0])[0])).elements())
        if miss:
            p.append("these numbers of the English are missing or changed: " + ", ".join(miss))
    if "comparators" in fails:
        p.append("these comparator symbols of the English are missing: " + " ".join(comparators_lost(en, tr))
                 + " (write the symbol, do not turn it into a word with another meaning)")
    if "number_order" in fails:
        p.append("some numbers are attached to a different item or row than in the English: check each number")
    if "drugs" in fails and meta.get("missing_drugs"):
        p.append("these drug names must appear in Latin letters as in the English: " + ", ".join(meta["missing_drugs"]))
    if "units" in fails:
        p.append("a unit of the English (mg, mL, L/min, mmol/L, %, ...) is missing or changed")
    if "loop" in fails:
        p.append("a phrase is repeated many times: keep it only as often as in the English")
    if "added_content" in fails and meta.get("extra"):
        p.append("these numbers are not in the English and must be removed: " + ", ".join(meta["extra"]))
    if "negation" in fails:
        p.append("a negation (not / no / never / avoid) of the English is missing")
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quant", default=None)
    a = ap.parse_args()
    chunks = {c["chunk_id"]: c for c in read_jsonl(CHUNKS)}
    reviewed = {l: {r["chunk_id"] for r in read_jsonl(os.path.join(D, f"fixes.{l}.jsonl"))} for l in LANGS}
    jobs = {l: [] for l in LANGS}                             # lang -> (chunk_id, english, translation, problems)
    for f in read_json(os.path.join(D, "report.json"))["flagged"]:
        lang, c = f["lang"], chunks[f["chunk_id"]]
        if c["chunk_id"] in reviewed[lang]:
            continue
        pr = problems(c["text_en"], c[f"text_{lang}"], lang, c["metadata"]["translation"][lang])
        if pr:
            jobs[lang].append((c["chunk_id"], c["text_en"], c[f"text_{lang}"], pr))
    log("repair: " + ", ".join(f"{l} {len(j)}" for l, j in jobs.items()) + " fixable chunk translations")
    if not any(jobs.values()):
        return
    m = LLM(quant=a.quant)
    stats = collections.Counter()
    for lang, js in jobs.items():
        if not js:
            continue
        name = LANGS[lang][1]
        ps = m.prompts(SYSTEM.format(lang=name), [f"English:\n{en}\n\nCurrent {name} translation:\n{tr}\n\n"
                                                  "Problems found:\n- " + "\n- ".join(pr) for _, en, tr, pr in js])
        mx = [m.budget(en) for _, en, _, _ in js]
        greedy, sampled = m.gen(ps, mx, script=lang), m.gen(ps, mx, temperature=0.7, n=4, seed=1, script=lang)
        fixes = []
        for (cid, en, tr, pr), g, s in zip(js, greedy, sampled):
            for text, cut in g + s:
                if cut or not text:
                    continue
                text = normalise(en, text, lang)
                sim = difflib.SequenceMatcher(None, tr, text, autojunk=False).ratio()
                if sim >= MIN_SIM and not check(en, text, lang)[0]:
                    fixes.append({"chunk_id": cid, "verdict": "fixed", "text": text, "by": "sealion-repair",
                                  "note": f"targeted repair ({'; '.join(pr)[:200]}); similarity to old {sim:.2f}"})
                    break
        write_jsonl(os.path.join(D, f"fixes.{lang}.jsonl"), fixes, mode="a")
        stats[f"{lang}_tried"], stats[f"{lang}_fixed"] = len(js), len(fixes)
        log(f"repair {lang}: {len(fixes)}/{len(js)} accepted")
    write_json(os.path.join(D, "repair_stats.json"), dict(stats))


if __name__ == "__main__":
    main()
