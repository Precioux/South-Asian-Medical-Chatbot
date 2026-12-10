# Offline answer flow (suggestion-only)

Flow (one language's bank; BGE-M3 base for the section step, BGE-M3 fine-tuned on the bank (ft-all) inside the section,
bge-reranker-v2-m3 on the top 5; all weights / thresholds from the odd sections, results on the even sections):
 0. off-topic gate (offline/search_offtopic.py): score below the 2% quantile of in-bank questions -> "This guideline
    does not cover your question" (+ the section list to browse).
 1. section: base top-1 section beats top-2 by >= delta_s -> taken; otherwise the health worker picks among the top 3
    section titles or "None of these" -> not covered.
 2. inside the section: NEVER a single direct answer. The top 2-3 stored questions with DIFFERENT answers are shown,
    followed by "None of these" -> the section page marked "not covered in the question bank". The answer (with the
    citation and the guideline excerpt) is shown only after the health worker picks a question.
Number of suggestions: 2, 3, or adaptive (3rd shown only when its score is within DELTA3 of the top one).

Why suggestion-only (no direct answer): offline/search_eval.py looked for a score threshold above which the top item
could be shown directly with <= 5% wrong answers. On the test half almost no query qualifies (0-2% of in-bank
rewordings) once questions with no stored twin are part of the traffic: a confident score does not mean a right
answer, because the bank holds many siblings that differ in one qualifier (risk level, adult/child, phase of care).
Showing the question that was matched lets the health worker see WHAT is being answered before reading a dose or
threshold; a wrong match becomes visible instead of silent. The right answer is among 2-3 suggestions far more often
(about 9 in 10 in-bank questions) than it is at rank 1, and "None of these" always leads to the section page, so a
miss ends at the guideline text, not at a wrong answer.

Even-section test half; negatives = the 57 real out-of-scope questions. Shares of all queries of that kind.

## en  (gate ft_sec+clf, delta_s 0.09, rho 0.3, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=1940) | 2 | 0.006 | 0.010 | 0.946 | 0.894 | 0.025 | 0.013 | 2.00 |
| in_bank (n=1940) | 3 | 0.006 | 0.010 | 0.957 | 0.894 | 0.014 | 0.013 | 3.00 |
| in_bank (n=1940) | adaptive | 0.006 | 0.010 | 0.957 | 0.894 | 0.014 | 0.013 | 3.00 |
| in_bank_nllb (n=1940) | 2 | 0.034 | 0.049 | 0.830 | 0.767 | 0.061 | 0.025 | 2.00 |
| in_bank_nllb (n=1940) | 3 | 0.034 | 0.049 | 0.852 | 0.767 | 0.040 | 0.025 | 3.00 |
| in_bank_nllb (n=1940) | adaptive | 0.034 | 0.049 | 0.852 | 0.767 | 0.040 | 0.025 | 3.00 |
| new_sealion (n=488) | 2 | 0.016 | 0.020 | 0.100 | 0.090 | 0.830 | 0.033 | 2.00 |
| new_sealion (n=488) | 3 | 0.016 | 0.020 | 0.102 | 0.090 | 0.828 | 0.033 | 3.00 |
| new_sealion (n=488) | adaptive | 0.016 | 0.020 | 0.102 | 0.090 | 0.828 | 0.033 | 3.00 |
| new_nllb (n=488) | 2 | 0.041 | 0.070 | 0.090 | 0.076 | 0.773 | 0.027 | 2.00 |
| new_nllb (n=488) | 3 | 0.041 | 0.070 | 0.096 | 0.076 | 0.766 | 0.027 | 3.00 |
| new_nllb (n=488) | adaptive | 0.041 | 0.070 | 0.096 | 0.076 | 0.766 | 0.027 | 3.00 |
| negative (n=57) | 2 | 0.544 | 0.333 | 0.000 | 0.000 | 0.000 | 0.123 | 2.00 |
| negative (n=57) | 3 | 0.544 | 0.333 | 0.000 | 0.000 | 0.000 | 0.123 | 3.00 |
| negative (n=57) | adaptive | 0.544 | 0.333 | 0.000 | 0.000 | 0.000 | 0.123 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.927 with 2.00 shown, delta 0.02: right 0.928 with 2.00 shown, delta 0.05: right 0.930 with 2.02 shown, delta 0.08: right 0.933 with 2.03 shown, delta 0.12: right 0.936 with 2.06 shown, delta 0.2: right 0.941 with 2.14 shown, delta 9.0: right 0.948 with 3.00 shown

