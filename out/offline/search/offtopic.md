# Off-topic gate

-> out/offline/search/offtopic.json, offtopic.md

Candidate gate scores, per query (higher = more in scope):
  base_sec   best section score, base BGE-M3 (the gate used so far, = split mode)
  ft_sec     best section score, BGE-M3 fine-tuned on the bank (ft-all)
  ft_item    best item score (ft-all, hybrid)
  ft_dense   best plain cosine to any stored question (ft-all)
  base_dense best plain cosine to any stored question (base)
  rr         best cross-encoder score (question + answer) among the top 5 items of ft-all's top section
  clf        logistic regression on the ft-all query embedding: in scope = the bank's stored wordings (held-out
             paraphrases and NEW items excluded) + the guideline passages, all 4 languages; out of scope = synthetic
             questions from offline/gen_offtopic.py (SEA-LION, never shown the 57 real negatives), 4 languages.
Combinations reject a query when ANY of their scores is low: every score is turned into its percentile among the
tune-half in-bank questions and the minimum is taken.
Threshold: the same rule for every gate, set ONLY from in-scope questions: at most 2% of the tune-half (odd sections)
in-bank questions (SEA-LION + NLLB wordings) are rejected. The 57 negatives (25 expert paediatric questions from
other MOH guidelines, 32 off-topic / unsafe) are never used to tune; they are the test, with the even-section
in-bank and NEW questions (NEW = in the guideline but not in the bank: rejecting them is a mistake too, they
should get the section page).

Classifier: held-out synthetic out-of-scope questions rejected (default 0.5 cut): 0.928

## en

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.006 | 0.034 | 0.016 | 0.041 | 0.32 | 0.72 |
| ft_item+clf | 0.006 | 0.032 | 0.023 | 0.053 | 0.32 | 0.72 |
| clf+ft_sec+rr | 0.006 | 0.031 | 0.012 | 0.037 | 0.28 | 0.75 |
| ft_dense+clf | 0.007 | 0.029 | 0.029 | 0.045 | 0.32 | 0.69 |
| ft_dense+rr | 0.005 | 0.044 | 0.041 | 0.068 | 0.28 | 0.66 |
| rr+clf | 0.007 | 0.025 | 0.006 | 0.029 | 0.20 | 0.72 |
| ft_sec+rr | 0.005 | 0.043 | 0.014 | 0.051 | 0.28 | 0.62 |
| ft_item+rr | 0.005 | 0.045 | 0.029 | 0.066 | 0.24 | 0.66 |
| ft_item+ft_dense | 0.007 | 0.038 | 0.055 | 0.078 | 0.36 | 0.53 |
| ft_item | 0.007 | 0.043 | 0.059 | 0.082 | 0.32 | 0.56 |
| base_sec+clf | 0.008 | 0.023 | 0.008 | 0.016 | 0.20 | 0.66 |
| base_dense+clf | 0.008 | 0.020 | 0.012 | 0.020 | 0.20 | 0.66 |
| rr | 0.005 | 0.038 | 0.012 | 0.045 | 0.16 | 0.69 |
| ft_sec+ft_item | 0.005 | 0.036 | 0.043 | 0.076 | 0.28 | 0.56 |
| ft_sec | 0.003 | 0.036 | 0.033 | 0.061 | 0.24 | 0.59 |
| clf | 0.009 | 0.016 | 0.008 | 0.016 | 0.24 | 0.59 |
| ft_dense | 0.007 | 0.040 | 0.072 | 0.102 | 0.32 | 0.50 |
| ft_sec+ft_dense | 0.006 | 0.038 | 0.049 | 0.082 | 0.32 | 0.50 |
| base_sec+ft_sec+rr | 0.005 | 0.039 | 0.014 | 0.045 | 0.16 | 0.62 |
| ft_sec+base_dense | 0.006 | 0.036 | 0.029 | 0.053 | 0.24 | 0.50 |
| base_sec+ft_item | 0.006 | 0.038 | 0.027 | 0.059 | 0.20 | 0.53 |
| ft_item+base_dense | 0.007 | 0.036 | 0.033 | 0.064 | 0.20 | 0.53 |
| ft_dense+base_dense | 0.006 | 0.032 | 0.045 | 0.066 | 0.20 | 0.53 |
| base_dense+rr | 0.007 | 0.037 | 0.010 | 0.033 | 0.12 | 0.59 |
| base_sec+ft_sec | 0.005 | 0.038 | 0.023 | 0.047 | 0.24 | 0.47 |
| base_sec+ft_dense | 0.004 | 0.035 | 0.039 | 0.061 | 0.20 | 0.50 |
| base_sec+rr | 0.006 | 0.035 | 0.004 | 0.025 | 0.08 | 0.59 |
| base_dense | 0.008 | 0.031 | 0.012 | 0.029 | 0.12 | 0.44 |
| base_sec+base_dense | 0.008 | 0.029 | 0.008 | 0.020 | 0.08 | 0.38 |
| base_sec | 0.007 | 0.032 | 0.008 | 0.012 | 0.00 | 0.34 |

