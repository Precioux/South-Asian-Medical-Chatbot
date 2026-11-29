# Offline audit

## Yes/no consistency

121 yes/no questions checked, 27 inconsistent (dropped from the bank at build).

- `s02_oxygen_therapy_and_respiratory_supports_0011_q04`: The question asks if NIV is *okay* for someone who can't cough well. The answer states NIV is *contraindicated* (meaning not okay) for those with impaired cough. This is a direct contradiction – starting with an implicit 'no' but phrased in a roundabout way.
- `s02_oxygen_therapy_and_respiratory_supports_0016_q03`: The question asks if *all* ventilators can connect to *high-pressure* oxygen. The answer discusses some ventilators connecting to *low-pressure* oxygen. This doesn't address the question and implies not all ventilators can connect to high-pressure oxygen, creating a contradiction with a potential 'yes' interpretation.
- `s05_hemorrhagic_shock_0017_q05`: The question asks if fluids should be given *quickly*. The answer advocates for *delayed* fluid resuscitation. This is a direct contradiction, even though the answer provides a rationale.
- `s06_stroke_syndrome_in_emergency_0026_q07`: The answer starts with "Yes" but then immediately states that intracranial hemorrhage is a contraindication for tPA. This is a direct contradiction – saying yes to giving tPA when the rest of the answer explains why it *shouldn't* be given.
- `s06_stroke_syndrome_in_emergency_0039_q04`: The answer states moderate hypertension is *desirable*, which directly contradicts the question asking if *high* blood pressure is *always bad*. While it discusses hypotension, the core of the question is about hypertension, and the answer provides a counter-argument to the question's premise.
- `s08_allergic_reaction_0023_q05`: The question asks if *anything* can be added to H1 antihistamines. The answer suggests H2 antihistamines, but doesn't directly answer 'yes' or 'no'. It implies something *can* be added, but the phrasing is indirect and doesn't provide a clear affirmation. A direct 'yes, H2 antihistamines' would be consistent. This is a weak 'no' disguised as a suggestion.
- `s09_general_management_of_poisoning_0006_q07`: The answer states toxicology screens have 'limited utility' and 'seldom impact care', which implies they are *not* generally useful. This contradicts the implied 'yes' expectation of the question format. While not a direct 'no', the overall meaning is negative.
- `s09_general_management_of_poisoning_0007_q04`: The answer states the screens are of 'limited utility' and 'seldom impact care', which implies they are *not* helpful. This contradicts the implied 'yes' expectation of the question format.
- `s11_methamphetamines_poisoning_0004_q05`: The answer starts by acknowledging a potential use ('Some people may expose...as medicine') which could be interpreted as 'yes', but then describes 'misused amphetamine derivatives' and 'weight-loss medicine'. This implies it's not a legitimate medical use, leaning towards 'no'. The phrasing is unclear and contradictory, making it logically inconsistent.
- `s13_methanol_and_ethylene_glycol_intoxicatio_0004_q03`: The answer starts by saying methanol has *low* toxicity, which implies 'no' to the question of whether it is *very* toxic. However, it then states it's metabolized *into* toxic products. This creates a contradiction: low toxicity initially, but ultimately leads to toxicity. While medically accurate, it's logically inconsistent as a direct answer to the yes/no question.
- `s13_methanol_and_ethylene_glycol_intoxicatio_0012_q06`: The question asks specifically about methanol poisoning. The answer discusses 'co-ingestants' which is not a direct answer to the question. It doesn't say whether activated charcoal *can* be used for methanol poisoning, only that it *may* be used if other substances were also ingested. This is evasive and doesn't provide a clear 'yes' or 'no' answer.
- `s13_methanol_and_ethylene_glycol_intoxicatio_0017_q04`: The question asks if folic acid is *safe* in pregnancy. The answer states it is *contraindicated* (meaning not safe/should not be used) in pregnancy. This is a direct contradiction.
- `s14_cardiopulmonary_arrest_basic_and_advance_0003_q03`: The question asks about a blocked heart valve. The answer discusses tamponade, which is a different condition. While related to the heart, it doesn't directly answer the question and therefore isn't logically consistent.
- `s14_cardiopulmonary_arrest_basic_and_advance_0054_q04`: The question asks if it's *easy* to figure out metabolic problems. The answer states it's *extremely difficult*. This is a direct contradiction, making the response logically inconsistent.
- `s14_cardiopulmonary_arrest_basic_and_advance_0055_q04`: The question asks if PE diagnosis is *common* during cardiac arrest. The answer states it is *rarely* made, which is a negative response. However, the answer doesn't directly answer the question with a 'yes' or 'no', and the phrasing is indirect, making it logically inconsistent with a direct 'yes' answer.
- `s18_initial_management_of_chest_trauma_0008_q01`: The answer states ABG does *not* have much utility, which is a 'no' to the question of whether it *is* helpful. However, the answer begins by mentioning ABG as part of blood testing, which could imply some relevance. The overall message is negative, but the framing is slightly contradictory.
- `s19_acute_abdominal_syndrome_0027_q05`: The answer starts with "Most...aren't preventable" which is a 'no' answer, despite the question being phrased to elicit a 'yes' or 'no'. This creates a contradiction.
- `s25_severe_acute_respiratory_infection_sari__0012_q03`: The question asks if the tests are *reliable*. The answer states they have *low sensitivity* which implies they are *not* reliable. While not a direct 'yes' or 'no', the answer effectively says 'no' but doesn't state it directly.
- `s27_massive_blood_transfusion_0009_q10`: The question asks if acute coagulopathy *always* happens *after* transfusion. The answer states it can happen *before* transfusion. This directly contradicts the 'always after' condition in the question, making the answer logically inconsistent.
- `s27_massive_blood_transfusion_0009_q11`: The question asks if acute coagulopathy *always* happens *after* fluid resuscitation. The answer states it can happen *before* fluid resuscitation. This directly contradicts the 'always after' premise of the question, making the answer logically inconsistent.
- `s38_aortic_stenosis_as_0002_q02`: The question asks if aortic stenosis is *more common* in developed countries. The answer states it's *higher in developing nations*. This is a direct contradiction to a 'yes' answer and a reversal of the question's premise, making it logically inconsistent.
- `s50_cardiovascular_drugs_and_pregnancy_0011_q06`: The question asks if the risk is *known*. The answer states the evaluation status is *unknown*. This is a contradiction; if the evaluation is unknown, the risk is, by definition, not known.
- `s05_hemorrhagic_shock_0018_q08`: The question asks if a central line is *always* needed. The answer discusses *when* a central line *may* be indicated, and then adds a caveat about resuscitation. This does not answer the yes/no question. It implies it's not always needed, but doesn't directly say so, and the phrasing is indirect.
- `s09_general_management_of_poisoning_0030_q07`: The question asks if *many* antidotes are available outside a poison center. The answer states *only a few* are available, which directly contradicts "many". This is a 'Yes' start with a 'No' meaning.
- `s12_organophosphate_and_carbamate_insecticid_0016_q07`: The answer starts with a statement about the context ("In case of carbamate intoxication...") then states "Pralidoxime was usually no need.". This is a double negative and logically equivalent to saying pralidoxime *is* usually needed, contradicting the question's yes/no format and creating inconsistency.
- `s16_traumatism_in_adult_0017_q05`: The question asks about *all* trauma patients. The answer qualifies this to *patients with hemorrhagic shock* and as part of a *massive transfusion protocol*. This is not 'all trauma patients', creating a contradiction.
- `s39_management_of_aortic_aneurysm_0011_q08`: The answer does not directly answer the question. It states antiplatelet therapy is 'controversial' for the specific condition (abdominal aortic aneurysms) and then discusses its use in *other* conditions. This implies it's not routinely recommended for the stated condition, but doesn't give a clear 'yes' or 'no'.

