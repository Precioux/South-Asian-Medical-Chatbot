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

## en  (gate ft_sec+clf, delta_s 0.13, rho 0.3, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=2801) | 2 | 0.012 | 0.024 | 0.896 | 0.823 | 0.055 | 0.013 | 2.00 |
| in_bank (n=2801) | 3 | 0.012 | 0.024 | 0.921 | 0.823 | 0.030 | 0.013 | 3.00 |
| in_bank (n=2801) | adaptive | 0.012 | 0.024 | 0.921 | 0.823 | 0.030 | 0.013 | 3.00 |
| in_bank_nllb (n=2801) | 2 | 0.036 | 0.083 | 0.776 | 0.696 | 0.084 | 0.021 | 2.00 |
| in_bank_nllb (n=2801) | 3 | 0.036 | 0.083 | 0.799 | 0.696 | 0.061 | 0.021 | 3.00 |
| in_bank_nllb (n=2801) | adaptive | 0.036 | 0.083 | 0.799 | 0.696 | 0.061 | 0.021 | 3.00 |
| new_sealion (n=693) | 2 | 0.022 | 0.051 | 0.105 | 0.092 | 0.788 | 0.035 | 2.00 |
| new_sealion (n=693) | 3 | 0.022 | 0.051 | 0.114 | 0.092 | 0.779 | 0.035 | 3.00 |
| new_sealion (n=693) | adaptive | 0.022 | 0.051 | 0.114 | 0.092 | 0.779 | 0.035 | 3.00 |
| new_nllb (n=693) | 2 | 0.056 | 0.094 | 0.098 | 0.081 | 0.717 | 0.035 | 2.00 |
| new_nllb (n=693) | 3 | 0.056 | 0.094 | 0.108 | 0.081 | 0.707 | 0.035 | 3.00 |
| new_nllb (n=693) | adaptive | 0.056 | 0.094 | 0.108 | 0.081 | 0.707 | 0.035 | 3.00 |
| negative (n=57) | 2 | 0.632 | 0.298 | 0.000 | 0.000 | 0.000 | 0.070 | 2.00 |
| negative (n=57) | 3 | 0.632 | 0.298 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |
| negative (n=57) | adaptive | 0.632 | 0.298 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.913 with 2.00 shown, delta 0.02: right 0.913 with 2.00 shown, delta 0.05: right 0.916 with 2.02 shown, delta 0.08: right 0.917 with 2.04 shown, delta 0.12: right 0.920 with 2.07 shown, delta 0.2: right 0.924 with 2.14 shown, delta 9.0: right 0.935 with 3.00 shown

## km  (gate ft_sec+clf, delta_s 0.15, rho 0.5, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=2801) | 2 | 0.009 | 0.020 | 0.909 | 0.836 | 0.052 | 0.010 | 2.00 |
| in_bank (n=2801) | 3 | 0.009 | 0.020 | 0.929 | 0.836 | 0.032 | 0.010 | 3.00 |
| in_bank (n=2801) | adaptive | 0.009 | 0.020 | 0.929 | 0.836 | 0.032 | 0.010 | 3.00 |
| in_bank_nllb (n=2801) | 2 | 0.019 | 0.157 | 0.668 | 0.568 | 0.135 | 0.021 | 2.00 |
| in_bank_nllb (n=2801) | 3 | 0.019 | 0.157 | 0.708 | 0.568 | 0.095 | 0.021 | 3.00 |
| in_bank_nllb (n=2801) | adaptive | 0.019 | 0.157 | 0.708 | 0.568 | 0.095 | 0.021 | 3.00 |
| new_sealion (n=693) | 2 | 0.017 | 0.065 | 0.092 | 0.072 | 0.799 | 0.026 | 2.00 |
| new_sealion (n=693) | 3 | 0.017 | 0.065 | 0.100 | 0.072 | 0.792 | 0.026 | 3.00 |
| new_sealion (n=693) | adaptive | 0.017 | 0.065 | 0.100 | 0.072 | 0.792 | 0.026 | 3.00 |
| new_nllb (n=693) | 2 | 0.049 | 0.202 | 0.075 | 0.061 | 0.639 | 0.035 | 2.00 |
| new_nllb (n=693) | 3 | 0.049 | 0.202 | 0.085 | 0.061 | 0.629 | 0.035 | 3.00 |
| new_nllb (n=693) | adaptive | 0.049 | 0.202 | 0.085 | 0.061 | 0.629 | 0.035 | 3.00 |
| negative (n=57) | 2 | 0.421 | 0.509 | 0.000 | 0.000 | 0.000 | 0.070 | 2.00 |
| negative (n=57) | 3 | 0.421 | 0.509 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |
| negative (n=57) | adaptive | 0.421 | 0.509 | 0.000 | 0.000 | 0.000 | 0.070 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.892 with 2.00 shown, delta 0.02: right 0.892 with 2.00 shown, delta 0.05: right 0.895 with 2.02 shown, delta 0.08: right 0.898 with 2.04 shown, delta 0.12: right 0.902 with 2.07 shown, delta 0.2: right 0.908 with 2.14 shown, delta 9.0: right 0.922 with 3.00 shown

