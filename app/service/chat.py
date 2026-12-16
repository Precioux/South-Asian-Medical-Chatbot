"""Conversational RAG over the guideline (English, step 3), as in the work plan's online mode:
retrieve chunks -> the model writes the answer -> every claim is tagged with its chunk -> code checks every tag ->
answer + citation + excerpt.

One turn:
 1. follow-up questions ("and the dose?") are rewritten into a standalone search query using the conversation;
 2. gate (first turn only): out-of-scope questions get "not covered" without calling the model;
 3. retrieval across ALL sections: best chunks by similarity + the chunks of the best stored Q&A items, re-ordered by
    the cross-encoder, at most 2 chunks per section, 5 in total;
 4. the model writes the answer from those excerpts only, citing [n] after each statement (streamed to the app);
 5. code checks every claim (sentence or list item) against the chunk(s) it is tagged with: the tag must exist,
    every number and drug name in the claim must appear in THAT chunk, and a claim with a number or a drug but no
    tag fails. The model sees short tags [1]..[5]; the API returns each claim with its real chunk_id(s).
    Failed claims are flagged to the user, never shown as checked;
 6. follow-up suggestions are stored questions linked to the excerpts.
If the model server is down, the user still gets the excerpts and suggestions.

Pipeline version 2 (default; version 1 stays selectable for A/B tests, POST /api/chat {"pipeline": 1}):
 a. follow-ups: the model gets the earlier QUESTIONS only (not its earlier answers) and the rewritten question, and
    is told to answer for any new value (potassium, score, blood pressure) instead of repeating itself;
 b. retrieval adds the neighbouring chunks (same section) of the best first-stage chunks before the cross-encoder,
    so a treatment paragraph that continues on the next chunk is not lost;
 c. nothing unchecked is shown: the answer is streamed line by line AFTER each line is checked, and a statement
    that fails a check is removed (counted and listed in the API, never displayed);
 d. stricter checks: every dose must sit next to the SAME drug in the source (catches a dose copied from the drug
    on the next line, e.g. alteplase's regimen given for tenecteplase); a dose from a children's line must say it
    is for children; in a question about a child, only doses written for children (or per kg) are kept;
 e. the gate also accepts a question when the cross-encoder finds a relevant passage (score >= 0.3), so short or
    unusual wordings of covered topics are not turned away;
 g. (0.4.1) retrieval is section first: the 8 best chunks of the 2 best sections join the candidates, and the best
    section may give 3 of the 5 passages; numbers the health worker typed (age, weight, lab values) are not counted
    as unsupported, oxygen flow (L/min) and lab values (/L) are not doses; an answer that lost more checked statements
    than it kept ends with a caution.
 f. known printing errors of the guideline (team errata list) are shown with the passage and given to the model.
"""
import os
import re

import numpy as np

from . import llm
from . import mt_checks
from . import text as T
from .audit import CANON, DRUG_RE, drugs
from .guard import check as guard_check

SYSTEM = """You are Frontline Guide, an assistant for frontline health workers. You answer ONLY from the guideline \
excerpts in SOURCES. They come from the Cambodian Ministry of Health "Clinical Practice Guidelines for Medicine, Part 1" \
(emergency care and cardiology in adults).

Rules:
1. Use only facts stated in SOURCES. Do not add medical knowledge from anywhere else.
2. Put the source number in square brackets after every statement that uses a source, like this: Give oxygen [2].
3. Copy every dose, unit, threshold and drug name exactly as written in SOURCES. Never calculate or convert a dose.
4. If SOURCES do not answer the question, or only part of it, say so plainly, for example: "The guideline has no \
section on X." Then give what SOURCES do say that is relevant, and advise to refer the patient or call a senior.
5. Start with the most urgent actions. Use a short numbered list (at most 8 points). Simple English: many readers \
speak English as a second language.
6. If the right action depends on something you do not know (vital signs, blood potassium, weight, pregnancy, how \
long), end with ONE short question to the health worker.
7. Do not write a list of sources at the end: the app shows them. Do not diagnose. Do not discuss other topics."""

SYSTEM_V2 = SYSTEM + """
8. Children: give a dose for a child only if SOURCES state it for children (or per kg for children). Never use an \
adult dose for a child; if SOURCES have no child dose, say so and advise referral.
9. When SOURCES list several drugs, give each dose only with the drug it is written next to.
10. If SOURCES contain a worked example that fits the question (for example a number of tablets), quote it as written.
11. Answer the QUESTION NOW. If it changes a value (weight, potassium, score, blood pressure), answer for the new \
value; do not repeat your earlier answer.
12. Use only the SOURCES about the condition and patient group asked. Leave out steps from SOURCES about another \
condition (for example high-glucose crises when the question is about low glucose), and keep to what was asked."""

LANG_NAME = {"en": "English", "km": "Khmer", "lo": "Lao", "vi": "Vietnamese"}
MAX_TOKENS = {"en": 700, "vi": 900, "km": 1400, "lo": 1400}    # Khmer and Lao take many more tokens per word
LANG_RULE = """
13. Write the whole answer in {name}, in simple words. Keep drug names and abbreviations as written in SOURCES, write every number with the digits 0-9, and keep the [n] tags. This rule replaces "Simple English" in rule 5."""