## Back-translation (30% sample)

chrF++ of the back-translation against the English original (0-100). COMET: wmt22-comet-da with src = translation, mt = back-translation, ref = English.

| lang | kind | texts | mean chrF++ | median | < 40 | numbers lost in round trip | mean COMET |
|---|---|---|---|---|---|---|---|
| km | chunk | 487 | 72.5 | 72.3 | 3 | 8 | 0.849 |
| km | Q&A question | 2998 | 62.9 | 62.4 | 368 | 2 | 0.884 |
| km | Q&A paraphrase | 5984 | 54.2 | 53.4 | 1770 | 9 | 0.844 |
| km | Q&A answer | 2998 | 67.2 | 67.2 | 137 | 17 | 0.869 |
| lo | chunk | 487 | 74.1 | 74.1 | 3 | 6 | 0.856 |
| lo | Q&A question | 2998 | 63.2 | 63.0 | 369 | 1 | 0.887 |
| lo | Q&A paraphrase | 5984 | 54.8 | 53.7 | 1668 | 5 | 0.849 |
| lo | Q&A answer | 2998 | 69.3 | 69.8 | 115 | 11 | 0.878 |
| vi | chunk | 487 | 76.9 | 76.6 | 1 | 10 | 0.850 |
| vi | Q&A question | 2998 | 71.4 | 72.0 | 129 | 0 | 0.901 |
| vi | Q&A paraphrase | 5984 | 60.6 | 60.8 | 1181 | 10 | 0.855 |
| vi | Q&A answer | 2998 | 72.8 | 74.0 | 51 | 13 | 0.880 |

