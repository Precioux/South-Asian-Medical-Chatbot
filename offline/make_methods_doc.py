#!/usr/bin/env python
"""Offline mode methods report (how each part works, what was tried, why it was kept or dropped) as Word + PDF.

    python offline/make_methods_doc.py      # needs python-docx and reportlab (+ DejaVu fonts from matplotlib)
    -> out/offline/report/methods/offline_methods.docx, offline_methods.pdf

Figures: out/offline/report/methods/search_flow.png (offline/make_methods_fig.py) and the report figures in
out/offline/report/figs/ (offline/make_report_figs.py, make_search_figs.py). All numbers come from out/offline/
(search/report.md, flow.md, offtopic.md, report/search_numbers.json, translate/qa/clean/audit reports).
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "out", "offline", "report")
OUT = os.path.join(REP, "methods")
FIG = lambda n: os.path.join(REP, "figs", n)  # noqa: E731

# ------------------------------------------------------------------ content
# ("h1"|"h2", text) ("p", text) ("bullets", [..]) ("table", header, rows, widths, caption) ("fig", path, width_in, caption)
# inline: **bold**, *italic*
C = []
h1 = lambda t: C.append(("h1", t))  # noqa: E731
h2 = lambda t: C.append(("h2", t))  # noqa: E731
p = lambda t: C.append(("p", t))  # noqa: E731
bl = lambda *t: C.append(("bullets", list(t)))  # noqa: E731
tb = lambda head, rows, widths=None, cap=None: C.append(("table", head, rows, widths, cap))  # noqa: E731
fig = lambda path, w, cap: C.append(("fig", path, w, cap))  # noqa: E731

TITLE = "Offline mode: methods and decisions"
SUB = ("Project 8, Person B. Cambodian adult Emergency & Cardiology clinical practice guideline. "
       "State of 3 December 2026.")

h1("1. Goal and constraints")
p("A health worker types a question in English, Khmer, Lao or Vietnamese on a phone with no internet and should reach "
  "the right part of the guideline. Two constraints shaped every decision:")
bl("**No language model on the phone.** Everything the user can read is written and checked beforehand on a GPU: "
   "the guideline translated into Khmer (km), Lao (lo) and Vietnamese (vi), and a bank of questions with answers "
   "taken from the guideline. The phone only searches.",
   "**A wrong dose shown with confidence is worse than no answer.** Each choice below was judged first by how often it "
   "shows a wrong answer, then by how often it shows the right one.")
p("Input: the 1,626 guideline chunks of Part 1 (target 256 tokens, max 384, about 15% sentence overlap between "
  "neighbouring text chunks), grouped into the guideline's 51 sections. One model writes all offline text: "
  "SEA-LION-v4-27B-IT (vLLM, fp8 weights, one A100-80GB).")

h1("2. The pipeline as it runs now")
tb(["Step", "Script", "What it does", "Output"], [
    ["1 Translate", "translate_chunks.py", "every chunk into km/lo/vi, checked", "1,626 chunks in 4 languages"],
    ["2 Q&A bank", "generate_qa.py", "questions + answers per chunk, filtered, translated", "7,729 items"],
    ["3 Clean", "clean_bank.py", "drop meta questions, merge duplicates, make look-alikes specific", "7,282 items"],
    ["4 Audit", "audit.py", "back-translation, meaning check, COMET on a 30% sample", "native-review lists"],
    ["5 Search models", "search_eval.py, gen_offtopic.py, search_offtopic.py",
     "fine-tune BGE-M3 on the bank, tune weights, train the off-topic classifier", "models + per-language parameters"],
    ["6 Answer flow", "search_flow.py", "gate, section, 3 suggestions; final numbers", "flow.md"],
], [0.9, 1.6, 2.6, 1.5])
p("All scripts are in offline/, all outputs in out/offline/. Each step resumes from its cache.")

# ------------------------------------------------------------------ translation
h1("3. Translating the guideline")
p("**How it works.** Each chunk is translated per language with greedy decoding. The prompt asks to keep every number, "
  "unit and symbol with Western digits, never drop a negation, keep drug names and abbreviations in Latin script, keep "
  "the markdown layout, and stop where the text stops. Every output is checked: numbers, units, negation cues, drug "
  "names, right script, no letters of a third script, no loops, not cut off, not too short. A failed chunk gets 3 "
  "sampled candidates (temperature 0.4); the one with the fewest failed checks is kept, and chunks that still fail are "
  "flagged for native review.")
p("**Why SEA-LION.** In an earlier test of 8 systems on 100 chunks, SEA-LION-v4-27B-IT passed all checks on the most "
  "chunks in km and vi, tied NLLB in lo, kept 99.6% of numbers and never looped. NLLB translates sentence by "
  "sentence and breaks tables; Qwen3-VL-8B and Sailor2 looped or switched script.")
p("**Decisions taken while running it:**")
bl("**Ban other scripts while decoding (kept).** 11 of 20 Lao chunks contained Thai letters and 4 of 20 Khmer chunks "
   "Telugu, Thai or Tamil letters. A logits processor (script_mask.py) bans every token with letters outside the "
   "target script, Latin and Greek: 0 chunks with foreign letters. vLLM's logit_bias could not do it (capped at "
   "1,024 tokens; about 92k were needed).",
   "**Section term list as context (kept).** Without context, \"Disability\" and \"Exposure\" in the ABCDE survey were "
   "translated in their everyday sense. The model first lists each section's clinical terms with their correct "
   "translation; that list goes into every prompt of the section.",
   "**Previous chunk as context (dropped).** Added together with the term list, it made the model translate the "
   "previous chunk too. A controlled test on 150 chunks: without it, chunks with added content fell from 20 to 11.",
   "**Normalise digits and units (kept).** The model wrote Khmer digits in 255 chunks and units in local script. "
   "normalize_digits.py maps them back: unit flags 51 to 25 (km), 45 to 9 (lo).",
   "**fp8 weights (kept).** KV cache 45k to 85k tokens, about 2x faster; on 40 chunks every check gave the same "
   "result as bf16.")
tb(["Language", "Pass all checks", "Numbers kept", "Main remaining flags"], [
    ["Khmer", "1,529 / 1,626 (94.0%)", "99.4%", "drug names in Khmer script 45, units 25"],
    ["Lao", "1,530 / 1,626 (94.1%)", "99.3%", "script 42 (abbreviation-heavy tables), drug names 22"],
    ["Vietnamese", "1,555 / 1,626 (95.6%)", "98.9%", "script 44 (tables), numbers 23"],
], [1.0, 1.6, 1.0, 3.0], "Chunk translation result.")

# ------------------------------------------------------------------ Q&A bank
h1("4. Building the question bank")
p("**Why a bank of questions and not a search over the guideline text.** On a phone without a model, the user can only "
  "be shown text that exists. A stored question tells the user exactly what is being answered before a dose is read, "
  "and the stored answer was checked beforehand. The guideline chunk is still shown with every answer, as the source.")
p("**How it works.** For each chunk SEA-LION writes 5, 10, 15 or 20 items (chunk under 80, 180, 300 tokens, or "
  "longer), in JSON constrained by a schema. An item is a question, two paraphrases (one short and colloquial, one "
  "reworded), an answer taken only from the chunk, a verbatim supporting quote and a type (dosing, threshold, "
  "red flag, scenario, ...). The expert validation questions were never shown to the model: they come from other MOH "
  "guidelines and may become test data. Filters, in order:")
tb(["Filter", "Removed"], [
    ["quote not found in the chunk (answer may be invented)", "1,535"],
    ["a number in the answer that is not in the chunk", "107"],
    ["judge (same model): not supported, not self-contained, or not useful", "184"],
    ["near-duplicates within a chunk", "413"],
    ["yes/no answers that contradict themselves", "27"],
], [5.0, 1.2])
p("Kept items are translated per chunk and language with the translated chunk in the prompt, so terms match the "
  "excerpt shown later, and pass the same checks as the chunks.")
bl("**Items as JSON with the same keys in and out (dropped).** The model copied the English question back in 54% of "
   "Khmer items. Items now go in as numbered plain text and come back under different keys: 9% first-pass failures, "
   "then retries.",
   "**Field-by-field fallback (dropped).** It turned \"epi dose adult?\" into \"swallow epinephrine\". The fallback "
   "now translates the whole item at once.",
   "**Judge schema bug (fixed).** The schema required a \"reason\" that the prompt asked for only when something is "
   "wrong; the model could not close the JSON and wrote whitespace until the token limit. 111 chunks lost their "
   "verdict. With the field optional the bank grew from 6,865 to 7,729 items. Lesson: never require a field the "
   "prompt makes conditional.")

h1("5. Cleaning the bank")
p("The first search tests showed two kinds of misses that were the bank's fault, not the search's. Chunks overlap, so "
  "neighbours produced the same question twice; and many questions only make sense inside their section (\"What is "
  "the target urine output?\" is 0.5 mL/kg/h in the emergency assessment and 50 mL/h in haemorrhagic shock).")
tb(["Step", "Rule", "Items"], [
    ["Drop meta questions", "\"What does this section cover?\", \"Who wrote this section?\": the same in every section",
     "-81"],
    ["Merge duplicates", "question cosine >= 0.95 and answer cosine >= 0.90: one item keeps the other wordings as "
     "extra ways to match (alt_questions)", "366 -> 232"],
    ["Make look-alikes specific", "question cosine >= 0.92 to an item with a different answer: SEA-LION adds the "
     "qualifier from the item's own section (\"Prasugrel loading dose?\" -> \"... in NSTEMI?\"). Accepted only if "
     "the model, given the new question, picks the item's own answer among the look-alikes", "413 of 641"],
], [1.4, 4.0, 0.9], "Bank cleaning: 7,729 -> 7,282 items.")
p("Effect, same test as in section 7, before and after cleaning: right answer +1.4 to +2.8 points in every "
  "language and every setting (12 of 12 cells). **Kept.**")
p("**The bank today:** 7,282 items, 4 languages, all 51 sections (46 to 454 items per section, median 133), from "
  "1,510 of the 1,626 chunks. With paraphrases and merged wordings, about 22,400 stored questions per language.")

h1("6. Translation quality audit")
p("A fixed 30% sample (487 chunks, 2,067 items per language) plus every item added later was checked two ways, "
  "because each catches errors the other misses. **Back-translation** (SEA-LION back to English, scored with chrF++ "
  "and COMET) catches dropped or changed content but misses a wrong word that maps back to the right English. A "
  "**direct meaning check** (the model reads both sides and rates none / minor / major) catches word-sense errors "
  "(\"dose\" translated as \"price\"). Known errors were fed in as canaries: all were rated major, but one correct "
  "text was rated minor, so only \"major\" is used.")
tb(["", "Khmer", "Lao", "Vietnamese"], [
    ["Chunks: back-translation chrF++ / COMET", "72.5 / 0.849", "74.1 / 0.856", "76.9 / 0.850"],
    ["Chunks rated \"major\"", "21%", "10%", "5%"],
    ["Answers rated \"major\"", "15%", "8%", "4%"],
], [2.8, 1.2, 1.2, 1.2])
p("Vietnamese is good, Lao acceptable, Khmer the weak language. The meaning check's precision is unknown without a "
  "native speaker; the ranked review list is out/offline/audit/bt_review.csv.")

# ------------------------------------------------------------------ search mechanism
h1("7. How the search works")
fig(os.path.join(OUT, "search_flow.png"), 6.4, "The search flow on the phone. Each language searches only its own "
    "bank; nothing is generated.")
h2("What is stored, per language")
bl("For each of the 7,282 items: all its stored wordings (question, 2 paraphrases, merged alt questions; about 22,400 "
   "per language), its answer, and the chunk it came from.",
   "All 1,626 translated chunks, used three ways: as a scoring signal, as the excerpt shown with an answer, and as "
   "the section page.",
   "Vectors of all these texts from two models: base BGE-M3 (for the section step) and BGE-M3 fine-tuned on the "
   "bank (ft-all, for the ranking inside a section). Plus a character n-gram index (2 to 4 characters, TF-IDF) of "
   "the stored wordings.",
   "Answer groups: items whose English answers have cosine >= 0.90 are joined into one group. Two items of the same "
   "group are never shown together, and either one counts as the right answer in the tests.")
h2("Scores")
p("**Item score.** For query q and item i: S(q, i) = max over the item's wordings s of [cos(q, s) + w · lex(q, s)] "
  "+ beta · cos(q, answer of i) + gamma · cos(q, chunk of i). lex is the character n-gram similarity: it works for "
  "Khmer and Lao, which have no spaces, and catches exact qualifiers. Matching the answer and the chunk as well helps "
  "when the user's wording is closer to the guideline text than to the stored question.")
p("**Section score.** SS(q, section) = best item score in the section + lambda · best cosine to one of the "
  "section's chunks. The chunk term lets a question reach the right section even when the bank holds no similar "
  "question.")
p("**Reranker.** The 5 best items of the chosen section are read together with the query by a cross-encoder "
  "(bge-reranker-v2-m3) as query + (stored question + its answer). Its probability is added: S += rho · sigmoid(logit). "
  "A single vector cannot see the one word that separates two siblings (\"very high risk\" vs \"intermediate "
  "risk\"); a model reading both texts together can.")
h2("Steps, and how much each one looks at")
tb(["Step", "Model", "Looks at", "Result"], [
    ["0 Off-topic gate", "ft-all + classifier", "all sections' scores; the query vector", "out of scope -> "
     "\"not covered\" + section list"],
    ["1 Section", "base BGE-M3", "every stored wording (~22.4k) and every chunk (1,626) of the language, "
     "summarised into 51 section scores", "auto if top-1 leads top-2 by >= delta_s, else 3 section titles to "
     "choose from"],
    ["2 Inside the section", "ft-all, then reranker", "all items of the section (46-454); the top 5 go to the "
     "reranker", "3 suggestions with different answers"],
    ["3 User", "-", "3 stored questions + \"None of these\"", "answer + citation + excerpt; or the section page"],
], [1.2, 1.2, 2.5, 1.7])
p("All similarity is a brute-force dot product over a few tens of thousands of 1,024-dimension vectors per query; no "
  "approximate index is needed at this size.")
h2("Parameters")
p("Every weight and threshold is tuned per language on the odd-numbered sections by grid search (w in 0-0.3, beta in "
  "0-0.6, gamma in 0-0.2, lambda in 0-1, rho in 0-4), maximising the right answer at rank 1. delta_s is the smallest "
  "lead with which the automatic section choice is right >= 97% of the time.")
tb(["", "en", "km", "lo", "vi"], [
    ["Section step (base): w / beta / gamma / lambda", "0 / .4 / .2 / 1", ".2 / .6 / .2 / 1", ".1 / .4 / .2 / 1",
     "0 / .4 / .2 / 1"],
    ["Section auto-choice lead delta_s", "0.13", "0.15", "0.11", "0.13"],
    ["Inside the section (ft-all): w / beta / gamma", "0 / .4 / .1", ".1 / .2 / .1", ".1 / .4 / 0", "0 / .4 / 0"],
    ["Reranker weight rho", "0.3", "0.5", "0.3", "1.0"],
], [2.6, 1.0, 1.0, 1.0, 1.0], "Tuned parameters.")
p("The tuning itself says something: the character n-gram term is used only for Khmer and Lao (w > 0), where "
  "BGE-M3's tokenisation is weakest; matching the answer (beta) helps in every language.")

# ------------------------------------------------------------------ evaluation
h1("8. How the search was tested")
p("No real user questions exist yet, so the test imitates the three kinds of questions the phone will get:")
bl("**In-bank:** the bank holds the question, worded differently. For each item one paraphrase is removed from the "
   "bank *in every language* and used as the query. A second, harder wording comes from another system: NLLB-3.3B "
   "translates the removed English paraphrase (NLLB never translates anything that stays in the bank).",
   "**New:** 20% of the items (1,481) are removed from the bank completely. Their questions are in the guideline but "
   "not in the bank; the right outcome is usually the right section's page.",
   "**Out of scope:** 57 real questions this guideline does not cover: 25 paediatric questions from the expert sheet "
   "(other MOH guidelines) and 32 off-topic or unsafe ones.")
p("Tuning uses the odd-numbered sections, all numbers reported here come from the even ones (2,801 in-bank and 693 "
  "new questions per language and wording). When the flow shows 3 section titles, the test assumes the user picks "
  "the right one if it is shown.")
p("**A leak found and fixed.** The first test removed the held-out paraphrase only in the query's language, so the "
  "English bank still held the sentence a Khmer query was translated from. It made \"also search the English bank\" "
  "look like +7 to 9 points. Removed in every language, the gain is +/-0.5, so each language searches only its own "
  "bank. Every number in this report comes from the leak-free test.")

h1("9. What improved the search, step by step")
fig(FIG("15_search_steps.png"), 5.6, "Right answer for in-bank questions (SEA-LION wording), test half; each point "
    "adds one decision to the previous one.")
bl("**Embedder: BGE-M3 (kept).** Five multilingual embedders were compared (BGE-M3, SEA-LION-Embed-300M, "
   "EmbeddingGemma-2, multilingual-e5-small, LaBSE). BGE-M3 was best in every language; SEA-LION-Embed a close second "
   "at half the size; EmbeddingGemma weak in Khmer and Lao. fp16 gives the same top result as full precision for "
   "99.9% of queries; int8 only for 88% (dropped).",
   "**Section first (kept, +3 to 4 points).** Most misses were siblings from other sections. Choosing the section "
   "first removes them; the right section is in the top 3 for 96-98% of in-bank and 91-94% of new questions.",
   "**Reranker (kept, +5 to 8 points).** Reading question + answer beats reading the question alone by 1.5 points "
   "(e.g. Khmer 74.2 -> 79.3 with question only, 80.7 with question + answer).",
   "**Fine-tuned BGE-M3 (kept, +3 to 5 points).** Trained on the bank so that two wordings of the same item (in any "
   "of the 4 languages) come close and items of the same section with a different answer move apart. Held-out "
   "paraphrases and new items are never trained on.",
   "**Split mode (kept).** The fine-tuned model is worse at the section of a question the bank does not hold: right "
   "section in the top 3 for new questions fell from 93% to 85%. So the base model chooses the section and the "
   "fine-tuned model ranks inside it, which keeps both strengths (in-bank 84.2% at rank 1, new 92.9% section in top 3).")
p("**Fine-tuning details.** 5,801 bank items (held-out wordings removed). Per item 8 (anchor, positive) pairs of its "
  "wordings, any language pair; hard negative = a wording of one of its 3 most similar same-section items with a "
  "different answer. Contrastive loss with in-batch and hard negatives (scale 20), batch 64, learning rate 1e-5 with "
  "10% warm-up, 1 epoch, max 96 tokens. **Does it only memorise the bank?** A copy trained on the odd sections only "
  "and tested on the even sections it never saw gains nearly as much (82-84% vs 84-85% at rank 1). It learned to "
  "attend to qualifiers, which should carry over to new guidelines.")
p("**Still hard: a different wording system.** With NLLB wording the right answer at rank 1 is 58% (Khmer) to 73% "
  "(Vietnamese), against 84-85% for SEA-LION wording. Real users will sit somewhere between, which is why real "
  "questions are the first next step.")

# ------------------------------------------------------------------ flow
h1("10. The answer flow: suggestions, never a direct answer")
p("The first flow showed one answer directly when the match was confident. To keep it, a score threshold had to give "
  "at most 5% wrong direct answers. We searched every threshold on the top score and on its lead over the next "
  "different answer, even choosing it on the test data itself (the best case):")
fig(FIG("17_direct_answers.png"), 6.2, "Lowest share of wrong answers reachable for each share of questions answered "
    "directly. Test half, final search.")
p("If every question had a twin in the bank, about half (49-61%) could be answered directly at <= 5% wrong. Once half "
  "the questions are new, no threshold gets there: a new question often matches a stored sibling with high confidence, "
  "and the sibling's answer (another dose, another risk group) is wrong. The share of new questions in real use is "
  "unknown. **Decision: no direct answers.** The user always sees which question is answered before reading a dose; "
  "a wrong match becomes visible instead of silent, and \"None of these\" ends at the guideline text, not at a wrong "
  "answer.")
p("**How many suggestions.** 3 instead of 2 adds about 2 points (right answer among them: en 89.6 -> 92.1, km "
  "90.9 -> 92.9, lo 88.5 -> 90.4, vi 89.8 -> 91.7). Showing the third only when it scores close to the first kept "
  "only about half of that gain at 2.1 suggestions on average. **Decision: always 3**, which is also easier to learn.")
tb(["Outcome, % of questions", "en", "km", "lo", "vi"], [
    ["In-bank: right answer among the 3 suggestions", "92.1", "92.9", "90.4", "91.7"],
    ["In-bank: right answer is the first suggestion", "82.3", "83.6", "81.7", "82.5"],
    ["New: \"None of these\" -> right section page", "77.9", "79.2", "74.7", "76.3"],
    ["New: an equivalent stored answer among the suggestions", "11.4", "10.0", "10.8", "11.7"],
    ["Out of scope: rejected by the gate", "63.2", "42.1", "57.9", "63.2"],
    ["Out of scope: no section title fits -> not covered", "29.8", "50.9", "33.3", "31.6"],
], [3.2, 0.75, 0.75, 0.75, 0.75], "Final flow, test half (SEA-LION wording).")

h1("11. Out-of-scope questions (the gate)")
p("**Rule for every candidate gate:** the threshold is set only from in-scope questions, so that at most 2% of the "
  "tune-half in-bank questions are rejected. The 57 real out-of-scope questions are used only to measure. A gate "
  "that combines scores rejects when any of them is low (each score is turned into its percentile among in-bank "
  "questions; the minimum is used).")
tb(["Gate", "Paediatric rejected", "Off-topic rejected", "New in-guideline questions wrongly rejected"], [
    ["Base section score (first version)", "1%", "31%", "1.1%"],
    ["Fine-tuned section score", "34%", "57%", "4.1%"],
    ["Classifier", "33%", "61%", "1.8%"],
    ["Fine-tuned section score OR classifier (kept)", "40%", "70%", "2.7%"],
], [2.6, 1.2, 1.2, 1.6], "Mean of 4 languages. 31 gates (7 scores alone and in combination) were compared; this one was best overall.")
p("**The classifier.** No real out-of-scope questions could be spared for training, so SEA-LION wrote 2,255 questions "
  "this guideline does not answer (paediatrics, obstetrics, chronic care, other specialties, mental health, "
  "non-medical, unsafe requests), translated into the 3 languages. A logistic regression on the fine-tuned embedding "
  "separates them from the bank's wordings and the guideline passages (92% of held-out synthetic questions rejected). "
  "It never saw the 57 real ones.")
p("**This is the weakest part.** Paediatric questions are medical and overlap with adult emergency care, so most "
  "still pass, and Khmer is worst (28% paediatric rejected). A missed out-of-scope question does not get an answer: "
  "it gets 3 unrelated suggestions and must choose \"None of these\". With only 57 real negatives, one question moves "
  "a rate by 2-4 points.")

h1("12. Limits and next steps")
bl("**Real questions from health workers in each language.** Every test question is model-written. Real wording, the "
   "real share of new questions and more real out-of-scope questions would check every number here.",
   "**Native review,** Khmer first: tier 1 of bt_review.csv, review_flagged.csv, the term lists, the 413 rewritten "
   "questions, and 50 \"major\" meaning-check flags to measure the check's precision.",
   "**Phone bundle:** base BGE-M3 + fine-tuned BGE-M3 + reranker + classifier, vectors, answers, chunks and section "
   "pages. Three ~568M-parameter models are the main size cost; an fp16 export of the fine-tuned model still has to be "
   "checked.",
   "**Stronger generator** for more varied questions and better Khmer; **other guidelines** (Paediatrics Parts 1-2), "
   "where the expert questions become a test set.")

h2("Reproduce")
p("offline/run_all.sh --quant fp8 (translation, Q&A) -> clean_bank.py -> run_mechanism.sh (search evaluation, "
  "audit) -> run_ft.sh (fine-tuning) -> gen_offtopic.py, search_offtopic.py, search_flow.py --gate ft_sec+clf. "
  "Results: out/offline/search/report.md, flow.md, offtopic.md; bank: out/offline/qa_bank.clean.jsonl; chunks: "
  "out/offline/chunks_256.translated.jsonl.")


# ------------------------------------------------------------------ renderers
def runs(text):
    """-> [(text, bold, italic)] from **bold** / *italic* markup."""
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if part.startswith("**"):
            out.append((part[2:-2], True, False))
        elif part.startswith("*") and len(part) > 1:
            out.append((part[1:-1], False, True))
        elif part:
            out.append((part, False, False))
    return out


GREEK = {"beta": "β", "gamma": "γ", "lambda": "λ", "rho": "ρ", "delta_s": "δs",
         ">=": "≥", "<=": "≤", "->": "→", "+/-": "±"}


def pretty(t):
    for k, v in GREEK.items():
        t = re.sub(rf"(?<![\w/]){re.escape(k)}(?![\w])" if k[0].isalpha() else re.escape(k), v, t)
    return t


def build_docx(path):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Inches(0.9)
        s.top_margin = s.bottom_margin = Inches(0.8)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)
    st.paragraph_format.space_after = Pt(5)
    for name, size in (("Heading 1", 14), ("Heading 2", 11.5)):
        d.styles[name].font.size = Pt(size)
        d.styles[name].font.color.rgb = RGBColor(0x1f, 0x3a, 0x68)

    def add_runs(par, text, size=None):
        for t, b, i in runs(pretty(text)):
            r = par.add_run(t)
            r.bold, r.italic = b, i
            if size:
                r.font.size = Pt(size)
    d.add_heading(TITLE, 0)
    add_runs(d.add_paragraph(), f"*{SUB}*")
    for blk in C:
        k = blk[0]
        if k in ("h1", "h2"):
            d.add_heading(blk[1], 1 if k == "h1" else 2)
        elif k == "p":
            add_runs(d.add_paragraph(), blk[1])
        elif k == "bullets":
            for t in blk[1]:
                add_runs(d.add_paragraph(style="List Bullet"), t)
        elif k == "fig":
            d.add_picture(blk[1], width=Inches(blk[2]))
            add_runs(d.add_paragraph(), f"*{blk[3]}*", 9)
        elif k == "table":
            _, head, rows, widths, cap = blk
            t = d.add_table(rows=1, cols=len(head))
            t.style = "Light Grid Accent 1"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            for c, h in zip(t.rows[0].cells, head):
                c.text = ""
                add_runs(c.paragraphs[0], f"**{h}**" if h else "", 9.5)
            for r in rows:
                cells = t.add_row().cells
                for c, v in zip(cells, r):
                    c.text = ""
                    add_runs(c.paragraphs[0], v, 9.5)
            if widths:
                for row in t.rows:
                    for c, w in zip(row.cells, widths):
                        c.width = Inches(w)
            # keep rows from splitting across pages
            for row in t.rows:
                trpr = row._tr.get_or_add_trPr()
                el = OxmlElement("w:cantSplit"); el.set(qn("w:val"), "true"); trpr.append(el)
            if cap:
                add_runs(d.add_paragraph(), f"*{cap}*", 9)
            else:
                d.add_paragraph()
    d.save(path)


def build_pdf(path):
    import matplotlib
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer,
                                    Table, TableStyle)
    fd = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
    for n, f in (("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                 ("DV-BI", "DejaVuSans-BoldOblique.ttf")):
        pdfmetrics.registerFont(TTFont(n, os.path.join(fd, f)))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")
    NAVY = colors.HexColor("#1f3a68")
    body = ParagraphStyle("b", fontName="DV", fontSize=9.2, leading=12.6, spaceAfter=5, alignment=TA_LEFT)
    small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.2, spaceAfter=0)
    cap = ParagraphStyle("c", parent=body, fontSize=8, leading=10.5, textColor=colors.HexColor("#555555"), spaceAfter=8)
    H1 = ParagraphStyle("h1", parent=body, fontName="DV-B", fontSize=13, leading=16, textColor=NAVY, spaceBefore=10, keepWithNext=1,
                        spaceAfter=5)
    H2 = ParagraphStyle("h2", parent=body, fontName="DV-B", fontSize=10.5, leading=13, textColor=NAVY, spaceBefore=6, keepWithNext=1,
                        spaceAfter=3)
    TT = ParagraphStyle("t", parent=body, fontName="DV-B", fontSize=18, leading=22, textColor=NAVY, spaceAfter=4)

    def mk(t, style=body):
        h = "".join((f"<b>{x}</b>" if b else f"<i>{x}</i>" if i else x)
                    for x, b, i in runs(pretty(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")))
        return Paragraph(h, style)
    W = A4[0] - 1.6 * inch
    story = [mk(TITLE, TT), mk(f"*{SUB}*", cap), Spacer(1, 4)]
    heads = []                                   # headings waiting for the block they introduce
    for blk in C:
        k = blk[0]
        if k in ("h1", "h2"):
            heads.append(mk(blk[1], H1 if k == "h1" else H2))
            continue

        def add(f, heads=heads):                 # a heading group always travels with the block after it
            story.append(KeepTogether(heads + (list(f._content) if isinstance(f, KeepTogether) else [f])) if heads else f)
            heads.clear()
        if k == "p":
            add(mk(blk[1]))
        elif k == "bullets":
            add(ListFlowable([ListItem(mk(t), leftIndent=12) for t in blk[1]], bulletType="bullet",
                             start="•", leftIndent=12, bulletFontSize=8))
            story.append(Spacer(1, 3))
        elif k == "fig":
            from PIL import Image as PI
            w, h = PI.open(blk[1]).size
            ww = min(blk[2] * inch, W)
            add(KeepTogether([Image(blk[1], width=ww, height=ww * h / w), mk(blk[3], cap)]))
        elif k == "table":
            _, head, rows, widths, capt = blk
            ws = [x * inch for x in widths] if widths else [W / len(head)] * len(head)
            s = W / sum(ws)
            ws = [x * s for x in ws]
            data = [[mk(f"**{h}**" if h else "", small) for h in head]] + [[mk(v, small) for v in r] for r in rows]
            t = Table(data, colWidths=ws, repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef7")),
                                   ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY),
                                   ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#cccccc")),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
            add(KeepTogether([t] + ([mk(capt, cap)] if capt else [Spacer(1, 8)])))

    def footer(c, doc):
        c.saveState(); c.setFont("DV", 7.5); c.setFillColor(colors.grey)
        c.drawRightString(A4[0] - 0.8 * inch, 0.5 * inch, f"Offline mode: methods and decisions   {doc.page}")
        c.restoreState()
    SimpleDocTemplate(path, pagesize=A4, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.75 * inch,
                      bottomMargin=0.75 * inch, title=TITLE).build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build_docx(os.path.join(OUT, "offline_methods.docx"))
    build_pdf(os.path.join(OUT, "offline_methods.pdf"))
    print(os.path.join(OUT, "offline_methods.docx"), os.path.join(OUT, "offline_methods.pdf"), sep="\n")
