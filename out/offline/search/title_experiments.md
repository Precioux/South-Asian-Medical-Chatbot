# Section titles as a section signal

SS = section-tuned score + tau * max(cos(q, title in query language), cos(q, English title)). tau tuned on odd sections (section@3); even sections reported.

| lang | tau | sec@3 in_bank | in_bank_nllb | new_sealion | new_nllb | (tau = 0: same order) |
|---|---|---|---|---|---|---|
| en | 0.0 | 0.986 → 0.986 | 0.928 → 0.928 | 0.965 → 0.965 | 0.920 → 0.920 | |
| km | 0.0 | 0.983 → 0.983 | 0.853 → 0.853 | 0.963 → 0.963 | 0.779 → 0.779 | |
| lo | 0.3 | 0.984 → 0.984 | 0.895 → 0.896 | 0.967 → 0.967 | 0.873 → 0.861 | |
| vi | 0.1 | 0.988 → 0.989 | 0.951 → 0.949 | 0.967 → 0.971 | 0.914 → 0.916 | |

## Expert set (success; 3 shown answers count together)

| section step | original EN | expert KM | EN rewordings | SEA-LION km/lo/vi | all | failures on originals |
|---|---|---|---|---|---|---|
| sec-tuned | 20/20 | 18/20 | 28/31 | 130/153 | 196/224 | ex:Q15 ex:Q19 |
| sec-tuned + title | 20/20 | 18/20 | 28/31 | 126/153 | 192/224 | ex:Q15 ex:Q19 |
