#!/usr/bin/env python
"""PI-update slides for offline mode (9 slides, speaker notes).  <nevo-study python> offline/make_slides.py
-> out/offline/report/offline_mode_update.pptx. Figures from out/offline/report/figs (make_report_figs.py,
make_search_figs.py); numbers as in out/offline/report/index.html."""
import os

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "out", "offline", "report", "figs")
OUT = os.path.join(ROOT, "out", "offline", "report", "offline_mode_update.pptx")
FG, MUTED, ACCENT, LINE, PAPER = RGBColor(0x1B, 0x1E, 0x24), RGBColor(0x5B, 0x62, 0x70), RGBColor(0x1F, 0x6F, 0xD1), \
    RGBColor(0xE1, 0xE4, 0xEA), RGBColor(0xF7, 0xF8, 0xFA)
OK, BAD = RGBColor(0x13, 0x7A, 0x3A), RGBColor(0xB4, 0x23, 0x23)
W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.6)

prs = Presentation()
prs.slide_width, prs.slide_height = W, H
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, paras, size=18, color=FG, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri"):
    """paras: list of str or (str, dict(size,color,bold,bullet))."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, p in enumerate(paras):
        s, o = (p, {}) if isinstance(p, str) else p
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.space_after = Pt(o.get("after", 8))
        r = par.add_run()
        r.text = (u"•  " if o.get("bullet") else "") + s
        r.font.size = Pt(o.get("size", size))
        r.font.bold = o.get("bold", bold)
        r.font.color.rgb = o.get("color", color)
        r.font.name = font
    return tb


def title(slide, t, kicker=None):
    if kicker:
        text(slide, MARGIN, Inches(0.35), W - 2 * MARGIN, Inches(0.4), [kicker], size=13, color=ACCENT, bold=True)
    text(slide, MARGIN, Inches(0.7), W - 2 * MARGIN, Inches(1.0), [t], size=28, bold=True)


def picture(slide, name, x, y, w, h):
    """Fit the image into the box, keeping its aspect ratio, centred."""
    p = os.path.join(FIG, name)
    iw, ih = Image.open(p).size
    s = min(w / iw, h / ih)
    pw, ph = int(iw * s), int(ih * s)
    slide.shapes.add_picture(p, x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)


def box(slide, x, y, w, h, head, body, fill=PAPER, head_color=ACCENT, size=15, anchor=MSO_ANCHOR.MIDDLE):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    s.adjustments[0] = 0.08
    s.fill.solid(); s.fill.fore_color.rgb = fill
    s.line.color.rgb = LINE
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.15)
    tf.margin_top = Inches(0.12)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = head
    r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = head_color; r.font.name = "Calibri"
    if body:
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = body
        r2.font.size = Pt(size - 2); r2.font.color.rgb = FG; r2.font.name = "Calibri"
    return s


def arrow(slide, x, y, w, h):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x, y, w, h)
    a.fill.solid(); a.fill.fore_color.rgb = LINE; a.line.fill.background()


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


def footer(slide, n):
    text(slide, MARGIN, H - Inches(0.45), W - 2 * MARGIN, Inches(0.3),
         [f"Offline mode · PI update · 29 Nov 2026 · {n}"], size=10, color=MUTED)


# ---------------------------------------------------------------- 1 title
s = prs.slides.add_slide(BLANK)
text(s, MARGIN, Inches(2.2), W - 2 * MARGIN, Inches(1.4), ["Offline mode: a safe phone search over the guideline"],
     size=40, bold=True)
text(s, MARGIN, Inches(3.6), W - 2 * MARGIN, Inches(1.2),
     ["Cambodian adult Emergency & Cardiology guideline · English, Khmer, Lao, Vietnamese",
      ("Project 8 · Person B · update 29 Nov 2026", {"color": MUTED, "size": 16})], size=20, color=MUTED)
notes(s, "Today I want to show where offline mode stands: what we built, the one problem that dominated the search work, "
         "how we solved most of it, and one design decision I'd like you to agree with: the phone never shows a single "
         "answer directly, it always shows a short list of matching questions. At the end I have three things I need "
         "help with.")

# ---------------------------------------------------------------- 2 goal + pipeline
s = prs.slides.add_slide(BLANK)
title(s, "No internet on the phone, so everything is prepared and checked beforehand", "THE GOAL")
text(s, MARGIN, Inches(1.75), W - 2 * MARGIN, Inches(1.2),
     ["A health worker types a question in their language. The phone finds matching stored questions; the user picks one "
      "and sees its answer with the citation and the guideline excerpt. Nothing is generated on the phone."], size=18)
steps = [("1  Translate", "1,626 guideline chunks → km, lo, vi"), ("2  Q&A bank", "questions + answers from each chunk"),
         ("3  Clean", "drop, merge, make look-alikes specific"), ("4  Audit", "translation quality checks"),
         ("5  Search", "find the right stored question")]
bw, gap = Inches(2.15), Inches(0.33)
x0, y0 = MARGIN, Inches(3.4)
for i, (h_, b_) in enumerate(steps):
    x = x0 + i * (bw + gap)
    box(s, x, y0, bw, Inches(1.5), h_, b_, size=17)
    if i < len(steps) - 1:
        arrow(s, x + bw + Inches(0.05), y0 + Inches(0.6), gap - Inches(0.1), Inches(0.3))
text(s, MARGIN, Inches(5.4), W - 2 * MARGIN, Inches(1.2),
     ["All offline: SEA-LION-v4-27B for translation and question writing, BGE-M3 for search. "
      "Every number in this talk is from a held-out test set."], size=16, color=MUTED)
footer(s, 2)
notes(s, "Offline mode has to work without internet, so we cannot run a large model on the phone. Instead we prepare "
         "everything in advance: we translate the guideline, write a bank of questions and answers from it, clean that "
         "bank, audit the translations, and then the phone only has to search. Because nothing is generated on the phone, "
         "every answer a user can see has passed our checks. Steps 1 to 4 are done; most of my recent work was step 5.")

# ---------------------------------------------------------------- 3 what we built + quality
s = prs.slides.add_slide(BLANK)
title(s, "The content is built: 7,282 checked Q&A items in 4 languages; Khmer needs a native review", "WHAT WE HAVE")
text(s, MARGIN, Inches(1.85), Inches(5.6), Inches(4.8), [
    ("94–96% of chunk translations pass every automatic check (numbers, units, negations, drug names, script)", {"bullet": True}),
    ("Fixes that made the difference: blocking other scripts while decoding (Thai letters in Lao 11/20 → 0), a term list "
     "per section, normalising digits and units", {"bullet": True}),
    ("Q&A bank: 9,995 generated → 7,729 after filters → 7,282 after cleaning", {"bullet": True}),
    ("Audit: Vietnamese good, Lao acceptable, Khmer weak (21% of chunks flagged as a major meaning error by the "
     "automatic check)", {"bullet": True}),
], size=17)
picture(s, "10_meaning_check.png", Inches(6.5), Inches(1.9), Inches(6.2), Inches(4.4))
footer(s, 3)
notes(s, "First, the content. We have the whole guideline in Khmer, Lao and Vietnamese, and about 95 percent of chunks "
         "pass every automatic check. The bank has 7,282 question-answer items in all four languages. The audit on the "
         "right is an automatic meaning check: a model reads the English and the translation side by side. Vietnamese "
         "is clean, Lao is acceptable, Khmer is clearly the weak language. These are automatic flags, so we do not yet "
         "know how many are real errors; that needs a Khmer speaker, which is one of my asks at the end.")

# ---------------------------------------------------------------- 4 the problem
s = prs.slides.add_slide(BLANK)
title(s, "The hard part of search: many stored questions look the same but have different answers", "THE PROBLEM")
cw = Inches(5.8)
box(s, MARGIN, Inches(1.9), cw, Inches(1.3), "What is the target urine output?",
    "Emergency assessment section → 0.5 mL/kg/h", size=18)
box(s, MARGIN, Inches(3.35), cw, Inches(1.3), "What is the target urine output?",
    "Haemorrhagic shock section → 50 mL/h", size=18)
text(s, MARGIN, Inches(4.85), cw, Inches(1.6), [
    ("A wrong match here is not 'irrelevant', it is a wrong number.", {"bold": True}),
    "Same pattern everywhere: very high vs intermediate risk, adult vs child, loading vs maintenance dose."], size=16)
text(s, Inches(7.0), Inches(1.9), Inches(5.7), Inches(4.8), [
    ("How we test honestly", {"bold": True, "color": ACCENT, "size": 19}),
    ("In-bank: one wording of each item is removed in every language and used as the query", {"bullet": True}),
    ("New: 20% of items removed entirely: in the guideline, not in the bank", {"bullet": True}),
    ("Out of scope: 57 real questions the guideline does not cover", {"bullet": True}),
    ("Tune on odd sections, report even sections", {"bullet": True}),
    ("An earlier test leaked (a translation of the query stayed in another language's bank): its +7–9 points for "
     "cross-language search were not real", {"bullet": True, "color": BAD}),
], size=16)
footer(s, 4)
notes(s, "Here is the problem that dominated the search work. Many stored questions look almost identical but have "
         "different answers, because they come from different sections. Target urine output is 0.5 mL per kg per hour "
         "in one section and 50 mL per hour in another. For a medical tool a wrong match is a wrong number, not just an "
         "irrelevant result. To measure progress honestly, the right side shows the test. One lesson: an earlier version "
         "of the test leaked; it held out the query only in its own language, so a translation of it stayed in the English "
         "bank. That made cross-language search look 7 to 9 points better; without the leak the gain was zero. All "
         "numbers from here on are from the leak-free test.")

# ---------------------------------------------------------------- 5 what improved search
s = prs.slides.add_slide(BLANK)
title(s, "Four changes took the right answer from ~70% to 84% at rank 1, and 92% within 3 suggestions", "WHAT WORKED")
picture(s, "15_search_steps.png", MARGIN, Inches(1.75), Inches(7.3), Inches(5.0))
text(s, Inches(8.2), Inches(1.85), Inches(4.6), Inches(5.0), [
    ("Cleaning the bank: +1.4 to +2.8", {"bullet": True}),
    ("Section first: +3 to +4", {"bullet": True}),
    ("Reranker reading question + answer: +5 to +8", {"bullet": True}),
    ("BGE-M3 fine-tuned on the bank: +3 to +5; nearly as good on sections it never saw", {"bullet": True}),
    ("Dropped: cross-language banks (no gain), int8 (changes 12% of results), fine-tuned model for the section "
     "step (finds the section of new questions less often: 93% → 85%)", {"bullet": True, "color": MUTED}),
], size=16)
footer(s, 5)
notes(s, "This is the main result. Each point adds one change. Cleaning the bank, so duplicates are merged and look-alike "
         "questions carry their qualifier, gave about 2 points. Choosing the section first, so siblings from other "
         "sections cannot compete, gave 3 to 4. A cross-encoder reranker, which reads the query together with each "
         "candidate question and answer, gave the biggest jump, 5 to 8. And fine-tuning BGE-M3 on our own bank gave 3 to "
         "5 more. Importantly, the fine-tuned model trained only on half of the sections does almost as well on the other "
         "half, so it learned to pay attention to qualifiers rather than memorising; that should carry over to the "
         "paediatric guidelines. The fine-tuned model was worse at finding the section of a question the bank does not "
         "hold, so we use the base model for the section and the fine-tuned one inside it. Final: 84% right at rank 1, "
         "92% within three suggestions, the same in all four languages.")

# ---------------------------------------------------------------- 6 why no direct answer
s = prs.slides.add_slide(BLANK)
title(s, "Decision: the phone never shows a single answer directly", "SAFETY")
picture(s, "17_direct_answers.png", MARGIN, Inches(1.7), Inches(7.6), Inches(3.6))
text(s, Inches(8.5), Inches(1.85), Inches(4.3), Inches(5.0), [
    ("We searched for a confidence threshold that keeps wrong direct answers ≤ 5%, even choosing it on the test data", {"bullet": True}),
    ("If every question were in the bank: ~half could be answered directly", {"bullet": True}),
    ("Once half the questions are new: none. A new question matches a sibling confidently, and the sibling's dose is wrong", {"bullet": True}),
], size=16)
text(s, MARGIN, Inches(5.45), Inches(7.6), Inches(1.4), [
    ("So the user always sees which question is answered before reading a dose or a threshold.", {"bold": True}),
    "We do not know the share of new questions in real use, so we choose the setting that is safe for any share."],
     size=16)
footer(s, 6)
notes(s, "This is the decision I want you to look at. The first design showed one answer directly when the match was "
         "confident. We looked for any threshold that keeps wrong direct answers at or below 5 percent, even cheating "
         "by choosing it on the test data. On the left, if all questions were in the bank, about half could be answered "
         "directly. On the right, as soon as half of the questions are new, no threshold gets there: a new question "
         "often matches a sibling with high confidence, and the sibling's answer is a different dose or a different risk "
         "group. We do not know how many real questions will be new. So the phone always shows the matched question "
         "first; a wrong match becomes visible instead of silent.")

# ---------------------------------------------------------------- 7 the flow + outcomes
s = prs.slides.add_slide(BLANK)
title(s, "The flow: 3 suggestions + \"None of these\"; a miss ends at the guideline page, not a wrong answer", "THE DESIGN")
fl = [("0  Out of scope?", "→ \"not in this guideline\""), ("1  Section", "auto if clear, else pick from 3"),
      ("2  3 suggestions", "answer shown only after a pick"), ("3  None of these", "→ section page, \"not in the bank\"")]
for i, (h_, b_) in enumerate(fl):
    box(s, MARGIN, Inches(1.85) + i * Inches(1.18), Inches(3.5), Inches(1.0), h_, b_, size=16)
picture(s, "19_final_flow.png", Inches(4.4), Inches(1.75), Inches(8.4), Inches(4.4))
text(s, Inches(4.4), Inches(6.2), Inches(8.4), Inches(0.7),
     ["In-bank: 90–93% find the right answer among 3. New questions: ~77% end on the right section page."], size=15,
     color=MUTED)
footer(s, 7)
notes(s, "This is the resulting flow. Step zero rejects questions outside the guideline. Step one picks the section, "
         "automatically when it is clear, otherwise the user picks from three titles. Step two shows the three best "
         "stored questions with different answers; the answer appears only after the user picks one. And 'None of these' "
         "always leads to the guideline's own section page. The chart shows where each kind of question ends: 92 percent "
         "of in-bank questions find the right answer in the list; new questions mostly end on the right section page, "
         "which is the correct behaviour since the bank has no answer for them. We chose three suggestions over two "
         "because the third adds about two points, and an adaptive rule saved almost nothing.")

# ---------------------------------------------------------------- 8 weakest part
s = prs.slides.add_slide(BLANK)
title(s, "Weakest part: recognising questions the guideline does not cover", "OPEN PROBLEM")
picture(s, "18_offtopic_gate.png", MARGIN, Inches(1.7), Inches(7.3), Inches(4.9))
text(s, Inches(8.2), Inches(1.85), Inches(4.6), Inches(5.0), [
    ("Base model's score caught almost no paediatric question (1%)", {"bullet": True}),
    ("Now: fine-tuned score OR a classifier trained on 2,255 synthetic out-of-scope questions: 40% paediatric, 70% "
     "off-topic rejected, 3% of in-guideline questions wrongly rejected", {"bullet": True}),
    ("Paediatric questions overlap with adult emergency care, so most still pass; Khmer is worst", {"bullet": True}),
    ("They then see 3 unrelated suggestions, never an answer. Only 57 real test questions: needs real data", {"bullet": True}),
], size=16)
footer(s, 8)
notes(s, "The weakest part is recognising questions this guideline does not cover. The base model rejected almost no "
         "paediatric question. Combining the fine-tuned model's score with a small classifier, trained on questions we "
         "generated to be outside the guideline, now rejects 40 percent of paediatric and 70 percent of off-topic "
         "questions, while wrongly rejecting only about 3 percent of real guideline questions. That is much better but "
         "not good. The safety net is the flow: a question that slips through gets suggestions and has to choose 'None "
         "of these'; it never gets an answer. We only have 57 real out-of-scope questions, so these numbers move by 2 to "
         "4 points per question.")

# ---------------------------------------------------------------- 9 next steps
s = prs.slides.add_slide(BLANK)
title(s, "Next steps, and where I need help", "NEXT")
box(s, MARGIN, Inches(1.85), Inches(5.9), Inches(3.6), "What I'll do next", "", size=19, anchor=MSO_ANCHOR.TOP)
text(s, MARGIN + Inches(0.2), Inches(2.5), Inches(5.5), Inches(3.9), [
    ("Phone bundle: base + fine-tuned BGE-M3, reranker, classifier; check size and speed on a phone", {"bullet": True}),
    ("More and more varied questions from a stronger model; stronger model for Khmer", {"bullet": True}),
    ("Extend to the Paediatrics guidelines: the expert questions become a real test set", {"bullet": True}),
], size=16)
box(s, Inches(6.85), Inches(1.85), Inches(5.9), Inches(3.6), "Asks", "", head_color=OK, size=19, anchor=MSO_ANCHOR.TOP)
text(s, Inches(7.05), Inches(2.5), Inches(5.5), Inches(3.9), [
    ("Real questions from health workers in each language, including ones the guideline does not cover: the "
     "single most useful thing for validating every number here", {"bullet": True}),
    ("A Khmer (and Lao) speaker for a few hours of review: flagged translations and the rewritten questions", {"bullet": True}),
    ("The Paediatrics guideline PDFs", {"bullet": True}),
    ("Agreement on the suggestion-only design", {"bullet": True}),
], size=16)
footer(s, 9)
notes(s, "To finish: on my side, the next step is the phone bundle, then more questions from a stronger model, and the "
         "paediatric guidelines. Where I need help: first and most important, real questions from health workers in "
         "each language, including ones this guideline does not cover; all our test questions are model-written. "
         "Second, a few hours of a Khmer speaker's time to review the flagged translations. Third, the paediatric PDFs. "
         "And I'd like your agreement on the suggestion-only design. Happy to go into any of the numbers; the full "
         "report with every decision is in out/offline/report.")

prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
