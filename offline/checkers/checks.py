"""Rule checks for a translation, and the normalisation applied before them.

Every translated text (chunk, question, paraphrase, answer) goes through `normalise` (Western digits, safe decimal
points, unit words back to abbreviations) and then `check`, which compares it with the English: every number and unit
kept, comparators (≥ ≤ < >) kept, numbers in the same order, negation kept, drug names still in Latin letters, the
right script and no third one, no loop, not cut off, not much shorter, nothing added. The comparator and number-order
checks were added after a mutation test showed the others missed flipped comparators and swapped numbers
(checkers/mutation_test.py). Stdlib only, so every env can import it."""
import collections, re, unicodedata

from offline.common import LANGS
from mt_safety_test import DRUG_RE, EN_NEG, TGT_NEG, drug_found, multiset_hits, numbers, units

SCRIPT_RE = {"km": re.compile(r"[ក-៿]"), "lo": re.compile(r"[຀-໿]")}
VI_MARKS = re.compile(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
ALLOWED_SCRIPTS = {"km": {"KHMER"}, "lo": {"LAO"}, "vi": set()}       # + Latin and Greek, as in script_mask.py
# the same drug under another name (Vietnamese often writes "adrenalin" for epinephrine)
DRUG_SYNONYMS = [{"epinephrine", "adrenaline", "adrenalin"}, {"norepinephrine", "noradrenaline", "noradrenalin"},
                 {"paracetamol", "acetaminophen"}, {"salbutamol", "albuterol"},
                 {"nitroglycerin", "nitroglycerine", "glyceryl trinitrate"}, {"acetylcysteine", "n-acetylcysteine", "nac"},
                 {"lidocaine", "lignocaine"}, {"furosemide", "frusemide"}]
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
NATIVE_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩໐໑໒໓໔໕໖໗໘໙๐๑๒๓๔๕๖๗๘๙", "012345678901234567890123456789")
TAG_RE = re.compile(r"</?[a-zA-Z][^<>]{0,20}>")                          # <br>, <sup>: not comparators
NUM_SEQ = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
GLUED = re.compile(r"(?<=[^\W\d_])\d+")                                   # O2, SpO2, CHA2DS2: names, not quantities

# unit words SEA-LION writes in local script instead of the abbreviation (longest first)
UNIT_WORDS = {
    "km": [("គីឡូក្រាម", "kg"), ("មីលីក្រាម", "mg"), ("មីក្រូក្រាម", "mcg"), ("មីលីលីត្រ", "mL"), ("ក្រាម", "g"),
           ("លីត្រ", "L")],
    "lo": [("ກິໂລກຣາມ", "kg"), ("ມິນລິແກຣມ", "mg"), ("ມລ", "mL"), ("ກຣາມ", "g"), ("ລິດ", "L")],
}
PER = {"km": "ក្នុងមួយ", "lo": "ຕໍ່"}


# ---------------------------------------------------------------- normalisation
def to_western(text):
    return (text or "").translate(NATIVE_DIGITS)


def fix_decimal_commas(en, tr):
    """'0,5' -> '0.5' only where the English has 0.5 and not '0,5' (a thousands separator in the English stays)."""
    en_raw = set(re.findall(r"\d+(?:[.,]\d+)*", en))

    def rep(m):
        s = m.group(0)
        dot = s.replace(",", ".")
        return dot if "," in s and "." not in s and s not in en_raw and dot in en_raw else s
    return re.sub(r"\d+(?:[.,]\d+)+", rep, tr)


def fix_units(text, lang):
    """'30 មីលីលីត្រ' -> '30 mL', '5 ມິນລິແກຣມຕໍ່ກິໂລກຣາມ' -> '5 mg/kg', only right after a number."""
    if lang not in UNIT_WORDS:
        return text
    abbr = dict(UNIT_WORDS[lang])
    alt = "|".join(re.escape(w) for w, _ in UNIT_WORDS[lang])
    pat = re.compile(r"(\d)[\s​]?(" + alt + r")(?:[\s​]?" + re.escape(PER[lang]) + r"[\s​]?(" + alt + r"))?")
    return pat.sub(lambda m: m.group(1) + " " + abbr[m.group(2)] + ("/" + abbr[m.group(3)] if m.group(3) else ""), text)


def normalise(en, tr, lang):
    return fix_units(fix_decimal_commas(en, to_western(tr)), lang)


# ---------------------------------------------------------------- checks
def right_script(t, lang):
    letters = [ch for ch in t if ch.isalpha()]
    if not letters:
        return True
    if lang in SCRIPT_RE:          # tables full of drug names are mostly Latin: ask for 30% target script
        return len(SCRIPT_RE[lang].findall(t)) >= 0.3 * len(letters)
    return len(letters) < 20 or len(VI_MARKS.findall(t)) >= 0.05 * len(letters)


def foreign_letters(t, lang):
    """Letters of a third script (Thai in Lao, Telugu in Khmer, ...)."""
    allowed = ALLOWED_SCRIPTS[lang] | {"LATIN", "GREEK"}
    return sum(1 for ch in t if ch.isalpha() and unicodedata.name(ch, "UNKNOWN").split()[0] not in allowed)


def has_loop(t):
    m = re.search(r"(.{20,}?)\1{3,}", t or "", re.S)
    return bool(m) and bool(re.search(r"[^\W\d_]", m.group(1)))


def drug_ok(drug, tr):
    names = next((s for s in DRUG_SYNONYMS if drug in s), {drug})
    return any(drug_found(n, tr) for n in names)


def comparators_lost(en, tr):
    en, tr = TAG_RE.sub(" ", en), TAG_RE.sub(" ", tr)
    return [x for x in "≥≤<>" if tr.count(x) < en.count(x)]


def number_order_broken(en, tr):
    """The English numbers must appear in the translation in the same order (longest common subsequence): a number
    attached to the wrong drug or table row breaks it."""
    a, b = NUM_SEQ.findall(en), NUM_SEQ.findall(to_western(tr))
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


def number_diff(en, tr, lang):
    """-> (English numbers missing from the translation, translation numbers not in the English)."""
    en, tr = (GLUED.sub("", s.translate(SUBSCRIPTS)) for s in (en, tr))
    ref = numbers(en)[0]
    strict, local = numbers(tr, LANGS[lang][0])
    got = strict if multiset_hits(ref, strict) >= multiset_hits(ref, local) else local
    c_ref, c_got = collections.Counter(ref), collections.Counter(got)
    return sorted((c_ref - c_got).elements()), sorted((c_got - c_ref).elements())


def check(en, tr, lang, cut_off=False):
    """-> (names of the failed checks, details). An empty list means the translation passes."""
    fails, info = [], {}
    en, tr = en.translate(SUBSCRIPTS), tr.translate(SUBSCRIPTS)
    ref = numbers(en)[0]
    strict, local = numbers(tr, LANGS[lang][0])
    hit = max(multiset_hits(ref, strict), multiset_hits(ref, local))
    info["numbers"] = f"{hit}/{len(ref)}"
    if hit < len(ref):
        fails.append("numbers")
    if multiset_hits(units(en), units(tr)) < len(units(en)):
        fails.append("units")
    if EN_NEG.search(en) and not TGT_NEG[LANGS[lang][0]].search(tr):
        fails.append("negation")
    missing = [d for d in sorted({d.lower() for d in DRUG_RE.findall(en)}) if not drug_ok(d, tr)]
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
    if len(en) >= 40 and len(tr) < 0.5 * len(en):                  # normal length ratio is 0.8-1.5
        fails.append("too_short")
    # added content: numbers the English does not have (the model continued a chunk cut mid-table). Small integers
    # alone are often words written as digits ("second trimester" -> 2), so they count only in a much longer text.
    extra = number_diff(en, tr, lang)[1]
    info["extra"] = extra[:10]
    big = [x for x in extra if "." in x or not x.isdigit() or int(x) > 10]
    if len(big) >= 2 or (extra and len(en) >= 40 and len(tr) > 1.5 * len(en)):
        fails.append("added_content")
    lost = comparators_lost(en, tr)
    if lost:
        fails.append("comparators")
        info["lost_comparators"] = lost
    if hit == len(ref) and number_order_broken(en, tr):           # a missing number is already "numbers"
        fails.append("number_order")
    if not tr.strip():
        fails.append("empty")
    return fails, info
