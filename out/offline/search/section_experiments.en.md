# Hierarchical search: section step experiments

Section stage tuned on its own objective (true section among the 3, odd sections); inside the section fixed (ft-all + item rerank). chunk-ce = bge-reranker-v2-m3 on the top 20 chunks. Even sections.

| lang | section variant | params | sec@3 in_bank | sec@3 in_bank_nllb | sec@3 new_sealion | sec@3 new_nllb | success in_bank | success in_bank_nllb | success new_sealion | success new_nllb |
|---|---|---|---|---|---|---|---|---|---|---|
| en | current | {"w": 0.0, "beta": 0.4, "gamma": 0.2, "lam": 0.5, "tau_off": 1.1572, "delta_s": 0.09, "rho": 0.0, "t_0.5": 1.48, "delta_0.5": 0.0, "t_0.2": 1.28, "delta_0.2": 0.16} | 0.987 | 0.926 | 0.961 | 0.908 | 0.973 | 0.882 | 0.961 | 0.910 |
| en | sec-tuned | {"w": 0.0, "beta": 0.2, "gamma": 0.2, "lam": 1.0} | 0.986 | 0.928 | 0.965 | 0.920 | 0.972 | 0.884 | 0.967 | 0.924 |
| en | topk | {"w": 0.3, "beta": 0.5, "gamma": 0.2, "lam": 0.5} | 0.982 | 0.920 | 0.969 | 0.920 | 0.968 | 0.874 | 0.969 | 0.922 |
| en | sec-tuned + chunk-ce | {"w": 0.0, "beta": 0.2, "gamma": 0.2, "lam": 1.0, "rho_c": 0.2} | 0.987 | 0.927 | 0.984 | 0.939 | 0.973 | 0.882 | 0.984 | 0.941 |
| en | topk + chunk-ce | {"w": 0.3, "beta": 0.5, "gamma": 0.2, "lam": 0.5, "rho_c": 0.2} | 0.984 | 0.921 | 0.990 | 0.934 | 0.970 | 0.875 | 0.990 | 0.936 |
| en | chunk-ce only | {} | 0.947 | 0.860 | 0.965 | 0.920 | 0.934 | 0.814 | 0.967 | 0.926 |