## km  (gate ft_sec+clf, delta_s 0.11, rho 0.2, adaptive: 3rd shown when within 0.2 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=1940) | 2 | 0.008 | 0.012 | 0.934 | 0.873 | 0.036 | 0.010 | 2.00 |
| in_bank (n=1940) | 3 | 0.008 | 0.012 | 0.947 | 0.873 | 0.023 | 0.010 | 3.00 |
| in_bank (n=1940) | adaptive | 0.008 | 0.012 | 0.942 | 0.873 | 0.028 | 0.010 | 2.14 |
| in_bank_nllb (n=1940) | 2 | 0.027 | 0.126 | 0.713 | 0.629 | 0.101 | 0.034 | 2.00 |
| in_bank_nllb (n=1940) | 3 | 0.027 | 0.126 | 0.737 | 0.629 | 0.077 | 0.034 | 3.00 |
| in_bank_nllb (n=1940) | adaptive | 0.027 | 0.126 | 0.731 | 0.629 | 0.082 | 0.034 | 2.31 |
| new_sealion (n=488) | 2 | 0.008 | 0.035 | 0.094 | 0.080 | 0.850 | 0.012 | 2.00 |
| new_sealion (n=488) | 3 | 0.008 | 0.035 | 0.098 | 0.080 | 0.846 | 0.012 | 3.00 |
| new_sealion (n=488) | adaptive | 0.008 | 0.035 | 0.098 | 0.080 | 0.846 | 0.012 | 2.49 |
| new_nllb (n=488) | 2 | 0.057 | 0.164 | 0.086 | 0.074 | 0.658 | 0.035 | 2.00 |
| new_nllb (n=488) | 3 | 0.057 | 0.164 | 0.088 | 0.074 | 0.656 | 0.035 | 3.00 |
| new_nllb (n=488) | adaptive | 0.057 | 0.164 | 0.086 | 0.074 | 0.658 | 0.035 | 2.56 |
| negative (n=57) | 2 | 0.439 | 0.456 | 0.000 | 0.000 | 0.000 | 0.105 | 2.00 |
| negative (n=57) | 3 | 0.439 | 0.456 | 0.000 | 0.000 | 0.000 | 0.105 | 3.00 |
| negative (n=57) | adaptive | 0.439 | 0.456 | 0.000 | 0.000 | 0.000 | 0.105 | 2.67 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.900 with 2.00 shown, delta 0.02: right 0.901 with 2.01 shown, delta 0.05: right 0.904 with 2.03 shown, delta 0.08: right 0.908 with 2.07 shown, delta 0.12: right 0.912 with 2.12 shown, delta 0.2: right 0.920 with 2.23 shown, delta 9.0: right 0.924 with 3.00 shown

