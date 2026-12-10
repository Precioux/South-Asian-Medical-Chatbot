# Hierarchical search: section step experiments

Section stage tuned on its own objective (true section among the 3, odd sections); inside the section fixed (ft-all + item rerank). chunk-ce = bge-reranker-v2-m3 on the top 20 chunks. Even sections.

| lang | section variant | params | sec@3 in_bank | sec@3 in_bank_nllb | sec@3 new_sealion | sec@3 new_nllb | success in_bank | success in_bank_nllb | success new_sealion | success new_nllb |
|---|---|---|---|---|---|---|---|---|---|---|
| vi | current | {"w": 0.0, "beta": 0.4, "gamma": 0.2, "lam": 1.0, "tau_off": 1.4155, "delta_s": 0.1, "rho": 0.0, "t_0.5": 1.44, "delta_0.5": 0.02, "t_0.2": 1.3, "delta_0.2": 0.16} | 0.988 | 0.947 | 0.971 | 0.916 | 0.972 | 0.907 | 0.971 | 0.918 |
| vi | sec-tuned | {"w": 0.0, "beta": 0.0, "gamma": 0.0, "lam": 0.5} | 0.988 | 0.951 | 0.967 | 0.914 | 0.972 | 0.911 | 0.967 | 0.916 |
| vi | topk | {"w": 0.3, "beta": 0.5, "gamma": 0.0, "lam": 0.5} | 0.987 | 0.945 | 0.973 | 0.928 | 0.972 | 0.906 | 0.973 | 0.928 |
| vi | sec-tuned + chunk-ce | {"w": 0.0, "beta": 0.0, "gamma": 0.0, "lam": 0.5, "rho_c": 0.1} | 0.990 | 0.955 | 0.982 | 0.951 | 0.974 | 0.915 | 0.982 | 0.953 |
| vi | topk + chunk-ce | {"w": 0.3, "beta": 0.5, "gamma": 0.0, "lam": 0.5, "rho_c": 0.1} | 0.987 | 0.947 | 0.988 | 0.945 | 0.971 | 0.908 | 0.988 | 0.945 |
| vi | chunk-ce only | {} | 0.933 | 0.884 | 0.955 | 0.914 | 0.917 | 0.846 | 0.961 | 0.918 |