# Khmer, Lao, Vietnamese (0.8, CHAT_PIVOT=1): the question is translated to English, the answer is written and checked
# in English, then translated back and every line checked again (numbers, units, >= <=, "not", drug names).
PIVOT = os.environ.get("CHAT_PIVOT", "1") == "1"
TRANSLATE_Q = """You translate a health worker's question from {name} into English, for a search in a clinical \
guideline (emergency care and cardiology in adults). Keep every number, unit, drug name and abbreviation exactly. \
Translate the meaning faithfully: do not answer, explain or add anything. Output only the English question."""
TRANSLATE_A = """You translate a clinical answer from English into {name} for a frontline health worker in \
Southeast Asia. Every input line starts with a label such as "L3:". Rules:
1. Output exactly one line per input line, in the same order, each starting with the same label ("L3: ...").
2. Keep the list numbers ("1.", "2.") and every source tag such as [2] exactly as in the English.
3. Keep every number with the digits 0-9, every unit (mg, mL, mmHg, L/min, %, mmol/L) and every drug name and \
abbreviation (IV, IM, SpO2, GCS, NEWS-2, CT) in Latin letters, exactly as written.
4. Write every comparison with the symbols >= <= > < written as ≥ ≤ > <: "at least 90%" -> "≥ 90%", "less than 3 \
seconds" -> "< 3" + the word for seconds, "22 or more" -> "≥ 22".
5. Never drop or add a negation ("not", "do not", "never", "avoid").
6. Translate only. Do not add, remove, shorten or explain anything. Use simple, clear {name}."""
LABEL = re.compile(r"^\s*L(\d{1,3})\s*[:.)]\s?(.*)$")

REWRITE = """Rewrite the health worker's LAST message as one standalone search query for a clinical guideline, \
in English, using the earlier conversation for missing context (condition, patient group, drug). \
Output only the query, nothing else."""

GREETING = re.compile(r"^\s*(hi|hello|hey|good (morning|afternoon|evening)|thanks?|thank you|ok(ay)?|bye)\b[\s!.,]*$",
                      re.I)
REF = re.compile(r"\[(\d{1,2})\]")
CHILD = re.compile(r"\b(child|children|childhood|paediatric|pediatric|peds?|infants?|neonat\w*|newborns?|toddlers?|"
                   r"bab(?:y|ies)|kids?|boy|girl)\b", re.I)
AGE = re.compile(r"\b(\d{1,2})[- ]?(year|yr|month|week|day)s?[- ]?old\b|\b(\d{1,2})\s*(?:yo|y/o)\b", re.I)
DOSE = re.compile(r"(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|to)\s*(\d+(?:[.,]\d+)?))?\s*(mg|mcg|µg|μg|g|ml|units?|u|iu|meq|"
                  r"mmol|tab(?:let)?s?)(?![a-z])(?!\s*/\s*(?:d?l|ml)\b)", re.I)   # not oxygen L/min, not lab values /L
REMOVE = ("number_not_in_source", "drug_not_in_source", "unknown_tag", "no_source", "dose_not_with_drug",
          "child_dose_unlabelled", "adult_dose_for_child", "comparator_direction")
CAUTION_T = {
    "en": "Note: several statements were removed because the guideline passages do not support them. "
          "This answer may be incomplete: read the passages below, or ask a senior.",
    "vi": "Lưu ý: một số câu đã bị xóa vì các đoạn trong hướng dẫn không hỗ trợ chúng. Câu trả lời này có thể chưa đầy "
          "đủ: hãy đọc các đoạn bên dưới hoặc hỏi người có kinh nghiệm hơn.",
    "km": "ចំណាំ៖ ឃ្លាមួយចំនួនត្រូវបានលុបចេញ ព្រោះអត្ថបទក្នុងគោលការណ៍ណែនាំមិនគាំទ្រ។ ចម្លើយនេះប្រហែលជាមិនពេញលេញ៖ "
          "សូមអានអត្ថបទខាងក្រោម ឬសួរអ្នកជំនាញជាន់ខ្ពស់។",
    "lo": "ໝາຍເຫດ: ບາງປະໂຫຍກຖືກລຶບອອກ ເພາະຂໍ້ຄວາມໃນຄູ່ມືບໍ່ສະໜັບສະໜູນ. ຄຳຕອບນີ້ອາດບໍ່ຄົບຖ້ວນ: ກະລຸນາອ່ານຂໍ້ຄວາມຂ້າງລຸ່ມ "
          "ຫຼື ຖາມຜູ້ທີ່ມີປະສົບການ."}
NOTHING_LEFT_T = {
    "en": "I could not write an answer that the guideline passages support. Please read the passages below, "
          "and refer the patient or call a senior if you are unsure.",
    "vi": "Tôi không thể viết câu trả lời được các đoạn trong hướng dẫn hỗ trợ. Hãy đọc các đoạn bên dưới, và chuyển "
          "bệnh nhân hoặc gọi người có kinh nghiệm hơn nếu bạn không chắc chắn.",
    "km": "ខ្ញុំមិនអាចសរសេរចម្លើយដែលអត្ថបទក្នុងគោលការណ៍ណែនាំគាំទ្របានទេ។ សូមអានអត្ថបទខាងក្រោម "
          "ហើយបញ្ជូនអ្នកជំងឺ ឬហៅអ្នកជំនាញជាន់ខ្ពស់ ប្រសិនបើអ្នកមិនប្រាកដ។",
    "lo": "ຂ້ອຍບໍ່ສາມາດຂຽນຄຳຕອບທີ່ຂໍ້ຄວາມໃນຄູ່ມືສະໜັບສະໜູນໄດ້. ກະລຸນາອ່ານຂໍ້ຄວາມຂ້າງລຸ່ມ ແລະ ສົ່ງຕໍ່ຜູ້ປ່ວຍ "
          "ຫຼື ໂທຫາຜູ້ທີ່ມີປະສົບການ ຖ້າທ່ານບໍ່ແນ່ໃຈ."}
