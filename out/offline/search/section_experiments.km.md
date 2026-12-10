# Hierarchical search: section step experiments

Section stage tuned on its own objective (true section among the 3, odd sections); inside the section fixed (ft-all + item rerank). chunk-ce = bge-reranker-v2-m3 on the top 20 chunks. Even sections.

| lang | section variant | params | sec@3 in_bank | sec@3 in_bank_nllb | sec@3 new_sealion | sec@3 new_nllb | success in_bank | success in_bank_nllb | success new_sealion | success new_nllb |
|---|---|---|---|---|---|---|---|---|---|---|
| km | current | {"w": 0.1, "beta": 0.4, "gamma": 0.2, "lam": 1.0, "tau_off": 1.3902, "delta_s": 0.11, "rho": 0.0, "t_0.5": 1.54, "delta_0.5": 0.0, "t_0.2": 1.4, "delta_0.2": 0.2} | 0.986 | 0.848 | 0.963 | 0.787 | 0.962 | 0.768 | 0.963 | 0.791 |
| km | sec-tuned | {"w": 0.0, "beta": 0.2, "gamma": 0.2, "lam": 1.0} | 0.983 | 0.853 | 0.963 | 0.779 | 0.960 | 0.771 | 0.963 | 0.785 |
| km | topk | {"w": 0.3, "beta": 0.5, "gamma": 0.0, "lam": 0.5} | 0.984 | 0.844 | 0.965 | 0.793 | 0.960 | 0.763 | 0.965 | 0.801 |
| km | sec-tuned + chunk-ce | {"w": 0.0, "beta": 0.2, "gamma": 0.2, "lam": 1.0, "rho_c": 0.2} | 0.984 | 0.851 | 0.969 | 0.809 | 0.960 | 0.770 | 0.971 | 0.818 |
| km | topk + chunk-ce | {"w": 0.3, "beta": 0.5, "gamma": 0.0, "lam": 0.5, "rho_c": 0.2} | 0.984 | 0.848 | 0.973 | 0.814 | 0.960 | 0.766 | 0.973 | 0.820 |
| km | chunk-ce only | {} | 0.923 | 0.769 | 0.953 | 0.766 | 0.900 | 0.697 | 0.955 | 0.777 |
