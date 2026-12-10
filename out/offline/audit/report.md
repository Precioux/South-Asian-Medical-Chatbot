# Offline audit

## Yes/no consistency

56 yes/no questions checked, 4 inconsistent (dropped from the bank at build).

- `s06_stroke_syndrome_emergency_0032_q01`: The question asks for a yes/no recommendation. The answer explicitly states that it *cannot* be recommended, which is a 'no' answer. However, the answer is phrased in a very detailed and nuanced way, which doesn't directly answer the question with a simple 'no'. This indirectness makes it logically inconsistent with a direct yes/no question format.
- `s09_general_management_poisoning_0015_q04`: The answer starts by stating data *confirm* something positive (enhanced elimination), which could imply a 'yes' to improved outcomes. However, it immediately follows with 'no controlled studies have demonstrated clinical benefit,' which is a 'no' to the question. This creates a contradiction.
- `s18_initial_management_chest_0006_q10`: The answer states ABG does *not* have much utility, which is a 'no' to the question of whether it *is* useful. However, the answer begins with 'Blood testing, including ABG...' which implies it's discussing the topic, but then immediately negates its usefulness. This creates a logical inconsistency.
- `s20_hyperkalemia_0010_q04`: The answer starts by stating there's 'little clinical evidence' supporting the use, which implies 'no'. However, it then contradicts this by saying they 'can be considered', which implies 'yes'. This creates a logical inconsistency.

## Back-translation (30% sample)

chrF++ of the back-translation against the English original (0-100). COMET: wmt22-comet-da with src = translation, mt = back-translation, ref = English.

| lang | kind | texts | mean chrF++ | median | < 40 | numbers lost in round trip | mean COMET |
|---|---|---|---|---|---|---|---|
| km | chunk | 307 | 70.5 | 70.3 | 0 | 8 | 0.860 |
| km | Q&A question | 1633 | 63.0 | 62.9 | 197 | 0 | 0.887 |
| km | Q&A paraphrase | 3263 | 53.9 | 53.0 | 962 | 7 | 0.844 |
| km | Q&A answer | 1633 | 67.1 | 67.0 | 82 | 3 | 0.873 |
| lo | chunk | 307 | 72.3 | 72.5 | 1 | 11 | 0.863 |
| lo | Q&A question | 1633 | 64.4 | 64.3 | 156 | 1 | 0.890 |
| lo | Q&A paraphrase | 3263 | 55.3 | 55.2 | 874 | 4 | 0.850 |
| lo | Q&A answer | 1633 | 68.1 | 68.8 | 80 | 4 | 0.876 |
| vi | chunk | 307 | 75.4 | 75.1 | 0 | 10 | 0.859 |
| vi | Q&A question | 1633 | 74.0 | 75.1 | 38 | 1 | 0.909 |
| vi | Q&A paraphrase | 3263 | 61.5 | 61.2 | 563 | 7 | 0.858 |
| vi | Q&A answer | 1633 | 73.0 | 74.1 | 26 | 4 | 0.885 |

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
| km | chunk | 307 | 184 | 57 | 66 |
| km | Q&A question | 1633 | 1189 | 239 | 205 |
| km | Q&A paraphrase | 3263 | 1955 | 720 | 588 |
| km | Q&A answer | 1633 | 1016 | 381 | 236 |
| lo | chunk | 307 | 228 | 53 | 26 |
| lo | Q&A question | 1633 | 1371 | 176 | 86 |
| lo | Q&A paraphrase | 3263 | 2295 | 632 | 336 |
| lo | Q&A answer | 1633 | 1207 | 324 | 102 |
| vi | chunk | 307 | 279 | 19 | 9 |
| vi | Q&A question | 1633 | 1545 | 51 | 37 |
| vi | Q&A paraphrase | 3263 | 2677 | 316 | 270 |
| vi | Q&A answer | 1633 | 1440 | 133 | 60 |

## Review list (tiers)

| lang | tier 1: both signals | tier 2: meaning check only | tier 3: round trip only |
|---|---|---|---|
| km | 365 | 730 | 891 |
| lo | 206 | 344 | 922 |
| vi | 118 | 258 | 529 |

4363 texts with chrF++ < 40.0, numbers lost in the round trip or a major meaning error -> `out/offline/audit/bt_review.csv` (English / translation / back-translation side by side).