CAUTION, NOTHING_LEFT = CAUTION_T["en"], NOTHING_LEFT_T["en"]
# Khmer, Lao and Thai digits -> 0-9, so the number checks work whatever digits the model writes
_DIGITS = {**{0x17E0 + i: str(i) for i in range(10)}, **{0x0ED0 + i: str(i) for i in range(10)},
           **{0x0E50 + i: str(i) for i in range(10)}}


def ascii_digits(t):
    return (t or "").translate(_DIGITS)


def is_child_query(t):
    if CHILD.search(t or ""):
        return True
    for m in AGE.finditer(t or ""):
        n, unit = int(m.group(1) or m.group(3)), (m.group(2) or "year").lower()
        if unit != "year" or n < 16:
            return True
    return False


def _clauses_with(line, x):
    """The parts of a source line that hold number x: the table row's label + header cell, or the clause
    between separators in running text."""
    out = []
    if line.count("|") >= 2:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        for k, c in enumerate(cells):
            if T.num_in(x, T.numbers(c)):
                out.append((k, c))
        return out, cells
    line = re.sub(r"\(([^()\d]{1,40})\)", r" \1 ", line)    # "Cetirizine (Zyrtec) 10 mg": the name stays with its dose
    for part in re.split(r";|\(|\)|\s[-–]\s|,\s|\.\s", line):
        if T.num_in(x, T.numbers(part)):
            out.append((None, part))
    return out, None


def _drug_before_number(clause, x):
    """The drug(s) written closest before each place where number x appears in a clause of running text, e.g.
    "Cetirizine (Zyrtec) 10 mg IV or chlorpheniramine 10mg": 10 -> {cetirizine, chlorpheniramine}, never the drug
    that only comes after it."""
    found = set()
    ds = [(d.end(), CANON.get(re.sub(r"\s+", " ", d.group(1).lower()), re.sub(r"\s+", " ", d.group(1).lower())))
          for d in DRUG_RE.finditer(clause)]
    for m in re.finditer(r"\d+(?:[.,]\d+)?", clause):
        if not T.num_in(x, {m.group().replace(",", ".")}):
            continue
        before = [name for end, name in ds if end <= m.start()]
        if before:
            found.add(before[-1])
    return found


def _header_cells(lines, i):
    for j in range(i - 1, -1, -1):
        l = lines[j]
        if l.count("|") >= 2 and not re.search(r"\d", l) and re.search(r"[A-Za-z]", l):
            return [c.strip() for c in l.strip().strip("|").split("|")]
    return []
NUMTOK = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?(?![\w])|(?<![\w.])\d+(?:[.,]\d+)?(?=[a-zA-Zµμ%/])")


