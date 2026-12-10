#!/usr/bin/env python
"""Offline mode, phase-2 rebuild: methods, experiments and results as Word (step by step, with the reason for every
choice). Layout and renderer as offline/make_methods_doc.py (first corpus, out/offline_v1/report/methods/).

    <env with python-docx> offline/make_methods_doc_v2.py   -> out/offline/report/methods/offline_methods_v2.docx

Figure: out/offline/report/methods/search_flow_v2.png (offline/make_methods_fig_v2.py). Numbers come from
out/offline/ (translate/report.md, translate/repair_stats.json, qa/report.md, clean/report.md, audit/report.md,
checker_test/report.md, search/report.md, search/section_experiments.<lang>.json, search/offtopic.md, search/flow.md,
validation/report.md, validation/combined.md / combined_summary.json) and out/offline/REBUILD_REPORT.md.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_methods_doc as M  # noqa: E402  (renderer + content helpers; its content list is replaced below)

ROOT = M.ROOT
OUT = os.path.join(ROOT, "out", "offline", "report", "methods")
VAL = os.path.join(ROOT, "out", "offline", "validation")
SRCH = os.path.join(ROOT, "out", "offline", "search")

M.C.clear()
h1, h2, p, bl, tb, fig = M.h1, M.h2, M.p, M.bl, M.tb, M.fig
M.TITLE = "Offline mode (phase 2): methods, experiments and results"
M.SUB = ("Project 8, Person B. Cambodian adult Emergency & Cardiology clinical practice guideline, Part 1, chunks v10. "
         "Rebuilt from scratch on 10 December 2026. No clinician has reviewed the content yet.")

# ------------------------------------------------------------------ 0
h1("Summary")
bl("**Rebuilt from scratch on the phase-2 chunks:** 1,022 chunks translated into Khmer, Lao and Vietnamese "
   "(94.8 / 96.7 / 97.1% pass every rule check) and a new bank of **5,445 questions with answers** in 4 languages.",
   "**Expert validation (20 expert questions, test only):** with the final search the right answer, or for questions "
   "the bank does not hold the right section, is reached for **20/20 original English and 18/20 expert Khmer "
   "questions**, and for 88% (196) of all 224 queries including rewordings and translations (v1: 18/20, 18/20, "
   "83%).",
   "**Main search change:** most failures were wrong sections, so the section step is now tuned for its own job "
   "(right section among 3) instead of the final answer. This costs nothing on the phone. A reranker reading the "
   "guideline chunks added 1 more expert query of 224 but made a query about 13x slower (12.2 s vs 0.9 s on 4 CPU "
   "threads), so it was dropped. Section titles were also tested and did not help.",
   "**New safety checks** for comparators (≥ vs >) and number order, chosen by a mutation test of the checkers.",
   "**Open:** no clinician review yet; Khmer translation is the weakest; dropped negations are caught only 24-63% "
   "of the time; Lao and Vietnamese lack human-written test questions; the out-of-scope gate is weak.")

# ------------------------------------------------------------------ 1
h1("1. Goal and constraints")
p("A health worker types a question in English, Khmer (km), Lao (lo) or Vietnamese (vi) on a phone with no internet "
  "and should reach the right part of the guideline. Two constraints drive every decision:")
bl("**No language model on the phone.** Everything a user can read (translated guideline, questions, answers) is "
   "written and checked beforehand on a GPU. The phone only searches with small embedding and reranking models.",
   "**A wrong dose shown with confidence is worse than no answer.** The phone never shows a single direct answer. It "
   "shows 3 stored questions, and the answer appears only after the health worker picks one.")
p("**Why a rebuild.** Part 1 was re-chunked (chunks v10, phase 2). The new chunks have new IDs, corrected text, and "
  "several numeric thresholds fixed (e.g. \"≥ 140\" had been turned into \"more than 140\" in generated Q&A). Rather "
  "than patch and remap the first version (v1), the whole offline bank was regenerated. Every choice that worked in "
  "v1 (models, prompts, checks, search design) was reused, and each new choice is stated below with its evidence.")
p("One model writes all offline text: **SEA-LION-v4-27B-IT** (vLLM 0.34, fp8 weights, one A100-80GB). It was the "
  "best English-to-km/lo/vi system in an earlier 8-system benchmark. Search uses **BGE-M3** (embeddings) and "
  "**bge-reranker-v2-m3** (cross-encoder).")

# ------------------------------------------------------------------ 2
h1("2. Pipeline")
tb(["Step", "Script (offline/)", "What it does", "Result"], [
    ["1 Input", "adapt_phase2_chunks.py", "phase-2 chunks to the offline schema", "1,022 chunks, 51 sections"],
    ["2 Translate", "translate_chunks.py, repair_translations.py", "chunks into km/lo/vi, rule checks, repair",
     "94.8 / 96.7 / 97.1% pass"],
    ["3 Q&A bank", "generate_qa.py", "questions + answers per chunk, filtered, translated", "5,752 items"],
    ["4 Clean", "clean_bank.py", "drop meta questions, merge duplicates, make look-alikes specific", "5,445 items"],
    ["5 Audit", "audit.py, test_checkers.py", "translation quality sample; test of the checkers themselves",
     "review lists"],
    ["6 Search", "search_eval.py, section_experiments.py, title_experiments.py", "fine-tune BGE-M3, tune weights, section step",
     "models + parameters"],
    ["7 Gate + flow", "gen_offtopic.py, search_offtopic.py, search_flow.py", "out-of-scope gate, final flow",
     "flow.md"],
    ["8 Expert test", "reword_expert.py, translate_expert.py, validate_expert.py, judge_expert.py, grade_combined.py",
     "20 expert questions, test only", "validation/report.md"],
], [0.85, 2.0, 2.4, 1.35])
p("Outputs are in out/offline/ (v1 in out/offline_v1/). Each step resumes from its cache. A running log of the "
  "rebuild with every failure and fix is out/offline/REBUILD_REPORT.md.")

# ------------------------------------------------------------------ 3
h1("3. Input: the phase-2 chunks")
p("Source: phase2/out/handoff_part2/chunks_v10_256.jsonl, 1,215 chunks of about 256 BGE-M3 tokens. Kept: **1,022** "
  "(769 text, 253 tables) in all 51 sections. Dropped: 177 figure chunks and 6 \"show image only\" chunks (no text to "
  "translate or ask about; figures need a separate path) and 10 front-matter chunks with no section. Each chunk keeps "
  "its citation with the **printed** page number, and errata flags pass through as metadata.")

# ------------------------------------------------------------------ 4
h1("4. Translating the guideline")
p("**Kept from v1.** Greedy decoding per chunk and language, with the section name and a per-section term list "
  "(English term, its clinical translation) in the prompt. Without it, \"Disability\" and \"Exposure\" in ABCDE came out "
  "in their everyday sense. A logits processor bans every token with letters outside the target script, Latin and "
  "Greek; without it 11 of 20 Lao chunks contained Thai letters. Digits and units are normalised back to Western "
  "form. Every output passes rule checks: numbers, units, negation cues, drug names, script, no third script, no "
  "loop, not cut off, not too short, no added content. A failing chunk gets sampled retries.")
p("**New in phase 2: two more rule checks, chosen by a mutation test.** We injected errors into correct "
  "translations and measured what the checks caught. They missed swapped numbers (3%) and flipped comparators "
  "(0%), the exact error behind the wrong thresholds. Added:")
bl("**Comparators:** counts of ≥ ≤ < > in the English and the translation must match. Catches 76-100% of flipped "
   "comparators. It found a real error: Vietnamese \"MACE ≥ 1%\" written as \"below 1%\".",
   "**Number order:** the order of numbers must be kept (longest common subsequence). Catches 98% of swaps.",
   "**Rejected:** a negation count check (catches 10%) and a line count check (5.5% false alarms on correct text).")
tb(["Stage", "Khmer", "Lao", "Vietnamese"], [
    ["First pass (v1 checks)", "90.9%", "94.0%", "96.8%"],
    ["First pass with the 2 new checks", "86.1%", "91.1%", "94.5%"],
    ["After redo with sampling", "87.5%", "92.2%", "95.1%"],
    ["After review of flagged chunks (98 verdicts)", "88.6%", "94.7%", "97.1%"],
    ["After SEA-LION targeted repair (final)", "**94.8%**", "**96.7%**", "**97.1%**"],
    ["v1 corpus, for reference (weaker checks)", "94.0%", "94.1%", "95.6%"],
], [3.0, 1.1, 1.1, 1.1], "Chunks passing every rule check (1,022 per language).")
p("**Targeted repair.** Each flagged chunk was sent back to SEA-LION with its specific problems listed (e.g. "
  "\"number 140 missing\", \"comparator ≥ lost\"): 1 greedy and 4 sampled attempts. A repair is accepted only if it "
  "passes every check and stays at least 80% similar to the old text, so it fixes the error without rewriting. "
  "Accepted: km 63 of 97, lo 20 of 44, vi 0 of 11. Review by Claude agents (98 verdicts) was stopped for cost and "
  "replaced by this repair. Still flagged for native review: km 53, lo 34, vi 30 chunks.")

# ------------------------------------------------------------------ 5
h1("5. Building the question bank")
p("**Why a bank of questions.** Without a model on the phone the user can only be shown text that exists. A stored "
  "question shows exactly what is being answered before a dose is read, and its answer was checked beforehand.")
p("**Method (from v1).** For each chunk SEA-LION writes 5-20 items in schema-constrained JSON: question, 2 "
  "paraphrases, an answer taken only from the chunk, a verbatim supporting quote and a type. Items are filtered, "
  "judged and translated with the translated chunk in the prompt, so terms match the excerpt shown later.")
p("**Prompt changes in phase 2:**")
bl("**Question forms like the experts'.** The 20 expert validation questions were read **for their form only** "
   "(target or threshold for a patient group, a drug regimen, the N criteria of a score, which test when, how "
   "soon). The prompt lists these forms with neutral examples, never their content. The expert questions are never "
   "in any prompt, training or tuning.",
   "**Complete answers.** An answer must contain every component: the whole regimen with dose, timing and "
   "exceptions; all criteria of a score.",
   "**Comparator wording.** \"≥ 140\" must be \"140 or more\" / \"at least 140\", never \"more than 140\" (the error "
   "found in phase 1). The judge now answers \"no\" for a changed comparator, \"and\" turned into \"or\", a number "
   "attached to the wrong item, or a dropped \"not\".")
tb(["Filter", "Removed"], [
    ["supporting quote not found in the chunk (answer may be invented)", "915"],
    ["a number in the answer that is not in the chunk", "97"],
    ["judge (same model): not supported, not self-contained, or not useful", "119"],
    ["near-duplicates within a chunk", "703"],
    ["yes/no answers that contradict themselves", "4"],
], [5.0, 1.2], "7,590 generated items, 5,752 kept (5.6 per chunk; v1: 4.8).")
p("**Cleaning (as v1).** 16 meta questions dropped (\"What does this section cover?\"). 291 same-question "
  "same-answer items merged into 246 (the extra wordings stay as ways to match). 367 look-alikes (question cosine "
  "≥ 0.92, different answer) were sent for rewriting with their qualifier, and 161 rewrites were accepted. A rewrite "
  "is accepted only if SEA-LION, given the new question, picks the item's own answer among the look-alikes. "
  "**Final bank: 5,445 items** in all 4 languages (one Lao item missing), 985 of 1,022 chunks, 39-354 items per "
  "section (median 101), about 17,000 stored wordings per language.")

# ------------------------------------------------------------------ 6
h1("6. Checking quality, and checking the checkers")
p("**Audit (30% sample).** Back-translation (chrF++, COMET) and a direct meaning check: SEA-LION reads both sides "
  "and rates none / minor / major. Known errors fed in as canaries were all rated major, but one correct text was "
  "rated minor, so only \"major\" counts.")
tb(["Rated \"major\"", "Khmer", "Lao", "Vietnamese"], [
    ["Chunks (v2 / v1)", "21.5% / 21.1%", "8.5% / 10.3%", "2.9% / 5.1%"],
    ["Q&A questions (v2 / v1)", "12.6% / 13.1%", "5.3% / 6.7%", "2.3% / 3.0%"],
    ["Q&A answers (v2 / v1)", "14.5% / 14.9%", "6.2% / 7.9%", "-"],
], [2.2, 1.4, 1.4, 1.4], "Meaning check on the audit sample.")
p("**How do we know the checkers work? Mutation test** (test_checkers.py). Known errors were injected into correct "
  "text and we measured how often each checker flags them. The \"clean\" column is the false-alarm rate.")
tb(["Checker", "Clean", "Comparator flipped", "Number changed", "Numbers swapped", "Negation removed",
    "Sentence dropped"], [
    ["Q&A judge (English answer)", "2%", "96%", "87%", "87%", "63%", "23%"],
    ["Meaning check, Khmer", "22%", "90%", "62%", "78%", "35%", "31%"],
    ["Meaning check, Lao", "10%", "71%", "67%", "82%", "24%", "18%"],
    ["Meaning check, Vietnamese", "5%", "86%", "64%", "80%", "29%", "12%"],
    ["Rule checks (translation)", "0%", "100%", "98-99%", "98-100%", "4%", "30-39%"],
], [1.75, 0.6, 0.9, 0.8, 0.85, 0.85, 0.85], "Share flagged per injected error.")
bl("Numbers, swaps and comparators are caught almost always by the rule checks, so those risks are covered.",
   "A **dropped negation or sentence** is caught only by the LLM checks, and only 12-63% of the time. This is "
   "the main residual risk and needs native and clinician review.",
   "The same model writes and checks. A high catch rate on injected errors does not rule out its own systematic "
   "blind spots.")

# ------------------------------------------------------------------ 7
h1("7. How the search works")
fig(os.path.join(OUT, "search_flow_v2.png"), 6.4, "Search flow on the phone. Each language searches only its own "
    "bank; nothing is generated.")
h2("What is stored, per language")
bl("The 5,445 items with all their stored wordings (question, 2 paraphrases, merged alternatives; about 17,000), "
   "their answers, and their source chunks.",
   "All 1,022 translated chunks: a scoring signal, the excerpt shown with an answer, and the section page.",
   "Vectors from two models: base BGE-M3 (section step) and BGE-M3 fine-tuned on the bank (ft-all, inside the "
   "section). A character 2-4-gram TF-IDF index of the wordings (Khmer and Lao have no spaces).",
   "Answer groups: items whose English answers have cosine ≥ 0.90 count as one answer. Two items of one group are "
   "never shown together, and either counts as right.")
h2("Scores")
p("**Item score.** S(q, i) = max over the item's wordings s of [cos(q, s) + w · lex(q, s)] + beta · cos(q, answer) "
  "+ gamma · cos(q, chunk).")
p("**Section score.** SS(q, section) = best item score in the section + lambda · best cosine to one of the "
  "section's chunks (base BGE-M3). The section step uses content only (the stored questions and the guideline "
  "text, not the titles), and its weights are tuned for \"right section among 3\" (section 10).")
p("**Inside the section.** The 5 best items by ft-all go to the reranker as query + (question + answer); S += rho · "
  "sigmoid(logit). The 3 best with different answers are shown, then \"None of these\" leads to the section page.")
p("**Fine-tuning (as v1).** Pairs of wordings of the same item, in any of the 4 languages, as positives. Hard "
  "negative: a wording of a same-section item with a different answer. Contrastive loss, scale 20, batch 64, lr "
  "1e-5, 1 epoch, max 96 tokens. Held-out wordings and items are never trained on. **Split mode** (base model for "
  "sections, ft-all inside) is kept because ft-all alone loses the section of new questions (km 88% vs 96% section "
  "in top 3).")
tb(["Parameter", "en", "km", "lo", "vi"], [
    ["Section (base, tuned for section@3): w / beta / gamma / lambda", "0 / .2 / .2 / 1", "0 / .2 / .2 / 1",
     ".3 / 0 / 0 / 2", "0 / 0 / 0 / .5"],
    ["Inside (ft-all): w / beta / gamma", "0 / .4 / 0", "0 / .2 / .1", "0 / .4 / 0", ".1 / .4 / .1"],
    ["Inside: item reranker weight rho", "0.3", "0.2", "0.3", "2.0"],
], [2.6, 1.0, 1.0, 1.0, 1.0], "Tuned per language on the odd sections (grid search).")

# ------------------------------------------------------------------ 8
h1("8. How the search was tested")
p("**Success is measured the way the app is used:** the health worker sees 3 sections and picks the right one if "
  "it is there. Inside it they see 3 questions and pick the right one if it is there. If the bank holds the answer, "
  "**success = right section among the 3 AND a right answer among the 3 questions**. If it does not, **success = "
  "right section among the 3**, because \"None of these\" then opens the right section page. The metric is lenient: "
  "the user does the final choosing.")
p("**Held-out bank questions (leak-free, as v1).** Per item one paraphrase is removed from the bank in every "
  "language and used as the query (in-bank). 20% of items are removed completely (new: in the guideline, not in the "
  "bank). Weights are tuned on odd sections and every number is reported on even sections. NLLB-3.3B rewordings "
  "of the same questions are a harder variant.")
p("**Expert validation (the test that matters most).** 20 questions with expected answers written by experts for "
  "this guideline, in English and Khmer. They are used **only as a test**. Queries:")
bl("the 20 original English questions and the experts' own Khmer (**the headline**);",
   "31 English rewordings by Llama-3.1-8B in 5 styles (keyword, typo, colloquial, scenario, synonyms), with any "
   "rewording that contains a number from the answer dropped;",
   "SEA-LION translations of the originals and rewordings into km/lo/vi. Lao and Vietnamese have no human-written "
   "questions. SEA-LION also translated the bank, so these may be optimistic. NLLB translations were dropped from "
   "this test as needlessly pessimistic.")
p("SEA-LION grades each shown answer against the expert key: **full** (every required element: drug, dose, timing, "
  "threshold with its comparator, every criterion; nothing contradicting), partial or no. **Coverage**: every item "
  "of the right section is graded too, to tell \"not in the bank\" from \"not found\". **Rule for split answers** "
  "(decided 10 Dec): the health worker sees all 3 shown questions, so the 3 shown answers are also graded together. "
  "Example: the tranexamic acid regimen is stored as 3 items (within 3 h; 1 g over 10 min; then 1 g over 8 h), "
  "each partial alone and full together.")

# ------------------------------------------------------------------ 9
h1("9. Results with the v1 search design")
tb(["Language", "In-bank", "In-bank, NLLB wording", "New (section only)", "v1 in-bank / new"], [
    ["English", "97.3%", "88.2%", "96.1%", "94.0 / 93.8%"],
    ["Khmer", "96.2%", "76.8%", "96.3%", "94.3 / 92.8%"],
    ["Lao", "95.9%", "83.4%", "94.3%", "92.3 / 91.6%"],
    ["Vietnamese", "97.2%", "90.7%", "97.1%", "93.8 / 93.4%"],
], [1.1, 1.0, 1.4, 1.3, 1.5], "Success on held-out bank questions, even sections (split-ft-all + item reranker). "
   "v1 is a different bank (7,282 items) with its own held-out set, so this is not a like-for-like comparison.")
bl("**The item reranker adds little under this metric** (+0.2 to 0.5 points; e.g. km 95.8 → 96.2%). It mostly "
   "reorders answers that are already among the 3. Reranking 10 or 20 items instead of 5 changed nothing (en 0.932 "
   "in every variant).",
   "**Most misses are at the section step.** For NLLB-worded Khmer, 15% of queries lose the section and 8% lose the "
   "answer inside the right section. On the expert set (below), **30 of the 38 failed queries lost the section**.",
   "The held-out test is too easy for the section step: 98% of bank paraphrases find their section, against 87% of "
   "expert queries. Tuning on it alone did not push the section step to improve.")
p("**Expert set, v1 bank vs v2 bank (same search design, same grader):** a fully correct single stored answer "
  "exists for 15/20 vs 16/20 questions. Success is in the table of section 11 (rows 1 and 2). It is the only test the "
  "two banks share, and v2 is slightly ahead (85 vs 83% of all queries, original English 20/20 vs 18/20).")

# ------------------------------------------------------------------ 10
h1("10. Making the section step better")
p("**Idea.** Treat the search as two levels, each tuned for its own job. Level 1 picks the sections and is tuned "
  "only for \"right section among the 3\". Level 2 ranks items inside the chosen section and is unchanged. We also "
  "tried bringing the reranker to level 1, reading the guideline chunks, and adding the section titles. No new "
  "questions were generated; the same held-out queries were used (tune odd, report even), and the expert set was "
  "checked last.")
tb(["Section score variant", "What it does"], [
    ["current", "best item + lambda · best chunk cosine; weights tuned for the final answer"],
    ["section-tuned", "same formula, weights re-tuned for right section among 3"],
    ["top-3 average", "mean of the section's 3 best items instead of the single best"],
    ["+ chunk reranker", "+ ρc · best reranker probability of the section's chunks among the top 20 chunks"],
    ["chunk reranker only", "sections ranked by the reranker alone"],
    ["+ title", "+ tau · max(cos(query, title in its language), cos(query, English title))"],
], [1.6, 4.6])
rows = []
for l, name in (("en", "English"), ("km", "Khmer"), ("lo", "Lao"), ("vi", "Vietnamese")):
    r = json.load(open(os.path.join(SRCH, f"section_experiments.{l}.json")))[l]
    g = lambda v, k: f"{100 * r[v]['section@3'][k]:.1f}"  # noqa: E731
    rows.append([name, g("current", "new_sealion"), g("sec-tuned", "new_sealion"), g("sec-tuned + chunk-ce", "new_sealion"),
                 g("chunk-ce only", "new_sealion"), g("current", "in_bank") + " → " + g("sec-tuned + chunk-ce", "in_bank")])
tb(["Right section among 3, %", "current", "section-tuned", "+ chunk reranker", "reranker only",
    "in-bank: current → new"], rows, [1.5, 0.8, 1.0, 1.1, 0.9, 1.3],
   "Held-out new questions (not in the bank, the closest to expert style), even sections.")
bl("**Re-tuning the section weights alone** helps Lao (+2.4) and English (+0.4) on held-out new questions, at no "
   "cost. The chunk reranker adds a little more (en +1.9, km +0.6, lo +0.8, vi +1.5 over section-tuned).",
   "**The reranker alone is worse.** It must be added to the embedding score, not replace it.",
   "**Titles do not help.** Tuning gave them zero weight for English and Khmer and ±1 point for Lao and Vietnamese. "
   "On the expert set they cost 4 queries (192 vs 196 of 224). A stored question or chunk is already better evidence "
   "than a title, and near-namesakes (\"Shock\" / \"Hemorrhagic Shock\") share the key word.")
tb(["Section step", "Expert queries (224)", "Original EN / expert KM", "One Khmer query, 4 CPU threads (int8 / fp32)"], [
    ["previous weights", "190", "20/20, 18/20", "0.9 s / 1.6 s"],
    ["**section-tuned (final)**", "**196**", "**20/20, 18/20**", "**0.9 s / 1.6 s**"],
    ["section-tuned + chunk reranker", "197", "20/20, 18/20", "12.2 s / 19.4 s"],
    ["section-tuned + title", "192", "20/20, 18/20", "0.9 s / 1.6 s"],
], [1.9, 1.2, 1.4, 2.0], "Expert success (3 shown answers count together) and the measured cost of one query.")
p("**Cost decides.** The cost was measured on an AMD EPYC 7543 limited to 4 threads as a phone stand-in. The chunk "
  "reranker reads 20 chunks of 400-512 tokens per Khmer query, about 94% of all compute (5.4 of 5.8 TFLOP), and "
  "takes 11.3 s of the 12.2 s. Mid-range Android cores are roughly 1.5-3x slower, so about 20-35 s per query, "
  "against about 1.5-3 s without it. For one more expert query out of 224 this is not worth it. **Final: "
  "section-tuned weights, no chunk reranker, no titles.** The reranker inside the section stays (5 short pairs, "
  "0.85 s int8). This was decided on cost. On held-out new questions section-tuned is about equal to the "
  "previous weights (en +0.4, km 0, lo +2.4, vi -0.4).")


def expert_table():
    s = json.load(open(os.path.join(VAL, "combined_summary.json")))
    names = {"v1": "v1 bank, v1 search", "v2": "v2 bank, v1 search", "v2 hierarchical": "v2 bank, section-tuned + chunk reranker (not used)"}
    rows = [[names[k]] + v["cells"] for k, v in s.items()]
    rows.insert(2, ["**v2 bank, section-tuned (final)**", "**20/20 (100%)**", "**18/20 (90%)**", "**28/31 (90%)**",
                    "**130/153 (85%)**", "**196/224 (88%)**"])  # out/offline/search/title_experiments.md
    tb(["Setup", "Original English (20)", "Expert Khmer (20)", "English rewordings (31)", "SEA-LION km/lo/vi (153)",
        "All (224)"], rows, [1.7, 1.0, 1.0, 1.0, 1.0, 0.9],
       "Expert validation, success; the 3 shown answers count together.")
    return s


h1("11. Expert validation: final result")
S = expert_table()
fails = ["expert Khmer Q15 (shock fluids: wrong section)", "expert Khmer Q19 (stroke imaging: wrong section)"]
bl(f"**Remaining failures on the original questions:** {', '.join(fails) if fails else 'none'}. Each is listed with "
   "its grades in out/offline/validation/combined.md and report.md for clinician review.",
   "**No single stored item fully answers** 4 of 20 questions (Q7, Q9, Q14, Q20); for 3 of them (Q7, Q9, Q14) the 3 "
   "shown answers together do. For the rest the right section page is the outcome.",
   "**Caveat on \"full together\":** it means the expert's answer is among what the health worker sees, not that the "
   "3 answers agree. For shock fluids (Q15) the 3 shown answers give different volumes from different parts of the "
   "section (20-40 mL/kg, 30 mL/kg, 500 mL over 20 min), and the worker must read them in context. Of 110 graded "
   "sets, 22 were full together.",
   "**Known weak spot:** sections with near-identical names, \"Shock\" vs \"Hemorrhagic Shock\" (Q14, Q15).",
   "With 20 questions, one question is 5 points. Grades are SEA-LION's, not a clinician's.")

# ------------------------------------------------------------------ 12
h1("12. Out-of-scope gate and the end-to-end flow")
p("**Gate (as v1):** reject when the fine-tuned section score OR a logistic-regression classifier says out of scope. "
  "The classifier was trained on 2,255 synthetic out-of-scope questions vs the bank and passages. Thresholds come "
  "from in-scope questions only (2% rejected). Measured on 57 real out-of-scope questions (25 paediatric, 32 "
  "off-topic).")
tb(["", "en", "km", "lo", "vi"], [
    ["In-scope new questions wrongly rejected", "1.6%", "0.8%", "4.5%", "3.3%"],
    ["Paediatric rejected (v2 / v1)", "32 / 48%", "20 / 28%", "24 / 36%", "36 / 48%"],
    ["Off-topic rejected (v2 / v1)", "72 / 75%", "62 / 53%", "78 / 75%", "75 / 75%"],
], [2.6, 0.9, 0.9, 0.9, 0.9])
p("The gate is still the weakest part. Paediatric questions overlap with adult emergency care, and with 25 of them "
  "one question is 4 points. A missed out-of-scope question does not get a wrong answer: it gets 3 unrelated "
  "suggestions and \"None of these\".")
p("**End-to-end flow** (gate + section + 3 suggestions, v1 section step, even sections): in-bank questions with the "
  "right answer among the suggestions 95.7 / 94.7 / 93.2 / 95.0% (en/km/lo/vi; v1 km 92.9%). New questions ending on "
  "the right section page 79-85%.")

# ------------------------------------------------------------------ 13
h1("13. Limits and next steps")
bl("**Clinician review** of the bank: no physician has reviewed it. Errata doses marked \"needs clinician\" must show "
   "a caution in the app.",
   "**Native review, Khmer first:** 53 km / 34 lo / 30 vi flagged chunks, the audit's \"major\" items, the term "
   "lists. Dropped negations and sentences are the residual risk the automatic checks miss.",
   "**Real health-worker questions**, especially in Lao and Vietnamese, which today are tested only through "
   "machine translation.",
   "**Search:** a real-device speed test. Bank items that split one regimen into parts. The gate. The "
   "fine-tuned reranker (trained, not yet evaluated).",
   "**Figures:** 183 figure and image chunks have no Q&A yet.")
h2("Reproduce")
p("adapt_phase2_chunks.py → run_all.sh --quant fp8 (translate, Q&A) → repair_translations.py → translate_chunks.py "
  "--report → clean_bank.py → search_eval.py (embed, train, eval, split_eval, report) → section_experiments.py, title_experiments.py → "
  "gen_offtopic.py, search_offtopic.py, search_flow.py --gate ft_sec+clf → audit.py, test_checkers.py → "
  "reword_expert.py, translate_expert.py, validate_expert.py, judge_expert.py, expert_sections.py, grade_combined.py. "
  "Running log: out/offline/REBUILD_REPORT.md.")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "offline_methods_v2.docx")
    M.build_docx(path)
    print(path)
