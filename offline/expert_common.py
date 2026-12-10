"""Shared by the expert-validation scripts (reword_expert.py, validate_expert.py, judge_expert.py).

The expert questions (data/Cambodia_Medicine_AI_Validation_Questions_EN_KM_v1.xlsx, 20 questions answerable from this
guideline, English + Khmer) are a TEST SET ONLY: never used for training, tuning, thresholds or generation prompts.
"""
import html, json, os, re, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XLSX = os.path.join(ROOT, "data", "Cambodia_Medicine_AI_Validation_Questions_EN_KM_v1.xlsx")
D = os.path.join(ROOT, "out", "offline", "validation")
LANGS = ["en", "km", "lo", "vi"]


def read_xlsx(path=XLSX):
    """First sheet -> list of rows (strings). Stdlib only (openpyxl is not installed in the envs)."""
    z = zipfile.ZipFile(path)
    ss = [html.unescape(re.sub("<[^>]+>", "", m))
          for m in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S)]
    rows = []
    for r in re.findall(r"<row [^>]*>(.*?)</row>", z.read("xl/worksheets/sheet1.xml").decode(), re.S):
        row = []
        for a, b in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", r, re.S):
            v = re.search(r"<v>(.*?)</v>", b or "")
            row.append((ss[int(v.group(1))] if 't="s"' in a else v.group(1)) if v else "")
        rows.append(row)
    return rows


def expert_questions():
    """-> [{id, en, km, expected_en, expected_km, section}] by header name (not by column position)."""
    rows = read_xlsx()
    h = rows[0]
    col = {"id": h.index("ID"), "en": h.index("Question (English)"), "km": h.index("សំណួរ (ខ្មែរ)"),
           "expected_en": h.index("Expected answer (English)"), "expected_km": h.index("ចម្លើយរំពឹងទុក (ខ្មែរ)"),
           "section": h.index("Guideline section")}
    out = []
    for r in rows[1:]:
        r = r + [""] * (len(h) - len(r))
        if r[col["en"]].strip():
            out.append({k: r[i].strip() for k, i in col.items()})
    return out


def wj(name, obj):
    os.makedirs(D, exist_ok=True)
    json.dump(obj, open(os.path.join(D, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def rj(name):
    p = os.path.join(D, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