## lo  (gate ft_sec+clf, delta_s 0.11, rho 0.3, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=2801) | 2 | 0.010 | 0.030 | 0.885 | 0.817 | 0.057 | 0.017 | 2.00 |
| in_bank (n=2801) | 3 | 0.010 | 0.030 | 0.904 | 0.817 | 0.039 | 0.017 | 3.00 |
| in_bank (n=2801) | adaptive | 0.010 | 0.030 | 0.904 | 0.817 | 0.039 | 0.017 | 3.00 |
| in_bank_nllb (n=2801) | 2 | 0.035 | 0.107 | 0.718 | 0.615 | 0.103 | 0.036 | 2.00 |
| in_bank_nllb (n=2801) | 3 | 0.035 | 0.107 | 0.745 | 0.615 | 0.076 | 0.036 | 3.00 |
| in_bank_nllb (n=2801) | adaptive | 0.035 | 0.107 | 0.745 | 0.615 | 0.076 | 0.036 | 3.00 |
| new_sealion (n=693) | 2 | 0.032 | 0.075 | 0.101 | 0.081 | 0.755 | 0.038 | 2.00 |
| new_sealion (n=693) | 3 | 0.032 | 0.075 | 0.108 | 0.081 | 0.747 | 0.038 | 3.00 |
| new_sealion (n=693) | adaptive | 0.032 | 0.075 | 0.108 | 0.081 | 0.747 | 0.038 | 3.00 |
| new_nllb (n=693) | 2 | 0.052 | 0.162 | 0.098 | 0.075 | 0.639 | 0.049 | 2.00 |
| new_nllb (n=693) | 3 | 0.052 | 0.162 | 0.105 | 0.075 | 0.632 | 0.049 | 3.00 |
| new_nllb (n=693) | adaptive | 0.052 | 0.162 | 0.105 | 0.075 | 0.632 | 0.049 | 3.00 |
| negative (n=57) | 2 | 0.579 | 0.333 | 0.000 | 0.000 | 0.000 | 0.088 | 2.00 |
| negative (n=57) | 3 | 0.579 | 0.333 | 0.000 | 0.000 | 0.000 | 0.088 | 3.00 |
| negative (n=57) | adaptive | 0.579 | 0.333 | 0.000 | 0.000 | 0.000 | 0.088 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.890 with 2.00 shown, delta 0.02: right 0.891 with 2.00 shown, delta 0.05: right 0.893 with 2.02 shown, delta 0.08: right 0.896 with 2.04 shown, delta 0.12: right 0.901 with 2.08 shown, delta 0.2: right 0.909 with 2.17 shown, delta 9.0: right 0.920 with 3.00 shown

## vi  (gate ft_sec+clf, delta_s 0.13, rho 1.0, adaptive: 3rd shown when within 9.0 of the top)

| kind | suggestions | rejected off-topic | section not in top 3 | right in suggestions | right at #1 | None -> right section page | None -> wrong section page | mean shown |
|---|---|---|---|---|---|---|---|---|
| in_bank (n=2801) | 2 | 0.016 | 0.022 | 0.898 | 0.825 | 0.054 | 0.011 | 2.00 |
| in_bank (n=2801) | 3 | 0.016 | 0.022 | 0.917 | 0.825 | 0.034 | 0.011 | 3.00 |
| in_bank (n=2801) | adaptive | 0.016 | 0.022 | 0.917 | 0.825 | 0.034 | 0.011 | 3.00 |
| in_bank_nllb (n=2801) | 2 | 0.035 | 0.064 | 0.792 | 0.700 | 0.093 | 0.016 | 2.00 |
| in_bank_nllb (n=2801) | 3 | 0.035 | 0.064 | 0.823 | 0.700 | 0.062 | 0.016 | 3.00 |
| in_bank_nllb (n=2801) | adaptive | 0.035 | 0.064 | 0.823 | 0.700 | 0.062 | 0.016 | 3.00 |
| new_sealion (n=693) | 2 | 0.036 | 0.056 | 0.104 | 0.087 | 0.776 | 0.027 | 2.00 |
| new_sealion (n=693) | 3 | 0.036 | 0.056 | 0.117 | 0.087 | 0.763 | 0.027 | 3.00 |
| new_sealion (n=693) | adaptive | 0.036 | 0.056 | 0.117 | 0.087 | 0.763 | 0.027 | 3.00 |
| new_nllb (n=693) | 2 | 0.071 | 0.082 | 0.100 | 0.084 | 0.710 | 0.038 | 2.00 |
| new_nllb (n=693) | 3 | 0.071 | 0.082 | 0.107 | 0.084 | 0.703 | 0.038 | 3.00 |
| new_nllb (n=693) | adaptive | 0.071 | 0.082 | 0.107 | 0.084 | 0.703 | 0.038 | 3.00 |
| negative (n=57) | 2 | 0.632 | 0.316 | 0.000 | 0.000 | 0.000 | 0.053 | 2.00 |
| negative (n=57) | 3 | 0.632 | 0.316 | 0.000 | 0.000 | 0.000 | 0.053 | 3.00 |
| negative (n=57) | adaptive | 0.632 | 0.316 | 0.000 | 0.000 | 0.000 | 0.053 | 3.00 |

Adaptive rule on the tune half (in-bank): delta 0.0: right 0.920 with 2.00 shown, delta 0.02: right 0.920 with 2.00 shown, delta 0.05: right 0.920 with 2.01 shown, delta 0.08: right 0.922 with 2.02 shown, delta 0.12: right 0.925 with 2.04 shown, delta 0.2: right 0.928 with 2.09 shown, delta 9.0: right 0.945 with 3.00 shown

