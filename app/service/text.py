"""Text normalisation and query expansion for English search (CPU only, no models).

Expansion adds words, it never removes them: a query keeps its own wording and also gets the other name of a drug
("adrenaline" -> "epinephrine") or the long form of a guideline abbreviation ("DVT" -> "deep venous thrombosis").
Abbreviations come from the guideline's own list (data/src/abbreviations.json, pages vii-x of the PDF).
"""
import json
import os
import re
import unicodedata

NUM = re.compile(r"\d+(?:[.,]\d+)?")

# Drug and term synonyms common in frontline wording. Each group is expanded both ways.
# Keep this list short and reviewed: a wrong synonym sends the search to the wrong section.
SYNONYMS = [
    ["adrenaline", "epinephrine"],
    ["noradrenaline", "norepinephrine"],
    ["salbutamol", "albuterol"],
    ["paracetamol", "acetaminophen"],
    ["frusemide", "furosemide"],
    ["lignocaine", "lidocaine"],
    ["glyceryl trinitrate", "nitroglycerin", "nitroglycerine"],
    ["acetylsalicylic acid", "aspirin"],
    ["heart attack", "myocardial infarction"],
    ["fits", "seizure"],
    ["bleeding", "hemorrhage", "haemorrhage", "hemorrhagic"],
    ["haemorrhagic", "hemorrhagic"],
    ["anaemia", "anemia"],
    ["oedema", "edema"],
    ["paediatric", "pediatric"],
    ["snakebite", "snake bite"],
    ["low potassium", "hypokalemia"],
    ["high potassium", "hyperkalemia"],
    ["low sodium", "hyponatremia"],
    ["high sodium", "hypernatremia"],
    ["low blood sugar", "hypoglycemia"],
    ["high blood pressure", "hypertension"],
    ["low blood pressure", "hypotension"],
    ["blood clot in the lung", "pulmonary embolism"],
    ["wheezing", "bronchospasm"],
    ["dose", "dosing"],
]

_ABBR = None


def _abbr():
    global _ABBR
    if _ABBR is None:
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "src", "abbreviations.json")
        try:
            with open(p, encoding="utf-8") as f:
                _ABBR = {k.lower(): v.lower() for k, v in json.load(f).items() if len(k) >= 2}
        except OSError:
            _ABBR = {}
    return _ABBR


def norm(t):
    t = unicodedata.normalize("NFKC", t or "")
    t = t.replace("–", "-").replace("—", "-").replace("’", "'").replace("‘", "'")
    return t.lower()


def expand(q):
    """Lower-cased query plus expansions (synonyms both ways, abbreviation long forms)."""
    t = norm(q)
    extra = []
    for group in SYNONYMS:
        if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in group):
            extra += [w for w in group if not re.search(r"\b" + re.escape(w) + r"\b", t)]
    ab = _abbr()
    for tok in re.findall(r"[a-z0-9\-/]+", t):
        if tok in ab:
            extra.append(ab[tok])
    return t + (" " + " ".join(extra) if extra else "")


def numbers(t):
    return set(n.replace(",", ".") for n in NUM.findall(t or ""))


def num_in(x, nums):
    """Is number string x among nums? "0.50" matches "0.5"; "40" never matches "4"."""
    if x in nums:
        return True
    if "." in x:
        y = x.rstrip("0").rstrip(".")
        return y in nums or any("." in n and n.rstrip("0").rstrip(".") == y for n in nums)
    return any("." in n and n.rstrip("0").rstrip(".") == x for n in nums)