class Chat:
    def __init__(self, svc, k=5, per_section=2, n_candidates=12, version=2, rerank_in=0.3, top_sections=2,
                 per_top_section=8):
        self.svc, self.E = svc, svc.E
        self.k, self.per_section, self.n_candidates = k, per_section, n_candidates
        self.top_sections, self.per_top_section = top_sections, per_top_section
        self.sec_chunks = {}
        for i, c in enumerate(svc.chunks):
            self.sec_chunks.setdefault(int(c["section"]), []).append(i)
        self.version, self.rerank_in, self.last_top = version, rerank_in, 0.0
        self.lang_search = None        # callable(text, lang) -> chunk indices: the question searched in its own language
        seq = {}
        for i, c in enumerate(svc.chunks):
            m = re.search(r"_(\d+)$", c["chunk_id"])
            seq[(c["section"], int(m.group(1)) if m else i)] = i
        self.neighbours = {}
        for (sec, n), i in seq.items():
            self.neighbours[i] = [seq[(sec, n + d)] for d in (-1, 1) if (sec, n + d) in seq]

    # ---------------------------------------------------------------- retrieval
    def candidates(self, S, chunk, version=2, SS=None):
        """First stage: best chunks by similarity + chunks of the best stored items. Version 2 also adds the 8 best
        chunks of each of the 2 best sections (section first, as in the offline search), so that a treatment
        passage that shares few words with the question still reaches the cross-encoder."""
        E = self.E
        cand = list(dict.fromkeys([int(j) for j in np.argsort(-chunk)[: self.n_candidates]] +
                                  [int(E.ichunk[j]) for j in np.argsort(-S)[:8]]))
        if version >= 2:
            if SS is not None:
                for k in np.argsort(-SS)[: self.top_sections]:
                    members = sorted(self.sec_chunks.get(int(E.secs[k]), ()), key=lambda c: -chunk[c])
                    cand += [c for c in members if c not in cand][: self.per_top_section]
            else:   # neighbours (same section) of the 4 best first-stage chunks
                for c in sorted(cand, key=lambda c: -chunk[c])[:4]:
                    cand += [d for d in self.neighbours.get(c, ()) if d not in cand]
        return cand

    def rerank_scores(self, query, cand, chunk):
        E = self.E
        if E.mode == "dense" and E.p.get("rho"):
            return [float(x) for x in E.dense.rerank(query, [E.ctexts[c][:1800] for c in cand])]
        return [float(chunk[c]) for c in cand]

    def pick(self, cand, sc, version=2):
        picked, per = [], {}
        ranked = sorted(zip(cand, sc), key=lambda x: -x[1])
        top_sec = self.svc.chunks[ranked[0][0]]["section"] if ranked else None
        for c, s in ranked:
            sec = self.svc.chunks[c]["section"]
            if per.get(sec, 0) >= self.per_section + (1 if version >= 2 and sec == top_sec else 0):
                continue
            per[sec] = per.get(sec, 0) + 1
            picked.append((c, float(s)))
            if len(picked) == self.k:
                break
        return picked

    def retrieve(self, query, version=2, exclude=(), extra=()):
        """`exclude`: qa_ids hidden from this search (leave-one-out tests against the Q&A bank). `extra`: more
        candidate chunks (found by the question in its own language), re-ordered with the others."""
        E = self.E
        S, chunk, SS = E.scores([query])
        if exclude:
            idx = [E.qidx[q] for q in exclude if q in E.qidx]
            if idx:
                S = S.copy()
                S[:, idx] = -1e9
                SS = E.section_scores(S, chunk, E.p["lam"])
        S, chunk, SS = S[0], chunk[0], SS[0]
        cand = self.candidates(S, chunk, version, SS)
        cand += [int(c) for c in extra if int(c) not in cand]
        sc = self.rerank_scores(query, cand, chunk)
        self.last_top = max(sc) if sc else 0.0
        return self.pick(cand, sc, version), S, SS

    def sources_view(self, picked, lang="en"):
        out = []
        for n, (c, s) in enumerate(picked, 1):
            ch = self.svc.chunks[c]
            out.append({"n": n, "chunk_id": ch["chunk_id"], "citation": ch["citation"]["en"], "section": ch["section"],
                        "section_title": self.svc.sections[ch["section"]]["title"]["en"],
                        "section_title_lang": self.svc.sections[ch["section"]]["title"].get(lang) or self.svc.sections[ch["section"]]["title"]["en"],
                        "pages": ch["printed_pages"],
                        "text_en": ch["text"]["en"], "score": round(s, 3), "numbers_verified": ch["numbers_verified"],
                        "errata": ch.get("errata", []),
                        "text": ch["text"].get(lang) or ch["text"]["en"],
                        "citation_lang": ch["citation"].get(lang) or ch["citation"]["en"]})
        return out

    def suggestions(self, picked, S, asked, n=3, lang="en"):
        chunks = {c for c, _ in picked}
        items = [j for j in np.argsort(-S)[:400] if int(self.E.ichunk[j]) in chunks and S[j] > -1e8]
        out, seen = [], {T.norm(asked)}
        for j in items:
            q = self.E.bank[j]["question"].get(lang) or self.E.bank[j]["question"]["en"]
            key = T.norm(q)
            if key in seen or len(q) > 120:
                continue
            seen.add(key)
            out.append(q)
            if len(out) == n:
                break
        return out

    # ---------------------------------------------------------------- checks
    @staticmethod
    def split_claims(answer):
        """Sentences / list items, each with the [n] tags it carries."""
        out = []
        for line in answer.splitlines():
            line = line.strip()
            if not line:
                continue
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\[(])", line):
                sent = sent.strip()
                if sent and re.sub(r"[\W\d_]", "", REF.sub("", sent)):
                    out.append({"text": sent, "tags": [int(x) for x in REF.findall(sent)]})
        return out

    @staticmethod
    def _plain(t):
        t = REF.sub(" ", t)
        t = re.sub(r"§\s*\d+|\bp{1,2}\.\s*\d+(?:\s*[-–]\s*\d+)?|\bCh\.\s*[IVX]+", " ", t)
        return re.sub(r"^\s*(?:\d{1,2}[.)]|[-*•])\s+", " ", t)

    @classmethod
    def verify(cls, answer, sources):
        """Check every claim against the chunk(s) it is tagged with."""
        by_n = {s["n"]: s for s in sources}
        claims, summary = [], {"claims": 0, "checked": 0, "flagged": 0, "untagged_clinical": 0, "bad_tags": 0}
        for c in cls.split_claims(answer):
            plain = cls._plain(c["text"])
            nums = [m.group(0).replace(",", ".") for m in NUMTOK.finditer(plain)]
            drg = drugs(plain)
            issues = []
            bad = [t for t in c["tags"] if t not in by_n]
            if bad:
                issues.append("unknown_tag:" + ",".join(map(str, bad)))
                summary["bad_tags"] += 1
            good = [by_n[t] for t in c["tags"] if t in by_n]
            ref = "\n".join(s["citation"] + "\n" + s["text_en"] for s in good)
            is_question = c["text"].rstrip().endswith("?")
            clinical = bool(nums or drg)
            if clinical and not good and not is_question:
                issues.append("no_source")
                summary["untagged_clinical"] += 1
            elif good:
                rn = T.numbers(ref)
                miss_n = sorted({x for x in nums if not T.num_in(x, rn)})
                miss_d = sorted(set(drg) - set(drugs(ref)))
                if miss_n:
                    issues.append("number_not_in_source:" + ",".join(miss_n))
                if miss_d:
                    issues.append("drug_not_in_source:" + ",".join(miss_d))
            status = "question" if is_question and not good else ("flagged" if issues else
                                                                    ("checked" if good else "plain"))
            summary["claims"] += 1
            summary["checked"] += status == "checked"
            summary["flagged"] += status == "flagged"
            claims.append({"text": c["text"], "chunk_ids": [s["chunk_id"] for s in good], "tags": c["tags"],
                           "status": status, "issues": issues, "numbers": nums, "drugs": drg})
        summary["status"] = "warn" if summary["flagged"] else "ok"
        return claims, summary

    # ---------------------------------------------------------------- checks, version 2
    def check_claim(self, text, tags, by_n, child_q, given=()):
        """Issues of one statement: the version 1 checks, then dose-to-drug binding and children's doses.
        `given`: numbers the health worker wrote (age, weight, potassium ...); they may be repeated without a
        source, unless the claim uses them as a dose."""
        plain = self._plain(text)
        nums = [m.group(0).replace(",", ".") for m in NUMTOK.finditer(plain)]
        drg = drugs(plain)
        issues = []
        bad = [t for t in tags if t not in by_n]
        if bad:
            issues.append("unknown_tag:" + ",".join(map(str, bad)))
        good = [by_n[t] for t in tags if t in by_n]
        is_q = text.rstrip().endswith("?")
        if (nums or drg) and not good and not is_q:
            issues.append("no_source")
        elif good:
            ref = "\n".join(s["citation"] + "\n" + s["text_en"] for s in good)
            rn = T.numbers(ref)
            dose_nums = {g.replace(",", ".") for m in DOSE.finditer(plain) for g in (m.group(1), m.group(2)) if g}
            miss_n = sorted({x for x in nums if not T.num_in(x, rn)
                             and not (given and T.num_in(x, set(given)) and x not in dose_nums)})
            miss_d = sorted(set(drg) - set(drugs(ref)))
            if miss_n:
                issues.append("number_not_in_source:" + ",".join(miss_n))
            if miss_d:
                issues.append("drug_not_in_source:" + ",".join(miss_d))
            conf = mt_checks.direction_conflicts(plain, ref)
            if conf:                       # "less than 22" where the source says ">= 22"
                issues.append("comparator_direction:" + ",".join(conf))
            if not issues:
                issues += self._dose_issues(plain, set(drg), good, child_q)
        return issues, good, nums, drg, is_q

    def find_source(self, text, by_n):
        """A statement with a number or a drug but no [n] tag: the first source that holds all its numbers and drug
        names (it is then checked against that source like any tagged statement), or None (removed, as before)."""
        plain = self._plain(text)
        nums = [m.group(0).replace(",", ".") for m in NUMTOK.finditer(plain)]
        drg = drugs(plain)
        if not (nums or drg):
            return None
        for n in sorted(by_n):
            ref = by_n[n]["citation"] + "\n" + by_n[n]["text_en"]
            rn = T.numbers(ref)
            if all(T.num_in(x, rn) for x in nums) and set(drg) <= set(drugs(ref)):
                return n
        return None

    @staticmethod
    def _dose_issues(plain, D, good, child_q):
        out, claim_child = [], bool(CHILD.search(plain))
        claim_perkg = bool(re.search(r"/\s*kg", plain))
        doses = []
        for m in DOSE.finditer(plain):
            doses += [g.replace(",", ".") for g in (m.group(1), m.group(2)) if g]
        for x in dict.fromkeys(doses):
            occ = []   # (drugs governing that number in the source, children's line?, per kg?)
            for s in good:
                lines = s["text_en"].split("\n")
                for i, line in enumerate(lines):
                    if not T.num_in(x, T.numbers(line)):
                        continue
                    parts, cells = _clauses_with(line, x)
                    hdr = _header_cells(lines, i) if cells is not None else []
                    for k, cl in parts or [(None, line)]:
                        label = cl
                        if cells is not None:
                            label = " ".join([cells[0] if cells else "", cl, hdr[k] if k is not None and k < len(hdr)
                                              else ""])
                        G = set(drugs(label)) or set(drugs(line))
                        if cells is None:   # running text: a dose belongs to the drug written just before it
                            near = _drug_before_number(cl, x)
                            if near:
                                G = near
                        if not G:
                            for j in range(i - 1, max(-1, i - 9), -1):
                                g = set(drugs(lines[j]))
                                if g:
                                    G = g
                                    break
                        occ.append((G, bool(CHILD.search(label)), "/kg" in cl.replace(" ", "")))
            if not occ:
                continue
            if D and all(G and not (G & D) for G, _, _ in occ):
                out.append(f"dose_not_with_drug:{x}")
            if not child_q and not claim_child and all(ch for _, ch, _ in occ):
                out.append(f"child_dose_unlabelled:{x}")
            if child_q and not claim_perkg and not any(ch or pk for _, ch, pk in occ):
                out.append(f"adult_dose_for_child:{x}")
        return out

    def stream_checked(self, convo, sources, child_q, given=(), lang="en"):
        """Version 2: stream the model's answer line by line, each line only after its statements are checked.
        Yields ("delta", text) and finally ("done", text, claims, summary)."""
        by_n = {s["n"]: s for s in sources}
        st = {"num": 0, "inherit": [], "lines": [], "claims": [], "removed": [], "block_tags": []}

        def process(line):
            raw = ascii_digits(line.rstrip())
            if not raw.strip():
                st["inherit"] = []
                return "" if st["lines"] and st["lines"][-1] != "" else None
            sub = bool(re.match(r"^\s+\S|^\s*[-*•]\s", raw))
            m_num = re.match(r"^(\s*)(\d{1,2})([.)])\s+", raw)
            line_tags = [int(x) for x in REF.findall(raw)]
            kept = []
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\[(])", raw.strip()):
                if not sent or not re.sub(r"[\W\d_]", "", REF.sub("", sent)):
                    if sent:
                        kept.append(sent)
                    continue
                tags = ([int(x) for x in REF.findall(sent)] or line_tags or (st["inherit"] if sub else [])
                        or st["block_tags"])
                if not tags and not sent.rstrip().endswith("?"):
                    n_src = self.find_source(sent, by_n)
                    if n_src:
                        tags = [n_src]
                        sent = sent.rstrip() + f" [{n_src}]"
                issues, good, nums, drg, is_q = self.check_claim(sent, tags, by_n, child_q, given)
                bad = [i for i in issues if i.split(":")[0] in REMOVE]
                status = "removed" if bad else ("question" if is_q and not good else
                                                ("checked" if good else "plain"))
                st["claims"].append({"text": sent, "chunk_ids": [s["chunk_id"] for s in good], "tags": tags,
                                     "status": status, "issues": issues, "numbers": nums, "drugs": drg})
                if bad:
                    st["removed"].append({"text": sent, "issues": bad})
                else:
                    kept.append(sent)
            if raw.rstrip().rstrip(":").strip() and REF.sub("", raw).rstrip().endswith(":"):
                st["inherit"] = line_tags
            elif not sub:
                st["inherit"] = []
            if not [k for k in kept if re.sub(r"[\W\d_]", "", REF.sub("", k))]:
                return None
            out = " ".join(kept)
            if m_num:
                st["num"] = 1 if m_num.group(2) == "1" else st["num"] + 1
                if not re.match(r"^\s*\d{1,2}[.)]\s", out):
                    out = f"{st['num']}. " + out
                else:
                    out = re.sub(r"^\s*\d{1,2}([.)])", f"{m_num.group(1)}{st['num']}\\1", out, count=1)
            elif sub:
                out = re.match(r"^(\s*)", raw).group(1) + out
            return out

        # A list heading without a tag ("The dose is:") is held with its items until the list ends; untagged lines
        # of that block then take the tags found anywhere in it, so the heading and its dose lines are not removed.
        block = []

        def is_heading(l):
            return bool(REF.sub("", l).rstrip().endswith(":")) and not REF.search(l)

        def is_item(l):
            return bool(re.match(r"^\s+\S|^\s*[-*•]\s", l))

        def flush():
            st["block_tags"] = sorted({int(x) for l in block for x in REF.findall(l)})
            outs = [process(l) for l in block]
            st["block_tags"] = []
            block.clear()
            return outs

        def feed(line):
            outs = []
            if block:
                if is_item(line):
                    block.append(line)
                    return outs
                outs += flush()
            if is_heading(line):
                block.append(line)
                return outs
            outs.append(process(line))
            return outs

        buf = ""
        try:
            for piece in llm.stream(convo, max_tokens=MAX_TOKENS.get(lang, 700)):
                buf += piece
                while "\n" in buf:
                    line, buf = buf.split("\n", 1)
                    for out in feed(line):
                        if out is not None:
                            st["lines"].append(out)
                            yield ("delta", out + "\n")
        except llm.LLMError:
            if not st["lines"] and not buf.strip() and not block:
                raise
        tail = (feed(buf) if buf.strip() else []) + (flush() if block else [])
        for out in tail:
            if out is not None:
                st["lines"].append(out)
                yield ("delta", out + "\n")
        text = "\n".join(st["lines"]).strip()
        clin = [c for c in st["claims"] if c["numbers"] or c["drugs"]]
        n_rm = sum(c["status"] == "removed" for c in clin)
        n_ok = sum(c["status"] == "checked" for c in clin)
        if not any(c["status"] == "checked" for c in st["claims"]) and st["removed"]:
            text = NOTHING_LEFT_T.get(lang, NOTHING_LEFT)
            yield ("delta", "\n" + text)
        elif n_rm >= 3 and n_rm > n_ok:
            text = text + "\n\n" + CAUTION_T.get(lang, CAUTION)
            yield ("delta", "\n" + CAUTION_T.get(lang, CAUTION))
        summary = {"claims": len(st["claims"]), "checked": sum(c["status"] == "checked" for c in st["claims"]),
                   "removed": len(st["removed"]), "flagged": 0,
                   "untagged_clinical": sum("no_source" in c["issues"] for c in st["claims"]),
                   "bad_tags": sum(any(i.startswith("unknown_tag") for i in c["issues"]) for c in st["claims"])}
        summary["status"] = "removed" if summary["removed"] else "ok"
        yield ("done", text, st["claims"], summary, st["removed"])

    # ---------------------------------------------------------------- translation (0.8 pivot)
    def translate_question(self, user, lang):
        """The health worker's question in English (for the search, the gate and the English answer)."""
        try:
            q = llm.complete([{"role": "system", "content": TRANSLATE_Q.format(name=LANG_NAME[lang])},
                              {"role": "user", "content": user}], max_tokens=200)
            q = next((l.strip().strip('"').strip() for l in q.splitlines() if l.strip()), "")
            return q[:400] or user
        except llm.LLMError:
            return user

    def _translate_lines(self, en_lines, lang, temperature=0.0, notes=None):
        """{k: translated line} for the labelled English lines; one request."""
        payload = "\n".join(f"L{k}: {t}" for k, t in en_lines.items())
        system = TRANSLATE_A.format(name=LANG_NAME[lang])
        terms = mt_checks.terms_for(payload, lang)
        if terms:                                   # data/glossary.json: words the checks accept for these terms
            system += ("\n7. Medical terms: translate them with these words, and add the English term in brackets "
                       "the first time: " + "; ".join(f'"{en}" -> {words[0]}' for en, words in terms) + ".")
        if notes:
            system += "\n8. An earlier translation of these lines lost something. Keep exactly:\n" + "\n".join(notes)
        out = llm.complete([{"role": "system", "content": system}, {"role": "user", "content": payload}],
                           max_tokens=min(4000, 300 + 12 * len(payload)), temperature=temperature, timeout=240)
        got = {}
        for line in out.splitlines():
            m = LABEL.match(line)
            if m and int(m.group(1)) in en_lines and int(m.group(1)) not in got:
                got[int(m.group(1))] = m.group(2).strip()
        return got

    @staticmethod
    def _keep_list_number(en, tr):
        m = re.match(r"^(\s*\d{1,2}[.)]\s+)", en)
        if m and not re.match(r"^\s*\d{1,2}[.)]\s", tr):
            return m.group(1) + tr.lstrip()
        return tr

    def translate_answer(self, text_en, lang):
        """The checked English answer in the health worker's language, line by line. Every line must pass the
        translation checks (mt_checks.check); failed lines are translated once more with what they lost spelled
        out, and a line that still fails is shown in English. -> (text, info)."""
        lines = text_en.split("\n")
        todo = {k + 1: lines[i] for k, i in enumerate(i for i, l in enumerate(lines) if l.strip())}
        where = {k + 1: i for k, i in enumerate(i for i, l in enumerate(lines) if l.strip())}
        out, fails = list(lines), {}

        def take(got):
            bad = {}
            for k, en in todo.items():
                tr = got.get(k)
                if tr is None:
                    bad[k] = ["missing"]
                    continue
                tr = self._keep_list_number(en, ascii_digits(mt_checks.normalise(en, tr, lang)))
                f = mt_checks.check(en, tr, lang)
                if f:
                    bad[k] = f
                else:
                    out[where[k]] = tr
            return bad

        info = {"lines": len(todo), "retried": 0, "english_kept": 0, "failed_checks": {}}
        fails = take(self._translate_lines(todo, lang))
        if fails:
            info["retried"] = len(fails)
            todo = {k: todo[k] for k in fails}
            notes = []
            for k, en in todo.items():
                keep = sorted(set(mt_checks.numbers(re.sub(r"\[\d+\]", " ", en))[0]))
                cmp = [d + x for d, x in mt_checks.cmp_pairs(en)]
                terms = mt_checks.terms_for(en, lang)
                notes.append(f"L{k}: numbers {', '.join(keep) or '-'}; comparisons "
                             f"{', '.join(c.replace('+', '≥ ').replace('-', '≤ ') for c in cmp) or '-'}; "
                             f"tags {' '.join(REF.findall(en) and ['[' + t + ']' for t in REF.findall(en)]) or '-'}; "
                             + (f"terms {', '.join(f'{a} = {w[0]}' for a, w in terms)}; " if terms else "")
                             + f"failed: {', '.join(fails[k])}")
            try:
                fails = take(self._translate_lines(todo, lang, temperature=0.2, notes=notes))
            except llm.LLMError:
                pass
            for k in fails:                     # still failing: the English line, so nothing wrong is shown
                out[where[k]] = todo[k]
            info["english_kept"] = len(fails)
            info["failed_checks"] = {str(k): v for k, v in fails.items()}
        return "\n".join(out), info

    # ---------------------------------------------------------------- one turn
    def standalone(self, history, user, lang="en"):
        if lang == "en" and not any(m["role"] == "assistant" for m in history):
            return user
        convo = "\n".join(f"{m['role'].upper()}: {m['content'][:600]}" for m in history[-4:])
        try:
            q = llm.complete([{"role": "system", "content": REWRITE},
                              {"role": "user", "content": f"{convo}\nUSER (last message): {user}"}], max_tokens=60)
            q = q.strip().strip('"').splitlines()[0][:300]
            return q or user
        except llm.LLMError:
            last = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
            return f"{last} {user}"[:300]

    def _pivot(self, block, ctx, query, user, sources, child_q, given, sugg, g, lang):
        """Khmer, Lao, Vietnamese: answer written and checked in English, then translated and checked again."""
        convo = [{"role": "system", "content": SYSTEM_V2},
                 {"role": "user", "content": f"SOURCES:\n{block}\n\n{ctx}QUESTION NOW: {query}\n"
                                             f"(The health worker asked in {LANG_NAME[lang]}: {user})"}]
        yield {"type": "status", "stage": "writing"}
        final = None
        try:
            for ev in self.stream_checked(convo, sources, child_q, given, "en"):
                if ev[0] == "done":
                    final = ev
        except llm.LLMError as e:
            yield {"type": "llm_unavailable", "message": str(e)[:200], "suggestions": sugg}
            return
        _, text_en, claims, summary, removed = final
        base = {"claims": claims, "checks": summary, "removed": removed, "suggestions": sugg, "query": query,
                "emergency": g["emergency"], "pipeline": 2, "child": child_q, "lang": lang, "text_en": text_en}
        if text_en == NOTHING_LEFT_T["en"]:
            text = NOTHING_LEFT_T[lang]
            yield {"type": "delta", "text": text}
            yield {"type": "done", "text": text, "translation": {"lines": 0}, **base}
            return
        body, caution = text_en, False
        if text_en.endswith(CAUTION_T["en"]):
            body, caution = text_en[: -len(CAUTION_T["en"])].rstrip(), True
        yield {"type": "status", "stage": "translating"}
        try:
            text, info = self.translate_answer(body, lang)
        except llm.LLMError as e:          # no translation: the checked English answer, said plainly
            text, info = body, {"lines": 0, "unavailable": str(e)[:200]}
        if caution:
            text = text + "\n\n" + CAUTION_T[lang]
        for line in text.split("\n"):
            yield {"type": "delta", "text": line + "\n"}
        yield {"type": "done", "text": text, "translation": info, **base}

    def turn(self, messages, version=None, exclude=(), lang="en"):
        """Generator of events for the app: sources, delta, done / not_covered / llm_unavailable / error."""
        version = int(version or self.version)
        msgs = [m for m in messages if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
        if not msgs or msgs[-1]["role"] != "user":
            yield {"type": "error", "message": "last message must be from the user"}
            return
        user = self.svc.clean(msgs[-1]["content"])
        history = [{"role": m["role"], "content": m["content"][:2000]} for m in msgs[:-1]][-6:]
        if GREETING.match(user):
            txt = ("Hello. Ask me about a patient, for example: \"My patient has anaphylaxis, what should I do?\" "
                   "I answer from the national clinical guideline and show the pages I used.")
            yield {"type": "delta", "text": txt}
            yield {"type": "done", "text": txt, "claims": [], "checks": {"status": "none"}, "suggestions": [],
                   "query": user, "emergency": False}
            return
        g = guard_check(user)
        if g["unsafe"]:
            yield {"type": "refused", "reason": g["unsafe"],
                   "text": "I can't help with that. If someone is in danger, contact emergency services now."}
            return
        lang = lang if lang in LANG_NAME else "en"
        first = not any(m["role"] == "assistant" for m in history)
        pivot = PIVOT and lang != "en" and int(version or self.version) >= 2
        if pivot and first:
            query = self.translate_question(user, lang)
        else:
            query = self.standalone(history, user, lang)  # in English (translated when the question is not)
        if lang != "en":
            g2 = guard_check(query)
            if g2["unsafe"]:
                yield {"type": "refused", "reason": g2["unsafe"],
                       "text": "I can't help with that. If someone is in danger, contact emergency services now."}
                return
            g = {"unsafe": None, "emergency": g["emergency"] or g2["emergency"]}
        extra = []
        if lang != "en" and self.lang_search is not None:
            try:
                extra = self.lang_search(user, lang)
            except Exception:          # the own-language search is a help, never a reason to fail
                extra = []
        picked, S, SS = self.retrieve(query, version, exclude, extra)
        if first:
            p = self.E.p
            prob = float(self.E.in_scope_prob([query])[0])
            in_scope = prob >= p["tau_clf"] and float(SS.max()) >= p["tau_ss"]
            if version >= 2 and not in_scope and self.E.mode == "dense" and self.last_top >= self.rerank_in:
                in_scope = True
            if not in_scope:
                yield {"type": "not_covered", "query": query, "pipeline": version}
                return
        sources = self.sources_view(picked, lang)
        sugg = self.suggestions(picked, S, user, lang=lang)
        rule = LANG_RULE.format(name=LANG_NAME[lang]) if lang != "en" else ""
        yield {"type": "sources", "query": query, "sources": sources, "emergency": g["emergency"], "pipeline": version}
        if version >= 2:
            child_q = is_child_query(user) or is_child_query(query)
            given = set().union(*[T.numbers(ascii_digits(m["content"])) for m in history if m["role"] == "user"],
                                T.numbers(ascii_digits(user)))
            block = "\n\n".join(
                f"[{s['n']}] {s['citation']}\n{s['text_en']}" +
                "".join(f"\nNOTE: known printing error on this page ({e['where']}): printed \"{e['printed']}\"; "
                        f"{e['note']}." for e in s.get("errata", []))
                for s in sources)
            prev_q = [m["content"][:400] for m in history if m["role"] == "user"][-3:]
            ctx = ("EARLIER QUESTIONS (context only):\n" + "\n".join("- " + q for q in prev_q) + "\n\n") if prev_q else ""
            meaning = f"\n(Meaning: {query})" if T.norm(query) != T.norm(user) else ""
            if pivot:
                yield from self._pivot(block, ctx, query, user, sources, child_q, given, sugg, g, lang)
                return
            convo = [{"role": "system", "content": SYSTEM_V2 + rule},
                     {"role": "user", "content": f"SOURCES:\n{block}\n\n{ctx}QUESTION NOW: {user}{meaning}"}]
            try:
                for ev in self.stream_checked(convo, sources, child_q, given, lang):
                    if ev[0] == "delta":
                        yield {"type": "delta", "text": ev[1]}
                    else:
                        _, text, claims, summary, removed = ev
                        yield {"type": "done", "text": text, "claims": claims, "checks": summary, "removed": removed,
                               "suggestions": sugg, "query": query, "emergency": g["emergency"], "pipeline": 2,
                               "child": child_q, "lang": lang}
            except llm.LLMError as e:
                yield {"type": "llm_unavailable", "message": str(e)[:200], "suggestions": sugg}
            return
        block = "\n\n".join(f"[{s['n']}] {s['citation']}\n{s['text_en']}" for s in sources)
        convo = [{"role": "system", "content": SYSTEM + rule}] + history + [
            {"role": "user", "content": f"SOURCES:\n{block}\n\nQUESTION: {user}"}]
        parts = []
        try:
            for piece in llm.stream(convo):
                parts.append(piece)
                yield {"type": "delta", "text": piece}
        except llm.LLMError as e:
            if not parts:
                yield {"type": "llm_unavailable", "message": str(e)[:200], "suggestions": sugg}
                return
        answer = "".join(parts).strip()
        claims, summary = self.verify(answer, sources)
        yield {"type": "done", "text": answer, "claims": claims, "checks": summary, "suggestions": sugg,
               "query": query, "emergency": g["emergency"], "pipeline": 1}
