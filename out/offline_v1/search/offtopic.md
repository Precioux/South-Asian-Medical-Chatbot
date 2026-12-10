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

Classifier: held-out synthetic out-of-scope questions rejected (default 0.5 cut): 0.920

## en

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_item+clf | 0.011 | 0.033 | 0.023 | 0.045 | 0.52 | 0.75 |
| ft_sec+clf | 0.012 | 0.036 | 0.022 | 0.056 | 0.48 | 0.75 |
| clf+ft_sec+rr | 0.010 | 0.037 | 0.023 | 0.053 | 0.44 | 0.75 |
| ft_dense+clf | 0.011 | 0.032 | 0.027 | 0.053 | 0.44 | 0.72 |
| base_dense+clf | 0.013 | 0.034 | 0.016 | 0.036 | 0.40 | 0.72 |
| rr+clf | 0.011 | 0.032 | 0.010 | 0.038 | 0.28 | 0.81 |
| ft_sec | 0.010 | 0.044 | 0.046 | 0.074 | 0.40 | 0.62 |
| ft_sec+ft_dense | 0.011 | 0.044 | 0.052 | 0.085 | 0.36 | 0.66 |
| ft_sec+rr | 0.009 | 0.044 | 0.030 | 0.065 | 0.32 | 0.69 |
| rr | 0.006 | 0.044 | 0.014 | 0.042 | 0.28 | 0.72 |
| ft_dense+rr | 0.009 | 0.042 | 0.045 | 0.071 | 0.28 | 0.72 |
| ft_item | 0.010 | 0.043 | 0.042 | 0.074 | 0.36 | 0.62 |
| ft_dense | 0.012 | 0.045 | 0.069 | 0.091 | 0.36 | 0.62 |
| ft_sec+ft_item | 0.011 | 0.048 | 0.046 | 0.074 | 0.36 | 0.62 |
| ft_item+ft_dense | 0.012 | 0.044 | 0.061 | 0.088 | 0.32 | 0.62 |
| ft_dense+base_dense | 0.011 | 0.041 | 0.048 | 0.071 | 0.32 | 0.62 |
| ft_item+rr | 0.009 | 0.042 | 0.030 | 0.061 | 0.28 | 0.66 |
| base_sec+ft_sec | 0.010 | 0.047 | 0.027 | 0.061 | 0.32 | 0.59 |
| ft_sec+base_dense | 0.010 | 0.044 | 0.033 | 0.065 | 0.32 | 0.59 |
| ft_item+base_dense | 0.011 | 0.044 | 0.032 | 0.062 | 0.32 | 0.59 |
| clf | 0.012 | 0.018 | 0.010 | 0.023 | 0.28 | 0.62 |
| base_sec+clf | 0.013 | 0.037 | 0.012 | 0.027 | 0.28 | 0.62 |
| base_sec+ft_sec+rr | 0.009 | 0.047 | 0.030 | 0.066 | 0.24 | 0.66 |
| base_sec+ft_item | 0.010 | 0.047 | 0.029 | 0.055 | 0.28 | 0.59 |
| base_dense+rr | 0.009 | 0.041 | 0.023 | 0.046 | 0.20 | 0.66 |
| base_sec+ft_dense | 0.010 | 0.045 | 0.043 | 0.063 | 0.24 | 0.59 |
| base_dense | 0.011 | 0.044 | 0.032 | 0.052 | 0.20 | 0.59 |
| base_sec+rr | 0.009 | 0.045 | 0.019 | 0.040 | 0.04 | 0.69 |
| base_sec+base_dense | 0.013 | 0.042 | 0.026 | 0.042 | 0.16 | 0.47 |
| base_sec | 0.009 | 0.038 | 0.012 | 0.026 | 0.04 | 0.47 |

