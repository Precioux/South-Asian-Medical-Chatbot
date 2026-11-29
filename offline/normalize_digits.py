#!/usr/bin/env python
"""Western digits in the translated texts + a number sanity check against the English source. CPU only.

    python offline/normalize_digits.py                 # chunks + Q&A bank (whichever exist), rewritten in place
    python offline/normalize_digits.py --dry-run       # report only, files unchanged

1. Native digits -> 0-9: Khmer U+17E0-17E9, Lao U+0ED0-0ED9, Thai U+0E50-0E59 (SEA-LION writes Khmer digits despite
   the prompt asking for Western ones; mixed digit styles in one dose are a reading risk).
2. Decimal comma -> point, only where it is safe: a number "0,5" becomes "0.5" when the English has 0.5 and does not
   have "0,5" (so a thousands separator "1,000" that is in the English stays).
3. Number check: every number of the English text must be in the translation (multiset), and numbers that are not in
   the English are listed. Done per text: chunk text_<lang> vs text_en; Q&A question / each paraphrase / answer vs
   the English one.

Files: out/offline/chunks_256.translated.jsonl (text_km/lo/vi), out/offline/qa_bank.jsonl (question/paraphrases/answer
dicts). Report: out/offline/digits_report.md, out/offline/digits_report.json.
"""
import argparse, collections, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mt_safety_test import multiset_hits, numbers  # noqa: E402  (stdlib only)

LANGS = ("km", "lo", "vi")
CODE = {"km": "khm", "lo": "lao", "vi": "vie"}
NATIVE = str.maketrans("០១២៣៤៥៦៧៨៩໐໑໒໓໔໕໖໗໘໙๐๑๒๓๔๕๖๗๘๙", "012345678901234567890123456789")
NATIVE_RE = re.compile(r"[០-៩໐-໙๐-๙]")
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)+")
GLUED = re.compile(r"(?<=[^\W\d_])\d+")


# Unit words the model writes in local script instead of the abbreviation (spellings taken from the translations:
# the word that follows the same number as "<n> mg" in the English, 2026-11-28). Longest first.
UNIT_WORDS = {
    "km": [("គីឡូក្រាម", "kg"), ("មីលីក្រាម", "mg"), ("មីក្រូក្រាម", "mcg"), ("មីលីលីត្រ", "mL"), ("ក្រាម", "g"),
           ("លីត្រ", "L")],
    "lo": [("ກິໂລກຣາມ", "kg"), ("ມິນລິແກຣມ", "mg"), ("ມລ", "mL"), ("ກຣາມ", "g"), ("ລິດ", "L")],
}
PER = {"km": "ក្នុងមួយ", "lo": "ຕໍ່"}                      # "per" in "mg per kg"


def fix_units(text, lang):
    """'30 មីលីលីត្រ' -> '30 mL', '5 ມິນລິແກຣມຕໍ່ກິໂລກຣາມ' -> '5 mg/kg'. Only directly after a number (or after such a
    unit, for 'per kg'), so the same words elsewhere in a sentence are left alone. -> (text, replacements)."""
    if lang not in UNIT_WORDS:
        return text, 0
    n = 0
    alt = "|".join(re.escape(w) for w, _ in UNIT_WORDS[lang])
    abbr = dict(UNIT_WORDS[lang])

    def rep(m):
        nonlocal n
        n += 1
        out = m.group(1) + " " + abbr[m.group(2)]
        if m.group(3):
            out += "/" + abbr[m.group(3)]
        return out
    pat = re.compile(r"(\d)[\s\u200b]?(" + alt + r")(?:[\s\u200b]?" + re.escape(PER[lang]) + r"[\s\u200b]?(" + alt + r"))?")
    return pat.sub(rep, text), n


def to_western(text):
    """-> (text, number of native digits converted)."""
    n = len(NATIVE_RE.findall(text or ""))
    return (text.translate(NATIVE), n) if n else (text, 0)


def fix_decimal_commas(en, tr):
    """'0,5' -> '0.5' where the English has 0.5 and not '0,5'. -> (text, list of (old, new))."""
    en_raw = set(re.findall(r"\d+(?:[.,]\d+)*", en))
    changes = []

    def rep(m):
        s = m.group(0)
        if "," in s and "." not in s and s not in en_raw:
            dot = s.replace(",", ".")
            if dot in en_raw:
                changes.append((s, dot))
                return dot
        return s
    return NUM_RE.sub(rep, tr), changes


def number_diff(en, tr, lang):
    """-> (missing, extra): English numbers not in the translation, translation numbers not in the English."""
    # digits glued to a letter belong to a name (O2, SpO2, FiO2, CHA2DS2, β2), not a quantity: the translation may
    # write "oxygen" instead of O2
    en, tr = (GLUED.sub("", s.translate(SUBSCRIPTS)) for s in (en, tr))
    ref = numbers(en)[0]
    strict, local = numbers(tr, CODE[lang])
    got = strict if multiset_hits(ref, strict) >= multiset_hits(ref, local) else local
    c_ref, c_got = collections.Counter(ref), collections.Counter(got)
    return sorted((c_ref - c_got).elements()), sorted((c_got - c_ref).elements())


