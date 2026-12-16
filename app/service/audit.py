"""Serving checks on the Q&A bank: items that fail are kept out of the online answers and listed for review.

Check "drug in context": every drug named in an item's question or answer must be named in the evidence line, in the
section/subsection title, or be the last drug named before the evidence in the chunk. This catches answers whose drug
heading sits in the previous chunk, for example "adrenaline dose for a child" answered with the glucagon line
"Pediatric: 50mcg/kg every 5mn" (s08_allergic_reaction_0021_q01). The drug list is the team's (mt_safety_test.py).
Check "numbers in source": every number in the English answer must appear in the chunk text.
"""
import re

from . import text as T

DRUGS = """adrenaline epinephrine noradrenaline norepinephrine dopamine dobutamine vasopressin amiodarone adenosine
atropine lidocaine digoxin diltiazem verapamil metoprolol carvedilol bisoprolol propranolol labetalol esmolol
atenolol amlodipine nifedipine nicardipine hydralazine captopril enalapril lisinopril ramipril losartan valsartan
sacubitril spironolactone furosemide hydrochlorothiazide indapamide mannitol nitroglycerin nitroglycerine
isosorbide heparin enoxaparin warfarin rivaroxaban apixaban dabigatran aspirin clopidogrel ticagrelor
streptokinase alteplase tranexamic atorvastatin rosuvastatin insulin empagliflozin dapagliflozin glucagon
hydrocortisone dexamethasone methylprednisolone prednisolone prednisone fludrocortisone salbutamol albuterol theophylline
paracetamol acetaminophen ibuprofen morphine fentanyl ketamine propofol midazolam diazepam lorazepam phenytoin
phenobarbital carbamazepine haloperidol naloxone flumazenil n-acetylcysteine acetylcysteine pralidoxime
ceftriaxone cefotaxime ceftazidime cefazolin amoxicillin ampicillin penicillin cloxacillin piperacillin meropenem
imipenem vancomycin gentamicin ciprofloxacin metronidazole oseltamivir quinine isoniazid ranitidine
metoclopramide ondansetron thiamine lactulose allopurinol colchicine phentolamine deferoxamine nac
tenecteplase tenectaplase metalyse actilyse rt-pa rtpa tnk fomepizole desmopressin dextrose prasugrel bivalirudin
fondaparinux chlorphenamine chlorpheniramine cetirizine diphenhydramine terbutaline isoproterenol digibind patiromer
calcium_gluconate calcium_chloride sodium_bicarbonate potassium_chloride kcl magnesium_sulfate mgso4""".split()
DRUGS = [d.replace("_", " ") for d in DRUGS]
DRUG_RE = re.compile(r"(?<![A-Za-z-])(" + "|".join(sorted((re.escape(d).replace(r"\ ", r"\s+") for d in DRUGS),
                                                          key=len, reverse=True)) + r")(?![A-Za-z])", re.I)
CANON = {"adrenaline": "epinephrine", "noradrenaline": "norepinephrine", "acetaminophen": "paracetamol",
         "albuterol": "salbutamol", "nitroglycerine": "nitroglycerin", "n-acetylcysteine": "acetylcysteine",
         "nac": "acetylcysteine", "tenectaplase": "tenecteplase", "metalyse": "tenecteplase", "tnk": "tenecteplase",
         "actilyse": "alteplase", "rt-pa": "alteplase", "rtpa": "alteplase", "chlorpheniramine": "chlorphenamine",
         "kcl": "potassium chloride", "mgso4": "magnesium sulfate"}


def drugs(t):
    return [CANON.get(k, k) for k in (re.sub(r"\s+", " ", d.lower()) for d in DRUG_RE.findall(t or ""))]


def _find(hay, needle):
    h, n = T.norm(hay), T.norm(needle).strip()
    if not n:
        return -1
    i = h.find(n)
    if i < 0 and len(n) > 40:
        i = h.find(n[:40])
    return i


def check_item(r, chunk, section_title):
    """List of failed checks for one bank item (empty = OK to serve)."""
    fails = []
    ctext = chunk["text"].get("en", "")
    q, a, ev = r["question"].get("en", ""), r["answer"].get("en", ""), r.get("evidence_en", "")
    need = set(drugs(q) + drugs(a))
    if need:
        ok = set(drugs(ev)) | set(drugs(section_title)) | set(drugs(chunk.get("subsection", "")))
        pos = _find(ctext, ev)
        if pos >= 0:
            before = drugs(ctext[:pos])
            if before:
                ok.add(before[-1])
            line_start = ctext.rfind("\n", 0, pos) + 1
            ok |= set(drugs(ctext[line_start:pos]))
        else:
            ok |= set(drugs(ctext))
        missing = sorted(need - ok)
        if missing:
            fails.append("drug_not_in_context:" + ",".join(missing))
    src = T.numbers(ctext) | T.numbers(section_title) | T.numbers(chunk.get("subsection", ""))
    extra = sorted(n for n in T.numbers(a) if not T.num_in(n, src))
    if extra:
        fails.append("number_not_in_chunk:" + ",".join(extra))
    return fails