## km

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| clf | 0.019 | 0.018 | 0.022 | 0.016 | 0.32 | 0.56 |
| ft_sec+clf | 0.009 | 0.019 | 0.017 | 0.049 | 0.28 | 0.53 |
| ft_dense+clf | 0.008 | 0.016 | 0.014 | 0.049 | 0.28 | 0.53 |
| ft_item+clf | 0.010 | 0.018 | 0.017 | 0.053 | 0.24 | 0.53 |
| base_sec+clf | 0.007 | 0.020 | 0.013 | 0.039 | 0.20 | 0.53 |
| rr+clf | 0.009 | 0.016 | 0.014 | 0.019 | 0.20 | 0.53 |
| base_dense+clf | 0.009 | 0.020 | 0.014 | 0.039 | 0.20 | 0.50 |
| clf+ft_sec+rr | 0.007 | 0.020 | 0.010 | 0.039 | 0.24 | 0.44 |
| ft_sec | 0.005 | 0.036 | 0.027 | 0.101 | 0.24 | 0.34 |
| ft_sec+ft_item | 0.005 | 0.034 | 0.030 | 0.100 | 0.24 | 0.34 |
| ft_sec+ft_dense | 0.005 | 0.033 | 0.030 | 0.092 | 0.24 | 0.34 |
| ft_item | 0.005 | 0.035 | 0.026 | 0.101 | 0.12 | 0.38 |
| ft_sec+rr | 0.005 | 0.031 | 0.019 | 0.075 | 0.12 | 0.34 |
| ft_item+ft_dense | 0.006 | 0.032 | 0.029 | 0.098 | 0.12 | 0.34 |
| ft_item+rr | 0.005 | 0.034 | 0.017 | 0.074 | 0.12 | 0.34 |
| ft_dense+rr | 0.005 | 0.030 | 0.022 | 0.063 | 0.12 | 0.31 |
| base_sec+ft_sec+rr | 0.004 | 0.033 | 0.014 | 0.055 | 0.12 | 0.31 |
| ft_dense | 0.006 | 0.032 | 0.030 | 0.098 | 0.08 | 0.34 |
| base_sec+ft_sec | 0.005 | 0.034 | 0.019 | 0.071 | 0.08 | 0.31 |
| base_sec+ft_item | 0.005 | 0.038 | 0.019 | 0.079 | 0.08 | 0.31 |
| ft_item+base_dense | 0.006 | 0.037 | 0.022 | 0.087 | 0.08 | 0.31 |
| ft_sec+base_dense | 0.005 | 0.034 | 0.022 | 0.075 | 0.08 | 0.28 |
| rr | 0.005 | 0.034 | 0.004 | 0.043 | 0.08 | 0.25 |
| base_sec+ft_dense | 0.005 | 0.035 | 0.022 | 0.059 | 0.08 | 0.25 |
| ft_dense+base_dense | 0.005 | 0.033 | 0.025 | 0.066 | 0.08 | 0.22 |
| base_sec+rr | 0.004 | 0.033 | 0.004 | 0.042 | 0.04 | 0.22 |
| base_dense+rr | 0.004 | 0.031 | 0.007 | 0.046 | 0.04 | 0.22 |
| base_dense | 0.005 | 0.034 | 0.010 | 0.062 | 0.08 | 0.06 |
| base_sec+base_dense | 0.005 | 0.036 | 0.007 | 0.049 | 0.04 | 0.09 |
| base_sec | 0.005 | 0.036 | 0.006 | 0.046 | 0.00 | 0.12 |

## lo

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.010 | 0.035 | 0.032 | 0.052 | 0.36 | 0.75 |
| ft_item+clf | 0.010 | 0.036 | 0.040 | 0.052 | 0.32 | 0.75 |
| ft_dense+clf | 0.010 | 0.031 | 0.033 | 0.045 | 0.32 | 0.75 |
| clf | 0.021 | 0.025 | 0.019 | 0.013 | 0.36 | 0.69 |
| clf+ft_sec+rr | 0.009 | 0.035 | 0.023 | 0.039 | 0.28 | 0.75 |
| ft_sec | 0.009 | 0.042 | 0.043 | 0.079 | 0.32 | 0.62 |
| ft_sec+ft_dense | 0.009 | 0.047 | 0.058 | 0.098 | 0.36 | 0.56 |
| rr+clf | 0.010 | 0.029 | 0.013 | 0.017 | 0.20 | 0.69 |
| ft_sec+ft_item | 0.009 | 0.046 | 0.053 | 0.094 | 0.32 | 0.56 |
| base_sec+clf | 0.011 | 0.034 | 0.016 | 0.022 | 0.20 | 0.66 |
| base_dense+clf | 0.010 | 0.034 | 0.020 | 0.032 | 0.20 | 0.62 |
| ft_sec+rr | 0.006 | 0.039 | 0.029 | 0.058 | 0.20 | 0.56 |
| ft_dense | 0.008 | 0.038 | 0.052 | 0.104 | 0.20 | 0.53 |
| base_sec+ft_sec | 0.007 | 0.043 | 0.032 | 0.066 | 0.20 | 0.53 |
| ft_sec+base_dense | 0.006 | 0.045 | 0.038 | 0.078 | 0.20 | 0.53 |
| ft_item | 0.006 | 0.047 | 0.051 | 0.097 | 0.20 | 0.50 |
| base_sec+ft_sec+rr | 0.006 | 0.042 | 0.026 | 0.049 | 0.16 | 0.53 |
| ft_item+ft_dense | 0.006 | 0.044 | 0.058 | 0.100 | 0.20 | 0.47 |
| ft_item+rr | 0.006 | 0.041 | 0.040 | 0.063 | 0.12 | 0.53 |
| ft_dense+rr | 0.007 | 0.036 | 0.035 | 0.055 | 0.12 | 0.53 |
| base_sec+ft_item | 0.007 | 0.044 | 0.039 | 0.066 | 0.12 | 0.44 |
| ft_item+base_dense | 0.006 | 0.045 | 0.045 | 0.081 | 0.12 | 0.44 |
| ft_dense+base_dense | 0.007 | 0.046 | 0.042 | 0.076 | 0.12 | 0.44 |
| base_sec+ft_dense | 0.008 | 0.040 | 0.033 | 0.061 | 0.12 | 0.41 |
| rr | 0.009 | 0.038 | 0.017 | 0.026 | 0.00 | 0.47 |
| base_sec+rr | 0.008 | 0.040 | 0.014 | 0.033 | 0.00 | 0.47 |
| base_dense+rr | 0.007 | 0.042 | 0.017 | 0.046 | 0.00 | 0.44 |
| base_dense | 0.008 | 0.042 | 0.026 | 0.056 | 0.12 | 0.28 |
| base_sec+base_dense | 0.010 | 0.044 | 0.020 | 0.048 | 0.04 | 0.25 |
| base_sec | 0.009 | 0.036 | 0.014 | 0.027 | 0.00 | 0.28 |

