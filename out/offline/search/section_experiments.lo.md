# Hierarchical search: section step experiments

Section stage tuned on its own objective (true section among the 3, odd sections); inside the section fixed (ft-all + item rerank). chunk-ce = bge-reranker-v2-m3 on the top 20 chunks. Even sections.

| lang | section variant | params | sec@3 in_bank | sec@3 in_bank_nllb | sec@3 new_sealion | sec@3 new_nllb | success in_bank | success in_bank_nllb | success new_sealion | success new_nllb |
|---|---|---|---|---|---|---|---|---|---|---|
| lo | current | {"w": 0.0, "beta": 0.4, "gamma": 0.2, "lam": 1.0, "tau_off": 1.4184, "delta_s": 0.09, "rho": 0.0, "t_0.5": 9.0, "delta_0.5": 0.0, "t_0.2": 1.32, "delta_0.2": 0.12} | 0.983 | 0.888 | 0.943 | 0.855 | 0.959 | 0.834 | 0.945 | 0.857 |
| lo | sec-tuned | {"w": 0.3, "beta": 0.0, "gamma": 0.0, "lam": 2.0} | 0.984 | 0.895 | 0.967 | 0.873 | 0.960 | 0.837 | 0.969 | 0.881 |
| lo | topk | {"w": 0.3, "beta": 0.2, "gamma": 0.2, "lam": 0.5} | 0.979 | 0.886 | 0.963 | 0.865 | 0.955 | 0.829 | 0.963 | 0.871 |
| lo | sec-tuned + chunk-ce | {"w": 0.3, "beta": 0.0, "gamma": 0.0, "lam": 2.0, "rho_c": 0.2} | 0.985 | 0.892 | 0.975 | 0.883 | 0.960 | 0.835 | 0.980 | 0.891 |
| lo | topk + chunk-ce | {"w": 0.3, "beta": 0.2, "gamma": 0.2, "lam": 0.5, "rho_c": 0.2} | 0.981 | 0.890 | 0.975 | 0.889 | 0.956 | 0.832 | 0.980 | 0.895 |
| lo | chunk-ce only | {} | 0.922 | 0.815 | 0.951 | 0.855 | 0.898 | 0.760 | 0.957 | 0.867 |