def snippet(text, num, w=60):
    i = text.find(num)
    return "" if i < 0 else "..." + text[max(0, i - w): i + len(num) + w].replace("\n", " ") + "..."


def process(en, tr, lang, where, st, issues):
    """Normalise one translated text and check it; returns the new text."""
    if not tr:
        return tr
    tr2, n = to_western(tr)
    st[f"{lang}_digits_converted"] += n
    st[f"{lang}_texts_with_native_digits"] += bool(n)
    tr2, ch = fix_decimal_commas(en, tr2)
    tr2, nu = fix_units(tr2, lang)
    st[f"{lang}_units_fixed"] += nu
    st[f"{lang}_decimal_commas_fixed"] += len(ch)
    missing, extra = number_diff(en, tr2, lang)
    st[f"{lang}_texts"] += 1
    st[f"{lang}_texts_numbers_ok"] += not missing
    st[f"{lang}_texts_extra_numbers"] += bool(extra)
    if missing or extra or ch:
        issues.append({"where": where, "lang": lang, "missing": missing, "extra": extra, "decimal_fixes": ch,
                       "context": {x: snippet(en, x) for x in missing[:3]} | {x: snippet(tr2, x) for x in extra[:3]}})
    return tr2


def do_chunks(rows, st, issues):
    for r in rows:
        for lang in LANGS:
            if r.get(f"text_{lang}"):
                r[f"text_{lang}"] = process(r["text_en"], r[f"text_{lang}"], lang, f"chunk {r['chunk_id']}", st, issues)
    return rows


def do_qa(rows, st, issues):
    for r in rows:
        for lang in LANGS:
            if lang not in r.get("answer", {}):
                continue
            w = f"qa {r['qa_id']}"
            r["answer"][lang] = process(r["answer"]["en"], r["answer"][lang], lang, w + " answer", st, issues)
            r["question"][lang] = process(r["question"]["en"], r["question"][lang], lang, w + " question", st, issues)
            ps = r.get("paraphrases", {})
            if lang in ps:
                ps[lang] = [process(pe, p, lang, f"{w} paraphrase{k}", st, issues)
                            for k, (pe, p) in enumerate(zip(ps["en"], ps[lang]))] + ps[lang][len(ps["en"]):]
    return rows


def run_file(path, kind, dry):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    st, issues = collections.Counter(), []
    rows = (do_chunks if kind == "chunks" else do_qa)(rows, st, issues)
    if not dry:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
    return st, issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chunks", default=os.path.join(ROOT, "out", "offline", "chunks_256.translated.jsonl"))
    ap.add_argument("--qa", default=os.path.join(ROOT, "out", "offline", "qa_bank.jsonl"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    out, lines = {}, ["# Digits and number check", "",
                      "Native digits converted to 0-9; decimal commas fixed only where the English has the dotted number. "
                      "\"numbers OK\" = every number of the English text is in the translation. \"extra numbers\" = the "
                      "translation has numbers the English does not: often added content (e.g. the model continued a "
                      "chunk that ends mid-sentence), worth retranslating.", ""]
    for kind, path in (("chunks", a.chunks), ("qa", a.qa)):
        if not os.path.exists(path):
            continue
        st, issues = run_file(path, kind, a.dry_run)
        out[kind] = {"file": path, "stats": dict(st), "issues": issues}
        lines += [f"## {kind}: `{os.path.relpath(path, ROOT)}`" + (" (dry run, unchanged)" if a.dry_run else ""), "",
                  "| lang | texts | with native digits | digits converted | decimal commas fixed | unit words -> abbreviations | numbers OK | extra numbers |",
                  "|---|---|---|---|---|---|---|---|"]
        for l in LANGS:
            n = st[f"{l}_texts"] or 1
            lines.append(f"| {l} | {st[f'{l}_texts']} | {st[f'{l}_texts_with_native_digits']} | "
                         f"{st[f'{l}_digits_converted']} | {st[f'{l}_decimal_commas_fixed']} | {st[f'{l}_units_fixed']} | "
                         f"{st[f'{l}_texts_numbers_ok']} ({100 * st[f'{l}_texts_numbers_ok'] / n:.1f}%) | "
                         f"{st[f'{l}_texts_extra_numbers']} |")
        miss = [i for i in issues if i["missing"] or i["extra"]]
        lines += ["", f"### Missing or extra numbers ({len(miss)} texts; first 100)", ""]
        for i in miss[:100]:
            ctx = "; ".join(f"`{k}` {v}" for k, v in i["context"].items() if k in i["missing"])
            lines.append(f"- {i['where']} {i['lang']}: missing {i['missing']}, extra {i['extra']} — EN {ctx}")
        print(f"{kind}: " + ", ".join(f"{l}: {st[f'{l}_digits_converted']} digits converted, "
                                      f"{st[f'{l}_texts_numbers_ok']}/{st[f'{l}_texts']} numbers OK" for l in LANGS))
    os.makedirs(os.path.join(ROOT, "out", "offline"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "out", "offline", "digits_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "out", "offline", "digits_report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote out/offline/digits_report.md")


if __name__ == "__main__":
    main()
