"""Checks for a translated answer line (English -> Khmer, Lao or Vietnamese), and the direction of comparisons.

Taken from the offline team's translation checks (repo Precioux/south-asian-medical-chatbot: offline/checkers/checks.py
and mt_safety_test.py, by Sogand Salehi), which picked SEA-LION-v4-27B and gate every translated chunk and Q&A item:
every number and unit kept, comparators kept, numbers in the same order, negation kept, drug names still in Latin
letters, the right script and no third one, no loop, not much shorter, nothing added. Stdlib only.

Added here: comparison DIRECTION (cmp_pairs). A number is read with the comparison written next to it, in symbols
(>= <= > <) or English words ("at least 90", "less than 22", "3 or more"), as up (+) or down (-). Used two ways:
  - English answer vs its source: "respiratory rate less than 22" against a source that says ">= 22" fails;
  - translation vs English: every (direction, number) of the English line must be in the translation, written with
    the symbols (the translation prompt asks for them).
"""
import collections, difflib, re, unicodedata

LANG3 = {"km": "khm", "lo": "lao", "vi": "vie"}
LANG_NAME = {"km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}

# ---------------------------------------------------------------- lexicons (mt_safety_test.py)
DRUGS = """adrenaline epinephrine noradrenaline norepinephrine dopamine dobutamine vasopressin amiodarone adenosine
atropine lidocaine digoxin diltiazem verapamil metoprolol carvedilol bisoprolol propranolol labetalol esmolol
atenolol amlodipine nifedipine nicardipine hydralazine captopril enalapril lisinopril ramipril losartan valsartan
sacubitril spironolactone furosemide hydrochlorothiazide indapamide mannitol nitroglycerin nitroglycerine
isosorbide heparin enoxaparin warfarin rivaroxaban apixaban dabigatran aspirin clopidogrel ticagrelor
streptokinase alteplase tranexamic atorvastatin rosuvastatin insulin empagliflozin dapagliflozin glucagon
hydrocortisone dexamethasone methylprednisolone prednisolone prednisone fludrocortisone salbutamol theophylline
paracetamol acetaminophen ibuprofen morphine fentanyl ketamine propofol midazolam diazepam lorazepam phenytoin
phenobarbital carbamazepine haloperidol naloxone flumazenil n-acetylcysteine acetylcysteine pralidoxime
ceftriaxone cefotaxime ceftazidime cefazolin amoxicillin ampicillin penicillin cloxacillin piperacillin meropenem
imipenem vancomycin gentamicin ciprofloxacin metronidazole oseltamivir quinine isoniazid ranitidine
metoclopramide ondansetron thiamine lactulose allopurinol colchicine phentolamine deferoxamine""".split()
DRUG_RE = re.compile(r"(?<![A-Za-z-])(" + "|".join(sorted(map(re.escape, DRUGS), key=len, reverse=True)) +
                     r")(?![A-Za-z])", re.I)
DRUG_SYNONYMS = [{"epinephrine", "adrenaline", "adrenalin"}, {"norepinephrine", "noradrenaline", "noradrenalin"},
                 {"paracetamol", "acetaminophen"}, {"salbutamol", "albuterol"},
                 {"nitroglycerin", "nitroglycerine", "glyceryl trinitrate"},
                 {"acetylcysteine", "n-acetylcysteine", "nac"}, {"lidocaine", "lignocaine"},
                 {"furosemide", "frusemide"}]
UNIT_CANON = {"mg": "mg", "mcg": "mcg", "µg": "mcg", "μg": "mcg", "ug": "mcg", "g": "g", "kg": "kg",
              "ml": "mL", "l": "L", "mmhg": "mmHg", "meq": "mEq", "mmol": "mmol", "iu": "IU", "units": "units"}
UNIT_RE = re.compile(r"(?:(?<=\d)|(?<=\d )|(?<=/)|(?<=/ ))(mg|mcg|µg|μg|ug|kg|g|mL|ml|L|mmHg|mEq|mmol|IU)"
                     r"(?![A-Za-z])", re.I)
EN_NEG = re.compile(r"\b(not|never|cannot|avoid\w*|contraindicat\w*)\b|n't\b", re.I)
TGT_NEG = {
    "khm": re.compile(r"មិន|កុំ|ហាម|ពុំ|គ្មាន|ឥត|ជៀសវាង|ចៀសវាង"),
    "lao": re.compile(r"ບໍ່|ບໍ|ຢ່າ(?!ງ)|ຫ້າມ|ຫຼີກ|ຫລີກ|ປາສະຈາກ"),
    "vie": re.compile(r"\b(không|chẳng|chưa|đừng|chớ|cấm|tránh|chống chỉ định)\b", re.I),
}
DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩໐໑໒໓໔໕໖໗໘໙๐๑๒๓๔๕๖๗๘๙", "012345678901234567890123456789")
SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
SCRIPT_RE = {"km": re.compile(r"[ក-៿]"), "lo": re.compile(r"[຀-໿]")}
VI_MARKS = re.compile(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)
ALLOWED_SCRIPTS = {"km": {"KHMER"}, "lo": {"LAO"}, "vi": set()}
NUM_SEQ = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
GLUED = re.compile(r"(?<=[^\W\d_])\d+")                    # O2, SpO2, CHA2DS2: names, not quantities
TAGS = re.compile(r"\[(\d{1,2})\]")
UNIT_WORDS = {
    "km": [("គីឡូក្រាម", "kg"), ("មីលីក្រាម", "mg"), ("មីក្រូក្រាម", "mcg"), ("មីលីលីត្រ", "mL"), ("ក្រាម", "g"),
           ("លីត្រ", "L")],
    "lo": [("ກິໂລກຣາມ", "kg"), ("ມິນລິແກຣມ", "mg"), ("ມລ", "mL"), ("ກຣາມ", "g"), ("ລິດ", "L")],
}
PER = {"km": "ក្នុងមួយ", "lo": "ຕໍ່"}


# ---------------------------------------------------------------- helpers
def numbers(s, lang3=None):
    """-> (strict, local): number strings, thousands separators dropped, native digits mapped; `local` reads a
    decimal comma (all three languages may write 0,5)."""
    s = s.translate(DIGITS)
    s = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", s)
    raw = re.findall(r"\d+(?:[.,]\d+)*", s)

    def norm(x, decimal):
        th = "," if decimal == "." else "."
        x = re.sub(r"\%s(?=\d{3}(?!\d))" % th, "", x)
        return x.replace(decimal, ".")
    strict = [norm(x, ".") for x in raw]
    local = [norm(x, ",") for x in raw] if lang3 in ("vie", "khm", "lao") else strict
    return strict, local


def multiset_hits(ref, hyp):
    c, hit = collections.Counter(hyp), 0
    for x in ref:
        if c[x] > 0:
            c[x] -= 1
            hit += 1
    return hit


def drug_found(drug, text, thr=0.8):
    toks = [t.lower() for t in re.findall(r"[A-Za-z][A-Za-z-]+", text)]
    d = drug.lower()
    if d in toks or re.search(r"(?<![a-z])" + re.escape(d) + r"(?![a-z])", text.lower()):
        return "exact"
    if any(difflib.SequenceMatcher(None, d, t).ratio() >= thr for t in toks):
        return "fuzzy"
    return None


def drug_ok(drug, tr):
    names = next((s for s in DRUG_SYNONYMS if drug in s), {drug})
    return any(drug_found(n, tr) for n in names)


def units(s):
    return [UNIT_CANON.get(u.lower(), u) for u in UNIT_RE.findall(s.translate(DIGITS))]


def to_western(text):
    return (text or "").translate(DIGITS)


def fix_decimal_commas(en, tr):
    en_raw = set(re.findall(r"\d+(?:[.,]\d+)*", en))

    def rep(m):
        s = m.group(0)
        dot = s.replace(",", ".")
        return dot if "," in s and "." not in s and s not in en_raw and dot in en_raw else s
    return re.sub(r"\d+(?:[.,]\d+)+", rep, tr)


def fix_units(text, lang):
    if lang not in UNIT_WORDS:
        return text
    abbr = dict(UNIT_WORDS[lang])
    alt = "|".join(re.escape(w) for w, _ in UNIT_WORDS[lang])
    pat = re.compile(r"(\d)[\s​]?(" + alt + r")(?:[\s​]?" + re.escape(PER[lang]) + r"[\s​]?(" + alt + r"))?")
    return pat.sub(lambda m: m.group(1) + " " + abbr[m.group(2)] + ("/" + abbr[m.group(3)] if m.group(3) else ""), text)


def normalise(en, tr, lang):
    """Western digits, decimal points where the English has them, unit words back to abbreviations."""
    return fix_units(fix_decimal_commas(en, to_western(tr)), lang)


def right_script(t, lang):
    letters = [ch for ch in t if ch.isalpha()]
    if not letters:
        return True
    if lang in SCRIPT_RE:
        return len(SCRIPT_RE[lang].findall(t)) >= 0.3 * len(letters)
    return len(letters) < 20 or len(VI_MARKS.findall(t)) >= 0.05 * len(letters)


def foreign_letters(t, lang):
    allowed = ALLOWED_SCRIPTS[lang] | {"LATIN", "GREEK"}
    return sum(1 for ch in t if ch.isalpha() and unicodedata.name(ch, "UNKNOWN").split()[0] not in allowed)


def has_loop(t):
    m = re.search(r"(.{20,}?)\1{3,}", t or "", re.S)
    return bool(m) and bool(re.search(r"[^\W\d_]", m.group(1)))


def number_order_broken(en, tr):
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


# ---------------------------------------------------------------- comparison direction
_N = r"(\d+(?:[.,]\d+)?)"
_UP_BEFORE = r"(?:>=|≥|>|at least|more than|greater than|higher than|above|over|exceeding|in excess of|no less than)"
_DOWN_BEFORE = r"(?:<=|≤|<|at most|less than|lower than|below|under|up to|no more than|not more than|maximum of)"
_UP_AFTER = r"(?:or (?:more|greater|higher|above|over)|and (?:above|over)|\+)"
_DOWN_AFTER = r"(?:or (?:less|fewer|lower|below|under)|and (?:below|under))"
_UNIT = r"(?:\s*(?:%|[a-zA-Zµμ/.]+(?:/[a-zA-Z]+)?))?"
CMP_BEFORE = re.compile(r"(?i)(" + _UP_BEFORE + r"|" + _DOWN_BEFORE + r")\s*(?:to\s+)?" + _N)
CMP_AFTER = re.compile(r"(?i)" + _N + _UNIT + r"\s+(" + _UP_AFTER + r"|" + _DOWN_AFTER + r")(?![a-z])")
_UP = re.compile(r"(?i)^(?:" + _UP_BEFORE + r"|" + _UP_AFTER + r")$")


def cmp_pairs(text):
    """Numbers written with a comparison: [(+ or -, number)]. '≥ 90', 'at least 90', '22 or more' -> ('+', '90')."""
    t = to_western(text or "").replace("≧", "≥").replace("≦", "≤")
    out = []
    for m in CMP_BEFORE.finditer(t):
        out.append(("+" if _UP.match(m.group(1).strip()) else "-", m.group(2).replace(",", ".")))
    for m in CMP_AFTER.finditer(t):
        out.append(("+" if _UP.match(m.group(2).strip()) else "-", m.group(1).replace(",", ".")))
    return out


def direction_conflicts(claim, source):
    """Numbers whose comparison in the claim points the other way from every comparison of that number in the
    source ('less than 22' vs '>= 22'). A number the source writes without a comparison is not judged."""
    src = collections.defaultdict(set)
    for d, x in cmp_pairs(source):
        src[x].add(d)
    return sorted({x for d, x in cmp_pairs(claim) if src.get(x) and d not in src[x]})


def comparisons_lost(en, tr):
    """(direction, number) pairs of the English that the translation does not write with the same symbol."""
    got = collections.Counter(cmp_pairs(tr))
    lost = []
    for p in cmp_pairs(en):
        if got[p] > 0:
            got[p] -= 1
        else:
            lost.append(p[0] + p[1])
    return lost


# ---------------------------------------------------------------- medical terms
def terms_for(text, lang):
    """[(English term, [accepted words in `lang`])] for the medical terms in `text`, used by chat.py to tell the
    translator which words to use. The 0.8.2 version reads data/glossary.json; that file and its `terms` check are
    not in this copy, so no term is suggested and the answer is translated without a term list."""
    return []


# ---------------------------------------------------------------- one translated line
def check(en, tr, lang):
    """-> list of failed checks (empty = the translated line passes). `tr` should be normalise()d first."""
    fails = []
    l3 = LANG3[lang]
    en_c, tr_c = TAGS.sub(" ", en).translate(SUBSCRIPTS), TAGS.sub(" ", tr).translate(SUBSCRIPTS)
    en_n, tr_n = GLUED.sub("", en_c), GLUED.sub("", tr_c)
    ref = numbers(en_n)[0]
    strict, local = numbers(tr_n, l3)
    hit = max(multiset_hits(ref, strict), multiset_hits(ref, local))
    if hit < len(ref):
        fails.append("numbers")
    if multiset_hits(units(en_c), units(tr_c)) < len(units(en_c)):
        fails.append("units")
    if EN_NEG.search(en_c) and not TGT_NEG[l3].search(tr_c):
        fails.append("negation")
    if [d for d in sorted({d.lower() for d in DRUG_RE.findall(en_c)}) if not drug_ok(d, tr_c)]:
        fails.append("drugs")
    if sorted(TAGS.findall(en)) != sorted(TAGS.findall(tr)):
        fails.append("tags")
    if not right_script(tr_c, lang):
        fails.append("script")
    if foreign_letters(tr_c, lang):
        fails.append("foreign_script")
    if has_loop(tr_c):
        fails.append("loop")
    if len(en_c) >= 40 and len(tr_c) < 0.5 * len(en_c):
        fails.append("too_short")
    extra = sorted((collections.Counter(local if multiset_hits(ref, local) > multiset_hits(ref, strict) else strict)
                    - collections.Counter(ref)).elements())
    big = [x for x in extra if "." in x or not x.isdigit() or int(x) > 10]
    if len(big) >= 2 or (extra and len(en_c) >= 40 and len(tr_c) > 2.5 * len(en_c)):
        fails.append("added_content")
    if comparisons_lost(en_c, tr_c):
        fails.append("comparators")
    if hit == len(ref) and number_order_broken(en_n, tr_n):
        fails.append("number_order")
    if not tr.strip():
        fails.append("empty")
    return fails
