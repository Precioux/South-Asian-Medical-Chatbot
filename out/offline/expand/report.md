# Q&A bank expansion

One batch (out/offline/expand/bNN/, each step cached):
  pick       chunks that already have bank items, fewest pool items per 100 tokens first, not exhausted (a chunk is
             exhausted after 2 batches in which it gave no accepted item). Number of chunks = 1,000 / yield per
             chunk of the previous batch.
  gen        the generate_qa.py prompt + the pool's questions for this chunk and its neighbours ("ask only NEW
             things"). Same drops: evidence not in the chunk, answer number not in the chunk, markdown, answers
             about "the excerpt", the leaked prompt example; + clean_bank.py meta questions.
  judge      generate_qa.py judge: supported = yes, self-contained, useful; rejected paraphrases removed.
  embed      BGE-M3 (emb env, subprocess while vLLM keeps the GPU): duplicate = question cos >= 0.95 to any pool
             string (question / paraphrase / alt) whose item's answer cos >= 0.90, or to an earlier item of the
             batch -> dropped. Confusable = question cos >= 0.92 to an item with a different answer (cos < 0.90).
  rewrite    confusable items: clean_bank.py rewrite (qualifier) + pick check + number-leak + no-op checks; an item
             that cannot be told apart from its look-alikes is dropped (it would not be added to the pool).
  consistency yes/no questions: audit.py check; inconsistent -> dropped.
  translate  km/lo/vi, generate_qa.py prompt and checks (numbers, units, negation, drugs, script), sampling retries,
             plain-text fallback, digits/units normalised and checked again. Any language failing -> dropped.
  meaning    audit.py meaning check (bilingual reviewer) on question, paraphrases and answer, every language.
             "major" (or unreadable) on the question or answer -> 4 sampled re-translations, the first that passes
             all checks and has no major error is used; otherwise the item is dropped. A paraphrase with a major
             error is removed from that language only.
  accept     -> accepted.jsonl; the pool file is rewritten before the next batch.

Base: 7282 items (qa_bank.clean.jsonl). Added: **592** in 1 batches -> `out/offline/qa_bank.expanded.jsonl` (7874 items).

| batch | chunks | generated | accepted | of which rewritten | pool after |
|---|---|---|---|---|---|
| 1 | 500 | 1245 | 592 | 21 | 7874 |

## Why items were dropped (all batches)

| reason | items |
|---|---|
| gen_evidence | 203 |
| meaning_km | 131 |
| duplicate_of_pool | 66 |
| meaning_lo | 45 |
| judge_not_supported | 39 |
| gen_repeats_listed | 36 |
| gen_answer_number | 35 |
| meaning_vi | 27 |
| translate_km | 21 |
| confusable_pick_failed | 17 |
| gen_meta_question | 12 |
| gen_meta_answer | 7 |
| confusable_noop | 5 |
| translate_lo | 3 |
| judge_not_self_contained | 2 |
| judge_not_useful | 2 |
| confusable_number_leak | 1 |
| translate_vi | 1 |
| inconsistent_yes_no | 0 |

| type | added |
|---|---|
| definition | 177 |
| scenario | 83 |
| red_flag | 74 |
| overview | 64 |
| next_step | 50 |
| threshold | 44 |
| dosing | 35 |
| management | 35 |
| diagnosis | 30 |

## Examples (last batch)

- For NVE due to methicillin-sensitive staphylococci and penicillin allergy, what antibiotic combinations should be considered?  ->  Daptomycin combined with either ceftaroline or fosfomycin may be considered.
- What are the dosing options for ceftaroline in adults?  ->  Ceftaroline can be given as 1800 mg/day i.v. in 3 doses OR 8–12 g/day i.v. in 4 doses.
- A patient is lying down, eyes closed, and relaxed. A healthcare worker is supporting their head and jaw. What is the worker likely preparing to do?  ->  The procedure appears to be a manual facial or cervical manipulation, possibly related to facial muscle relaxation, jaw joint mobilization, postural alignment of the cervical spine, or preparation for cosmetic or therapeutic treatments.
- A pregnant woman with a high risk arrhythmia: what preparations should be made during delivery?  ->  Delivery at a thoracic operating theatre should be arranged. Preparation for intravenous administration of selected antiarrhythmic drugs and an external cardioverter defibrillator at the site are also recommended.
- After delivery, what should be considered for a pregnant patient with a high risk arrhythmia?  ->  Prepare for transfer to a cardiac intensive care unit post-partum if needed.
- What is another name for a White-lipped green pit viper?  ->  Another name for a White-lipped green pit viper is Cryptelytrops albolabris.
- What is the English name for Calloselasma rhodostoma?  ->  The English name for Calloselasma rhodostoma is Malayan pit viper.
- What organisms are considered typical for infective endocarditis when interpreting blood culture results?  ->  Typical microorganisms consistent with infective endocarditis include oral streptococci, Streptococcus gallolyticus, HACEK group, S. aureus, and E. faecalis.
- If blood cultures are continuously positive, how many positive samples drawn at different times are needed to suggest infective endocarditis?  ->  ≥2 positive blood cultures of blood samples drawn >12 h apart, or ≥3 positive blood cultures drawn ≥1 hour apart, suggest infective endocarditis when cultures are continuously positive.
- How is STEMI different from NSTEMI based on the diagram?  ->  STEMI is depicted as an artery with an unstable plaque with an occluding thrombus, which is a large, complete clot blocking the lumen. NSTEMI is depicted with a thrombus that only partially occludes the lumen.
- What should I check for when looking at a patient's circulation?  ->  Check for visible blood loss and skin color changes such as pale, red, or mottled appearance.
- What position should I put a patient in when assessing circulation?  ->  Apply the Trendelenburg position.
- What is the total daily dose and dosing schedule for ceftaroline in adults being treated for infective endocarditis caused by methicillin-resistant staphylococci?  ->  The ceftaroline dose is 1800 mg/day i.v. in 3 doses.
- A patient presents with dilated, unreactive pupils, a dry mouth, and decreased bowel sounds. Which toxidrome is most likely?  ->  The toxidrome associated with dilated unreactive pupils, dry mucous membranes, and decreased bowel sounds is anticholinergic.
- Adult with infective endocarditis, beta-lactam allergy: what vancomycin dose?  ->  The recommended dose of vancomycin is 30 mg/kg/day intravenously in 2 doses.