## km

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.008 | 0.027 | 0.008 | 0.057 | 0.20 | 0.62 |
| rr+clf | 0.009 | 0.028 | 0.004 | 0.039 | 0.12 | 0.59 |
| clf | 0.013 | 0.015 | 0.010 | 0.010 | 0.16 | 0.53 |
| clf+ft_sec+rr | 0.007 | 0.034 | 0.006 | 0.053 | 0.16 | 0.53 |
| ft_item+clf | 0.009 | 0.026 | 0.012 | 0.064 | 0.12 | 0.56 |
| ft_dense+clf | 0.009 | 0.030 | 0.018 | 0.064 | 0.12 | 0.56 |
| ft_sec | 0.004 | 0.034 | 0.029 | 0.090 | 0.24 | 0.44 |
| ft_sec+ft_item | 0.006 | 0.039 | 0.031 | 0.098 | 0.24 | 0.44 |
| ft_sec+ft_dense | 0.008 | 0.035 | 0.031 | 0.088 | 0.24 | 0.44 |
| ft_sec+rr | 0.006 | 0.041 | 0.016 | 0.076 | 0.20 | 0.47 |
| base_sec+clf | 0.009 | 0.024 | 0.004 | 0.039 | 0.08 | 0.56 |
| base_dense+clf | 0.008 | 0.024 | 0.004 | 0.039 | 0.08 | 0.56 |
| ft_item | 0.008 | 0.040 | 0.045 | 0.109 | 0.20 | 0.44 |
| base_sec+ft_sec+rr | 0.006 | 0.039 | 0.010 | 0.059 | 0.16 | 0.47 |
| ft_item+ft_dense | 0.009 | 0.036 | 0.039 | 0.096 | 0.16 | 0.44 |
| ft_item+rr | 0.006 | 0.043 | 0.023 | 0.080 | 0.16 | 0.44 |
| ft_dense+rr | 0.008 | 0.043 | 0.027 | 0.084 | 0.16 | 0.44 |
| base_sec+ft_sec | 0.005 | 0.030 | 0.016 | 0.068 | 0.20 | 0.38 |
| ft_sec+base_dense | 0.005 | 0.036 | 0.025 | 0.078 | 0.20 | 0.38 |
| ft_dense | 0.008 | 0.038 | 0.039 | 0.096 | 0.16 | 0.41 |
| rr | 0.006 | 0.036 | 0.006 | 0.047 | 0.08 | 0.41 |
| ft_dense+base_dense | 0.007 | 0.037 | 0.033 | 0.086 | 0.12 | 0.34 |
| base_sec+ft_dense | 0.005 | 0.033 | 0.027 | 0.074 | 0.12 | 0.31 |
| ft_item+base_dense | 0.005 | 0.037 | 0.031 | 0.080 | 0.12 | 0.31 |
| base_sec+ft_item | 0.004 | 0.033 | 0.023 | 0.070 | 0.12 | 0.28 |
| base_sec+rr | 0.005 | 0.030 | 0.004 | 0.043 | 0.08 | 0.28 |
| base_dense+rr | 0.005 | 0.033 | 0.014 | 0.053 | 0.08 | 0.28 |
| base_dense | 0.003 | 0.027 | 0.012 | 0.053 | 0.04 | 0.16 |
| base_sec | 0.003 | 0.027 | 0.008 | 0.035 | 0.00 | 0.16 |
| base_sec+base_dense | 0.002 | 0.025 | 0.012 | 0.045 | 0.00 | 0.12 |