## vi

| gate | in-bank rejected | in-bank NLLB | NEW rejected | NEW NLLB | expert (paediatric) rejected | off-topic rejected |
|---|---|---|---|---|---|---|
| ft_sec+clf | 0.016 | 0.035 | 0.036 | 0.071 | 0.48 | 0.75 |
| ft_dense+clf | 0.016 | 0.033 | 0.046 | 0.079 | 0.48 | 0.72 |
| clf+ft_sec+rr | 0.012 | 0.037 | 0.030 | 0.071 | 0.40 | 0.78 |
| ft_item+clf | 0.014 | 0.034 | 0.035 | 0.072 | 0.40 | 0.75 |
| ft_sec | 0.011 | 0.041 | 0.049 | 0.100 | 0.40 | 0.69 |
| ft_sec+rr | 0.010 | 0.042 | 0.029 | 0.081 | 0.36 | 0.72 |
| rr+clf | 0.012 | 0.030 | 0.019 | 0.038 | 0.32 | 0.75 |
| ft_item | 0.010 | 0.037 | 0.051 | 0.100 | 0.36 | 0.66 |
| ft_sec+ft_item | 0.010 | 0.039 | 0.051 | 0.101 | 0.36 | 0.66 |
| ft_sec+ft_dense | 0.010 | 0.037 | 0.052 | 0.091 | 0.36 | 0.66 |
| ft_dense | 0.011 | 0.037 | 0.065 | 0.110 | 0.36 | 0.62 |
| ft_item+ft_dense | 0.010 | 0.036 | 0.051 | 0.105 | 0.32 | 0.66 |
| ft_dense+rr | 0.010 | 0.041 | 0.039 | 0.091 | 0.32 | 0.66 |
| ft_item+rr | 0.010 | 0.043 | 0.035 | 0.089 | 0.28 | 0.69 |
| clf | 0.017 | 0.017 | 0.023 | 0.022 | 0.36 | 0.56 |
| base_sec+ft_sec | 0.010 | 0.042 | 0.030 | 0.075 | 0.28 | 0.62 |
| base_sec+clf | 0.013 | 0.034 | 0.017 | 0.032 | 0.28 | 0.62 |
| ft_sec+base_dense | 0.010 | 0.047 | 0.032 | 0.082 | 0.28 | 0.62 |
| base_dense+clf | 0.014 | 0.040 | 0.020 | 0.046 | 0.28 | 0.62 |
| base_sec+ft_sec+rr | 0.009 | 0.042 | 0.029 | 0.069 | 0.20 | 0.66 |
| base_sec+ft_item | 0.009 | 0.043 | 0.036 | 0.084 | 0.20 | 0.59 |
| ft_item+base_dense | 0.010 | 0.048 | 0.038 | 0.092 | 0.20 | 0.59 |
| ft_dense+base_dense | 0.010 | 0.045 | 0.042 | 0.091 | 0.24 | 0.53 |
| rr | 0.006 | 0.036 | 0.012 | 0.043 | 0.12 | 0.62 |
| base_sec+ft_dense | 0.010 | 0.041 | 0.042 | 0.085 | 0.24 | 0.50 |
| base_sec+rr | 0.009 | 0.040 | 0.013 | 0.046 | 0.08 | 0.59 |
| base_dense+rr | 0.008 | 0.045 | 0.014 | 0.055 | 0.08 | 0.59 |
| base_dense | 0.007 | 0.047 | 0.013 | 0.062 | 0.08 | 0.41 |
| base_sec | 0.009 | 0.040 | 0.012 | 0.030 | 0.00 | 0.38 |
| base_sec+base_dense | 0.008 | 0.042 | 0.010 | 0.045 | 0.00 | 0.38 |

