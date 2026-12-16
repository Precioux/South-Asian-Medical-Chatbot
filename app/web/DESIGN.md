# Frontline Guide: design notes (demo v0.1)

## Who uses it, and where

- Frontline health workers (nurses, health-centre staff, junior doctors) in Cambodia, Laos and Vietnam.
- Cheap Android phones, small screens, often bright light, patchy or no internet, mobile data that costs money.
- Often in a hurry, sometimes with a sick patient in front of them. English may be a second or third language, but drug names and many clinical terms are read in English.

## Design principles

1. **Answer first, in one screen.** The dose or threshold is the first thing on the card, with the numbers highlighted.
2. **Always show what is being answered.** The matched question and an "Applies to" label sit above the answer, so a wrong match is visible before anyone reads a dose.
3. **Every answer shows its source.** Chapter, section and printed page, plus the guideline text itself, one tap from the full section.
4. **Look-alikes are a safety problem, not a search problem.** When the guideline gives different values in different sections (urine output in hemorrhagic shock vs sepsis), the app asks which situation applies. Every answer card also offers "Not this situation?" chips that jump to the sibling answers.
5. **Offline is a first-class mode, not an error state.** Offline, the phone shows 3 matching stored questions and "None of these", which opens the closest guideline section. It never shows an answer the user didn't pick.
6. **Say no clearly.** Questions the guideline doesn't cover get a plain "Not covered" card with what the guideline does cover and a refer/ask-your-supervisor message.
7. **Honest about translation.** If a translation hasn't been reviewed, the app says so and shows the English original instead of an unchecked translation.
8. **Built for hard conditions.** At least 17 px body text, a three-step text-size setting, 48 px tap targets, high-contrast light theme, no images, a tiny app shell.

## Screen flow

1. Pick a language: native script names, large buttons.
2. How it works: 3 points and a safety note that must be acknowledged.
3. Home: ask box, sample questions, emergency topic tiles, browse by chapter.
4. Online, checking: visible steps (find section → check numbers → prepare answer).
5. Online, checked answer: matched question, "Applies to", steps with pinned doses, siblings, source and excerpt, feedback.
6. Online, clarify: "Which situation is this for?" with one option per guideline section.
7. Offline, suggestions: 3 stored questions + "None of these".
8. Offline, stored answer: same card, marked "Stored answer · offline".
9. Not covered.
10. Guideline section reader, with the cited passage highlighted.
11. Settings: language, text size, offline pack status, connection.

## Visual system

- Colour: deep green brand (#0B5D4B) for structure and actions; soft yellow highlight for doses only; red reserved for emergency tiles and "not covered"; purple tint marks offline mode.
- Type: Noto Sans family (Latin, Khmer and Lao from one family, so line heights stay consistent). Khmer and Lao get a taller line height.
- Cards with 1 px borders, no heavy shadows. The status strip at the top of each card tells the user what kind of answer it is.

## What the demo simulates

- Questions are matched by keywords to a handful of real guideline answers (anaphylaxis, urine output targets, salbutamol, an out-of-scope vaccine question). Every dose and page number is copied from the guideline (printed page numbers).
- The online/offline switch is simulated. In the real app the mode router runs the on-phone search immediately and replaces it with the online answer when the server replies.
- Vietnamese answers are draft translations written for the demo. Khmer and Lao UI strings are drafts that need native review; their answers fall back to English with a notice.

## Online mode on a small budget

The online design does not need a big GPU:

- All heavy work (translation, Q&A bank, embeddings, fine-tuning) is done ahead of time, as the offline team already does.
- A small CPU server can run search and the reranker in ONNX. The corpus is only tens of thousands of short texts.
- Online answers are assembled from stored, checked answers and guideline passages, with doses pinned by code. Clarifying questions come from section metadata. A language model is optional: if used, a small quantized one only rewrites the query, or a pay-per-call API is used for hard cases.

## Next steps

1. Replace `js/data.js` with the real `chunks.jsonl` and Q&A bank.
2. Turn the shell into an installable offline web app (service worker), or move it to a native app if the phone bundle needs native ML runtimes.
3. Native-speaker review of the Khmer and Lao strings; test on a low-end Android phone.
4. Five-minute hallway tests with health workers: can they find a dose, notice a wrong match, and get to the source?