## lo

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.016 | 0.038 | 0.045 | 0.066 | 0.24 | 0.78 |
| ft_item+clf | 0.017 | 0.039 | 0.051 | 0.076 | 0.24 | 0.78 |
| ft_dense+clf | 0.015 | 0.037 | 0.053 | 0.064 | 0.24 | 0.78 |
| clf+ft_sec+rr | 0.015 | 0.038 | 0.039 | 0.061 | 0.20 | 0.78 |
| rr+clf | 0.020 | 0.034 | 0.016 | 0.027 | 0.20 | 0.72 |
| clf | 0.019 | 0.025 | 0.014 | 0.016 | 0.16 | 0.72 |
| base_sec+clf | 0.013 | 0.031 | 0.010 | 0.020 | 0.16 | 0.72 |
| base_dense+clf | 0.015 | 0.035 | 0.014 | 0.029 | 0.16 | 0.72 |
| ft_dense | 0.011 | 0.048 | 0.088 | 0.131 | 0.20 | 0.56 |
| ft_sec | 0.009 | 0.042 | 0.072 | 0.096 | 0.16 | 0.59 |
| ft_item+ft_dense | 0.011 | 0.044 | 0.090 | 0.121 | 0.16 | 0.56 |
| ft_sec+ft_item | 0.010 | 0.041 | 0.074 | 0.113 | 0.12 | 0.59 |
| ft_sec+ft_dense | 0.009 | 0.042 | 0.078 | 0.109 | 0.12 | 0.53 |
| ft_item | 0.010 | 0.040 | 0.086 | 0.119 | 0.08 | 0.56 |
| ft_sec+rr | 0.013 | 0.039 | 0.049 | 0.074 | 0.08 | 0.53 |
| ft_item+rr | 0.015 | 0.041 | 0.055 | 0.080 | 0.08 | 0.53 |
| ft_dense+rr | 0.013 | 0.042 | 0.059 | 0.082 | 0.08 | 0.53 |
| rr | 0.013 | 0.032 | 0.020 | 0.027 | 0.12 | 0.44 |
| base_sec+ft_sec | 0.010 | 0.042 | 0.043 | 0.066 | 0.08 | 0.47 |
| base_sec+ft_item | 0.011 | 0.044 | 0.049 | 0.070 | 0.08 | 0.47 |
| base_sec+ft_sec+rr | 0.011 | 0.037 | 0.037 | 0.059 | 0.08 | 0.47 |
| base_sec+ft_dense | 0.010 | 0.043 | 0.053 | 0.070 | 0.08 | 0.44 |
| ft_sec+base_dense | 0.011 | 0.043 | 0.047 | 0.078 | 0.08 | 0.44 |
| ft_item+base_dense | 0.011 | 0.045 | 0.053 | 0.082 | 0.08 | 0.44 |
| ft_dense+base_dense | 0.010 | 0.046 | 0.057 | 0.084 | 0.08 | 0.41 |
| base_sec+rr | 0.013 | 0.033 | 0.012 | 0.023 | 0.04 | 0.41 |
| base_dense+rr | 0.013 | 0.037 | 0.020 | 0.035 | 0.04 | 0.41 |
| base_dense | 0.010 | 0.043 | 0.025 | 0.043 | 0.12 | 0.25 |
| base_sec+base_dense | 0.010 | 0.042 | 0.018 | 0.033 | 0.04 | 0.22 |
| base_sec | 0.010 | 0.039 | 0.010 | 0.018 | 0.00 | 0.19 |