## lo  (gate ft_sec+clf, delta_s 0.09, rho 0.3, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=1940) | 2 | 0.016 | 0.011 | 0.922 | 0.862 | 0.033 | 0.018 | 2.00 |
| in_bank (n=1940) | 3 | 0.016 | 0.011 | 0.932 | 0.862 | 0.022 | 0.018 | 3.00 |
| in_bank (n=1940) | adaptive | 0.016 | 0.011 | 0.932 | 0.862 | 0.022 | 0.018 | 3.00 |
| in_bank_nllb (n=1940) | 2 | 0.038 | 0.081 | 0.762 | 0.675 | 0.070 | 0.048 | 2.00 |
| in_bank_nllb (n=1940) | 3 | 0.038 | 0.081 | 0.785 | 0.675 | 0.047 | 0.048 | 3.00 |
| in_bank_nllb (n=1940) | adaptive | 0.038 | 0.081 | 0.785 | 0.675 | 0.047 | 0.048 | 3.00 |
| new_sealion (n=488) | 2 | 0.045 | 0.047 | 0.090 | 0.078 | 0.795 | 0.023 | 2.00 |
| new_sealion (n=488) | 3 | 0.045 | 0.047 | 0.092 | 0.078 | 0.793 | 0.023 | 3.00 |
| new_sealion (n=488) | adaptive | 0.045 | 0.047 | 0.092 | 0.078 | 0.793 | 0.023 | 3.00 |
| new_nllb (n=488) | 2 | 0.066 | 0.105 | 0.080 | 0.064 | 0.686 | 0.064 | 2.00 |
| new_nllb (n=488) | 3 | 0.066 | 0.105 | 0.086 | 0.064 | 0.680 | 0.064 | 3.00 |
| new_nllb (n=488) | adaptive | 0.066 | 0.105 | 0.086 | 0.064 | 0.680 | 0.064 | 3.00 |
| negative (n=57) | 2 | 0.544 | 0.316 | 0.000 | 0.000 | 0.000 | 0.140 | 2.00 |
| negative (n=57) | 3 | 0.544 | 0.316 | 0.000 | 0.000 | 0.000 | 0.140 | 3.00 |
| negative (n=57) | adaptive | 0.544 | 0.316 | 0.000 | 0.000 | 0.000 | 0.140 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.904 with 2.00 shown, delta 0.02: right 0.905 with 2.00 shown, delta 0.05: right 0.908 with 2.02 shown, delta 0.08: right 0.909 with 2.04 shown, delta 0.12: right 0.913 with 2.08 shown, delta 0.2: right 0.920 with 2.17 shown, delta 9.0: right 0.928 with 3.00 shown

## vi  (gate ft_sec+clf, delta_s 0.1, rho 2.0, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=1940) | 2 | 0.010 | 0.009 | 0.939 | 0.882 | 0.027 | 0.016 | 2.00 |
| in_bank (n=1940) | 3 | 0.010 | 0.009 | 0.950 | 0.882 | 0.015 | 0.016 | 3.00 |
| in_bank (n=1940) | adaptive | 0.010 | 0.009 | 0.950 | 0.882 | 0.015 | 0.016 | 3.00 |
| in_bank_nllb (n=1940) | 2 | 0.027 | 0.039 | 0.855 | 0.779 | 0.056 | 0.024 | 2.00 |
| in_bank_nllb (n=1940) | 3 | 0.027 | 0.039 | 0.875 | 0.779 | 0.035 | 0.024 | 3.00 |
| in_bank_nllb (n=1940) | adaptive | 0.027 | 0.039 | 0.875 | 0.779 | 0.035 | 0.024 | 3.00 |
| new_sealion (n=488) | 2 | 0.033 | 0.020 | 0.094 | 0.084 | 0.818 | 0.035 | 2.00 |
| new_sealion (n=488) | 3 | 0.033 | 0.020 | 0.096 | 0.084 | 0.816 | 0.035 | 3.00 |
| new_sealion (n=488) | adaptive | 0.033 | 0.020 | 0.096 | 0.084 | 0.816 | 0.035 | 3.00 |
| new_nllb (n=488) | 2 | 0.045 | 0.064 | 0.092 | 0.074 | 0.750 | 0.049 | 2.00 |
| new_nllb (n=488) | 3 | 0.045 | 0.064 | 0.096 | 0.074 | 0.746 | 0.049 | 3.00 |
| new_nllb (n=488) | adaptive | 0.045 | 0.064 | 0.096 | 0.074 | 0.746 | 0.049 | 3.00 |
| negative (n=57) | 2 | 0.579 | 0.351 | 0.000 | 0.000 | 0.000 | 0.070 | 2.00 |
| negative (n=57) | 3 | 0.579 | 0.351 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |
| negative (n=57) | adaptive | 0.579 | 0.351 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.923 with 2.00 shown, delta 0.02: right 0.923 with 2.00 shown, delta 0.05: right 0.923 with 2.01 shown, delta 0.08: right 0.924 with 2.01 shown, delta 0.12: right 0.926 with 2.03 shown, delta 0.2: right 0.929 with 2.05 shown, delta 9.0: right 0.945 with 3.00 shown