## Meaning-check canaries (known errors it must catch)

| canary | expected | got |
|---|---|---|
| dose -> price | major | major |
| IM epinephrine -> swallow | major | major |
| ABCDE Disability/Exposure everyday sense | major | major |
| flowchart continued past the cut (added step) | major | major |
| correct dosing (NAC) | none | minor |
| correct time limit | none | none |

## Direct meaning check (same sample)

The model reads the English and the translation side by side (severity none / minor / major).

| lang | kind | texts | none | minor | major |
|---|---|---|---|---|---|
| km | chunk | 487 | 272 | 112 | 103 |
| km | Q&A question | 2998 | 2079 | 525 | 394 |
| km | Q&A paraphrase | 5984 | 3476 | 1472 | 1036 |
| km | Q&A answer | 2998 | 1775 | 777 | 446 |
| lo | chunk | 487 | 368 | 69 | 50 |
| lo | Q&A question | 2998 | 2488 | 308 | 202 |
| lo | Q&A paraphrase | 5984 | 4039 | 1241 | 704 |
| lo | Q&A answer | 2998 | 2169 | 593 | 236 |
| vi | chunk | 487 | 422 | 40 | 25 |
| vi | Q&A question | 2998 | 2788 | 119 | 91 |
| vi | Q&A paraphrase | 5984 | 4822 | 614 | 548 |
| vi | Q&A answer | 2998 | 2621 | 264 | 113 |

## Items new since the judge fix + rewritten questions (audited in full)

| lang | texts | mean chrF++ | meaning check none / minor / major |
|---|---|---|---|
| km | 4725 | 59.7 | 2837 / 1086 / 802 |
| lo | 4725 | 60.7 | 3409 / 854 / 462 |
| vi | 4725 | 66.1 | 4010 / 403 / 312 |

## Review list (tiers)

| lang | tier 1: both signals | tier 2: meaning check only | tier 3: round trip only |
|---|---|---|---|
| km | 673 | 1306 | 1636 |
| lo | 435 | 757 | 1741 |
| vi | 251 | 526 | 1142 |

8467 texts with chrF++ < 40.0, numbers lost in the round trip or a major meaning error -> `out/offline/audit/bt_review.csv` (English / translation / back-translation side by side).