## vi

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.010 | 0.027 | 0.033 | 0.045 | 0.36 | 0.75 |
| ft_item+clf | 0.009 | 0.024 | 0.041 | 0.059 | 0.36 | 0.75 |
| clf+ft_sec+rr | 0.010 | 0.031 | 0.029 | 0.051 | 0.36 | 0.75 |
| ft_dense+clf | 0.011 | 0.025 | 0.045 | 0.059 | 0.36 | 0.69 |
| rr+clf | 0.011 | 0.025 | 0.014 | 0.039 | 0.28 | 0.75 |
| ft_sec+ft_item | 0.009 | 0.039 | 0.055 | 0.098 | 0.40 | 0.59 |
| rr | 0.007 | 0.038 | 0.018 | 0.049 | 0.24 | 0.72 |
| ft_sec | 0.010 | 0.042 | 0.053 | 0.090 | 0.36 | 0.59 |
| ft_sec+ft_dense | 0.009 | 0.037 | 0.057 | 0.111 | 0.36 | 0.59 |
| ft_sec+rr | 0.007 | 0.039 | 0.035 | 0.068 | 0.32 | 0.62 |
| clf | 0.012 | 0.015 | 0.012 | 0.016 | 0.28 | 0.62 |
| base_sec+ft_sec | 0.007 | 0.039 | 0.031 | 0.049 | 0.28 | 0.56 |
| ft_sec+base_dense | 0.005 | 0.031 | 0.033 | 0.049 | 0.28 | 0.56 |
| base_sec+clf | 0.011 | 0.027 | 0.012 | 0.018 | 0.24 | 0.59 |
| ft_item+rr | 0.008 | 0.037 | 0.041 | 0.080 | 0.24 | 0.59 |
| base_dense+clf | 0.008 | 0.020 | 0.012 | 0.023 | 0.24 | 0.59 |
| ft_item | 0.011 | 0.038 | 0.049 | 0.096 | 0.32 | 0.50 |
| ft_dense+rr | 0.009 | 0.037 | 0.045 | 0.082 | 0.20 | 0.59 |
| ft_item+ft_dense | 0.011 | 0.039 | 0.057 | 0.111 | 0.28 | 0.50 |
| ft_dense | 0.008 | 0.035 | 0.078 | 0.105 | 0.24 | 0.53 |
| base_sec+ft_sec+rr | 0.007 | 0.037 | 0.025 | 0.047 | 0.20 | 0.56 |
| base_sec+rr | 0.007 | 0.035 | 0.012 | 0.037 | 0.12 | 0.59 |
| base_sec+ft_item | 0.007 | 0.037 | 0.037 | 0.059 | 0.20 | 0.50 |
| ft_item+base_dense | 0.005 | 0.030 | 0.039 | 0.064 | 0.20 | 0.50 |
| base_dense+rr | 0.005 | 0.030 | 0.014 | 0.043 | 0.08 | 0.59 |
| base_sec+ft_dense | 0.008 | 0.037 | 0.039 | 0.066 | 0.20 | 0.44 |
| ft_dense+base_dense | 0.006 | 0.031 | 0.041 | 0.068 | 0.20 | 0.44 |
| base_sec | 0.007 | 0.035 | 0.006 | 0.016 | 0.00 | 0.38 |
| base_dense | 0.004 | 0.029 | 0.014 | 0.037 | 0.00 | 0.34 |
| base_sec+base_dense | 0.005 | 0.032 | 0.006 | 0.018 | 0.00 | 0.34 |

