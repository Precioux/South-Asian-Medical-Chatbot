# Offline search: leakage-free evaluation

Test half = even sections; every weight and threshold tuned on odd sections. Flow numbers at p_new = 0.5 (share of questions with no stored twin). `direct WRONG` is the share of all queries of that kind that get a wrong stored answer directly (the harmful outcome); suggestions always end with "None of these" -> section page.

## App design: success

Base BGE-M3 shows 3 sections; the health worker picks the true section if it is among them; inside it the top 3 stored questions with different answers are shown, then "None of these" -> the section page. **Success**: if the bank holds the answer (in_bank kinds), the true section is among the 3 AND a right answer is among the 3 questions; if it does not (NEW kinds: no stored twin), the true section is among the 3 (or an equivalent stored answer is shown). `in_bank gated` = in_bank success that the off-topic gate (section score) also lets through. Test half (even sections), rerank_qa variant.

| setup | lang | in_bank | in_bank_nllb | new_sealion | new_nllb | in_bank gated |
|---|---|---|---|---|---|---|
| base | en | 0.944 | 0.844 | 0.961 | 0.908 | 0.941 |
| base | km | 0.926 | 0.691 | 0.963 | 0.787 | 0.925 |
| base | lo | 0.927 | 0.751 | 0.943 | 0.855 | 0.923 |
| base | vi | 0.945 | 0.857 | 0.971 | 0.916 | 0.941 |
| ft-all | en | 0.973 | 0.891 | 0.887 | 0.846 | 0.971 |
| ft-all | km | 0.961 | 0.799 | 0.881 | 0.742 | 0.959 |
| ft-all | lo | 0.953 | 0.855 | 0.881 | 0.795 | 0.948 |
| ft-all | vi | 0.969 | 0.910 | 0.893 | 0.850 | 0.963 |
| split-ft-all | en | 0.973 | 0.882 | 0.961 | 0.908 | 0.969 |
| split-ft-all | km | 0.962 | 0.768 | 0.963 | 0.787 | 0.962 |
| split-ft-all | lo | 0.959 | 0.834 | 0.943 | 0.855 | 0.954 |
| split-ft-all | vi | 0.972 | 0.907 | 0.971 | 0.916 | 0.967 |
| split-ft-odd | en | 0.968 | 0.873 | 0.961 | 0.908 | 0.963 |
| split-ft-odd | km | 0.960 | 0.756 | 0.963 | 0.787 | 0.959 |
| split-ft-odd | lo | 0.951 | 0.817 | 0.943 | 0.855 | 0.946 |
| split-ft-odd | vi | 0.968 | 0.898 | 0.971 | 0.916 | 0.963 |

## base

| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | direct right | direct WRONG | suggest hit@2 | none -> page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| en | norerank | in_bank | 0.765 | 0.923 | 0.987 | 0.807 | 0.904 | 0.001 | 0.000 | 0.893 | 0.091 |
| en | norerank | in_bank_nllb | 0.626 | 0.820 | 0.926 | 0.689 | 0.791 | 0.001 | 0.000 | 0.767 | 0.153 |
| en | norerank | new_sealion | 0.084 | 0.830 | 0.961 | 0.080 | 0.090 | 0.000 | 0.000 | 0.094 | 0.875 |
| en | norerank | new_nllb | 0.064 | 0.750 | 0.908 | 0.066 | 0.080 | 0.000 | 0.000 | 0.086 | 0.824 |
| en | norerank | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| en | rerank_q | in_bank | 0.765 | 0.923 | 0.987 | 0.866 | 0.928 | 0.000 | 0.000 | 0.915 | 0.069 |
| en | rerank_q | in_bank_nllb | 0.626 | 0.820 | 0.926 | 0.752 | 0.822 | 0.000 | 0.000 | 0.797 | 0.124 |
| en | rerank_q | new_sealion | 0.084 | 0.830 | 0.961 | 0.078 | 0.090 | 0.000 | 0.000 | 0.096 | 0.873 |
| en | rerank_q | new_nllb | 0.064 | 0.750 | 0.908 | 0.066 | 0.080 | 0.000 | 0.000 | 0.088 | 0.822 |
| en | rerank_q | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| en | rerank_qa | in_bank | 0.765 | 0.923 | 0.987 | 0.872 | 0.932 | 0.000 | 0.000 | 0.920 | 0.064 |
| en | rerank_qa | in_bank_nllb | 0.626 | 0.820 | 0.926 | 0.749 | 0.825 | 0.000 | 0.000 | 0.801 | 0.120 |
| en | rerank_qa | new_sealion | 0.084 | 0.830 | 0.961 | 0.082 | 0.090 | 0.000 | 0.000 | 0.094 | 0.875 |
| en | rerank_qa | new_nllb | 0.064 | 0.750 | 0.908 | 0.068 | 0.082 | 0.000 | 0.000 | 0.088 | 0.822 |
| en | rerank_qa | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| km | norerank | in_bank | 0.773 | 0.935 | 0.986 | 0.801 | 0.887 | 0.003 | 0.000 | 0.878 | 0.106 |
| km | norerank | in_bank_nllb | 0.452 | 0.704 | 0.848 | 0.531 | 0.625 | 0.000 | 0.000 | 0.606 | 0.244 |
| km | norerank | new_sealion | 0.080 | 0.883 | 0.963 | 0.078 | 0.092 | 0.000 | 0.000 | 0.094 | 0.865 |
| km | norerank | new_nllb | 0.061 | 0.623 | 0.787 | 0.064 | 0.076 | 0.000 | 0.000 | 0.078 | 0.717 |
| km | norerank | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| km | rerank_q | in_bank | 0.773 | 0.935 | 0.986 | 0.843 | 0.903 | 0.000 | 0.000 | 0.894 | 0.092 |
| km | rerank_q | in_bank_nllb | 0.452 | 0.704 | 0.848 | 0.588 | 0.660 | 0.000 | 0.000 | 0.639 | 0.211 |
| km | rerank_q | new_sealion | 0.080 | 0.883 | 0.963 | 0.072 | 0.088 | 0.000 | 0.000 | 0.090 | 0.869 |
| km | rerank_q | new_nllb | 0.061 | 0.623 | 0.787 | 0.061 | 0.076 | 0.000 | 0.000 | 0.078 | 0.717 |
| km | rerank_q | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| km | rerank_qa | in_bank | 0.773 | 0.935 | 0.986 | 0.862 | 0.912 | 0.000 | 0.000 | 0.904 | 0.082 |
| km | rerank_qa | in_bank_nllb | 0.452 | 0.704 | 0.848 | 0.589 | 0.670 | 0.000 | 0.000 | 0.647 | 0.202 |
| km | rerank_qa | new_sealion | 0.080 | 0.883 | 0.963 | 0.078 | 0.088 | 0.000 | 0.000 | 0.090 | 0.869 |
| km | rerank_qa | new_nllb | 0.061 | 0.623 | 0.787 | 0.061 | 0.074 | 0.000 | 0.000 | 0.076 | 0.719 |
| km | rerank_qa | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| lo | norerank | in_bank | 0.749 | 0.912 | 0.983 | 0.784 | 0.873 | 0.000 | 0.000 | 0.861 | 0.121 |
| lo | norerank | in_bank_nllb | 0.494 | 0.721 | 0.888 | 0.576 | 0.681 | 0.000 | 0.000 | 0.648 | 0.234 |
| lo | norerank | new_sealion | 0.072 | 0.863 | 0.943 | 0.068 | 0.088 | 0.000 | 0.000 | 0.092 | 0.850 |
| lo | norerank | new_nllb | 0.057 | 0.668 | 0.855 | 0.059 | 0.080 | 0.000 | 0.000 | 0.076 | 0.795 |
| lo | norerank | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| lo | rerank_q | in_bank | 0.749 | 0.912 | 0.983 | 0.835 | 0.896 | 0.000 | 0.000 | 0.882 | 0.099 |
| lo | rerank_q | in_bank_nllb | 0.494 | 0.721 | 0.888 | 0.637 | 0.721 | 0.000 | 0.000 | 0.685 | 0.197 |
| lo | rerank_q | new_sealion | 0.072 | 0.863 | 0.943 | 0.072 | 0.088 | 0.000 | 0.000 | 0.092 | 0.850 |
| lo | rerank_q | new_nllb | 0.057 | 0.668 | 0.855 | 0.072 | 0.086 | 0.000 | 0.000 | 0.088 | 0.783 |
| lo | rerank_q | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| lo | rerank_qa | in_bank | 0.749 | 0.912 | 0.983 | 0.849 | 0.913 | 0.000 | 0.000 | 0.898 | 0.084 |
| lo | rerank_qa | in_bank_nllb | 0.494 | 0.721 | 0.888 | 0.649 | 0.727 | 0.000 | 0.000 | 0.691 | 0.191 |
| lo | rerank_qa | new_sealion | 0.072 | 0.863 | 0.943 | 0.074 | 0.084 | 0.000 | 0.000 | 0.088 | 0.855 |
| lo | rerank_qa | new_nllb | 0.057 | 0.668 | 0.855 | 0.070 | 0.086 | 0.000 | 0.000 | 0.084 | 0.787 |
| lo | rerank_qa | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| vi | norerank | in_bank | 0.776 | 0.926 | 0.988 | 0.812 | 0.900 | 0.017 | 0.001 | 0.869 | 0.099 |
| vi | norerank | in_bank_nllb | 0.630 | 0.833 | 0.947 | 0.689 | 0.792 | 0.004 | 0.000 | 0.763 | 0.162 |
| vi | norerank | new_sealion | 0.072 | 0.846 | 0.971 | 0.072 | 0.092 | 0.004 | 0.000 | 0.090 | 0.879 |
| vi | norerank | new_nllb | 0.068 | 0.766 | 0.916 | 0.070 | 0.086 | 0.000 | 0.000 | 0.090 | 0.826 |
| vi | norerank | negatives | | | | | | off-topic 0.211 | 0.000 | | |
| vi | rerank_q | in_bank | 0.776 | 0.926 | 0.988 | 0.870 | 0.922 | 0.000 | 0.000 | 0.905 | 0.080 |
| vi | rerank_q | in_bank_nllb | 0.630 | 0.833 | 0.947 | 0.750 | 0.824 | 0.000 | 0.000 | 0.797 | 0.132 |
| vi | rerank_q | new_sealion | 0.072 | 0.846 | 0.971 | 0.074 | 0.090 | 0.000 | 0.000 | 0.092 | 0.881 |
| vi | rerank_q | new_nllb | 0.068 | 0.766 | 0.916 | 0.070 | 0.084 | 0.000 | 0.000 | 0.088 | 0.828 |
| vi | rerank_q | negatives | | | | | | off-topic 0.211 | 0.000 | | |
| vi | rerank_qa | in_bank | 0.776 | 0.926 | 0.988 | 0.874 | 0.933 | 0.000 | 0.000 | 0.917 | 0.069 |
| vi | rerank_qa | in_bank_nllb | 0.630 | 0.833 | 0.947 | 0.758 | 0.835 | 0.000 | 0.000 | 0.807 | 0.122 |
| vi | rerank_qa | new_sealion | 0.072 | 0.846 | 0.971 | 0.084 | 0.094 | 0.000 | 0.000 | 0.096 | 0.877 |
| vi | rerank_qa | new_nllb | 0.068 | 0.766 | 0.916 | 0.072 | 0.088 | 0.000 | 0.000 | 0.092 | 0.824 |
| vi | rerank_qa | negatives | | | | | | off-topic 0.211 | 0.000 | | |

## ft-odd

| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | direct right | direct WRONG | suggest hit@2 | none -> page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| en | norerank | in_bank | 0.823 | 0.915 | 0.986 | 0.872 | 0.944 | 0.033 | 0.002 | 0.894 | 0.058 |
| en | norerank | in_bank_nllb | 0.702 | 0.824 | 0.935 | 0.771 | 0.852 | 0.019 | 0.001 | 0.800 | 0.106 |
| en | norerank | new_sealion | 0.086 | 0.703 | 0.900 | 0.078 | 0.094 | 0.000 | 0.002 | 0.105 | 0.811 |
| en | norerank | new_nllb | 0.078 | 0.650 | 0.861 | 0.072 | 0.086 | 0.000 | 0.000 | 0.092 | 0.775 |
| en | norerank | negatives | | | | | | off-topic 0.439 | 0.000 | | |
| en | rerank_q | in_bank | 0.823 | 0.915 | 0.986 | 0.891 | 0.951 | 0.000 | 0.000 | 0.935 | 0.052 |
| en | rerank_q | in_bank_nllb | 0.702 | 0.824 | 0.935 | 0.789 | 0.857 | 0.000 | 0.000 | 0.826 | 0.100 |
| en | rerank_q | new_sealion | 0.086 | 0.703 | 0.900 | 0.080 | 0.088 | 0.000 | 0.000 | 0.098 | 0.820 |
| en | rerank_q | new_nllb | 0.078 | 0.650 | 0.861 | 0.070 | 0.078 | 0.000 | 0.000 | 0.084 | 0.783 |
| en | rerank_q | negatives | | | | | | off-topic 0.439 | 0.000 | | |
| en | rerank_qa | in_bank | 0.823 | 0.915 | 0.986 | 0.893 | 0.959 | 0.002 | 0.000 | 0.939 | 0.045 |
| en | rerank_qa | in_bank_nllb | 0.702 | 0.824 | 0.935 | 0.792 | 0.864 | 0.001 | 0.000 | 0.831 | 0.094 |
| en | rerank_qa | new_sealion | 0.086 | 0.703 | 0.900 | 0.084 | 0.092 | 0.000 | 0.000 | 0.102 | 0.816 |
| en | rerank_qa | new_nllb | 0.078 | 0.650 | 0.861 | 0.068 | 0.080 | 0.000 | 0.000 | 0.086 | 0.781 |
| en | rerank_qa | negatives | | | | | | off-topic 0.439 | 0.000 | | |
| km | norerank | in_bank | 0.812 | 0.925 | 0.982 | 0.845 | 0.929 | 0.009 | 0.000 | 0.909 | 0.064 |
| km | norerank | in_bank_nllb | 0.539 | 0.710 | 0.858 | 0.630 | 0.724 | 0.000 | 0.000 | 0.691 | 0.160 |
| km | norerank | new_sealion | 0.086 | 0.748 | 0.908 | 0.082 | 0.094 | 0.000 | 0.000 | 0.102 | 0.799 |
| km | norerank | new_nllb | 0.068 | 0.541 | 0.734 | 0.066 | 0.076 | 0.000 | 0.000 | 0.078 | 0.641 |
| km | norerank | negatives | | | | | | off-topic 0.316 | 0.000 | | |
| km | rerank_q | in_bank | 0.812 | 0.925 | 0.982 | 0.868 | 0.937 | 0.009 | 0.000 | 0.917 | 0.057 |
| km | rerank_q | in_bank_nllb | 0.539 | 0.710 | 0.858 | 0.654 | 0.737 | 0.000 | 0.000 | 0.703 | 0.148 |
| km | rerank_q | new_sealion | 0.086 | 0.748 | 0.908 | 0.082 | 0.094 | 0.000 | 0.000 | 0.102 | 0.799 |
| km | rerank_q | new_nllb | 0.068 | 0.541 | 0.734 | 0.064 | 0.078 | 0.000 | 0.000 | 0.078 | 0.641 |
| km | rerank_q | negatives | | | | | | off-topic 0.316 | 0.000 | | |
| km | rerank_qa | in_bank | 0.812 | 0.925 | 0.982 | 0.882 | 0.943 | 0.009 | 0.000 | 0.922 | 0.052 |
| km | rerank_qa | in_bank_nllb | 0.539 | 0.710 | 0.858 | 0.655 | 0.743 | 0.000 | 0.000 | 0.710 | 0.142 |
| km | rerank_qa | new_sealion | 0.086 | 0.748 | 0.908 | 0.084 | 0.092 | 0.000 | 0.000 | 0.100 | 0.801 |
| km | rerank_qa | new_nllb | 0.068 | 0.541 | 0.734 | 0.066 | 0.074 | 0.000 | 0.000 | 0.074 | 0.645 |
| km | rerank_qa | negatives | | | | | | off-topic 0.316 | 0.000 | | |
| lo | norerank | in_bank | 0.782 | 0.886 | 0.972 | 0.840 | 0.916 | 0.060 | 0.000 | 0.838 | 0.069 |
| lo | norerank | in_bank_nllb | 0.602 | 0.737 | 0.895 | 0.695 | 0.791 | 0.011 | 0.000 | 0.734 | 0.134 |
| lo | norerank | new_sealion | 0.080 | 0.693 | 0.871 | 0.078 | 0.084 | 0.002 | 0.000 | 0.088 | 0.760 |
| lo | norerank | new_nllb | 0.064 | 0.541 | 0.789 | 0.066 | 0.078 | 0.002 | 0.000 | 0.082 | 0.684 |
| lo | norerank | negatives | | | | | | off-topic 0.386 | 0.000 | | |
| lo | rerank_q | in_bank | 0.782 | 0.886 | 0.972 | 0.862 | 0.923 | 0.004 | 0.000 | 0.901 | 0.062 |
| lo | rerank_q | in_bank_nllb | 0.602 | 0.737 | 0.895 | 0.714 | 0.799 | 0.001 | 0.000 | 0.753 | 0.125 |
| lo | rerank_q | new_sealion | 0.080 | 0.693 | 0.871 | 0.078 | 0.084 | 0.000 | 0.000 | 0.090 | 0.760 |
| lo | rerank_q | new_nllb | 0.064 | 0.541 | 0.789 | 0.070 | 0.082 | 0.000 | 0.000 | 0.088 | 0.680 |
| lo | rerank_q | negatives | | | | | | off-topic 0.386 | 0.000 | | |
| lo | rerank_qa | in_bank | 0.782 | 0.886 | 0.972 | 0.869 | 0.928 | 0.004 | 0.000 | 0.905 | 0.058 |
| lo | rerank_qa | in_bank_nllb | 0.602 | 0.737 | 0.895 | 0.715 | 0.798 | 0.001 | 0.000 | 0.751 | 0.127 |
| lo | rerank_qa | new_sealion | 0.080 | 0.693 | 0.871 | 0.078 | 0.084 | 0.000 | 0.000 | 0.090 | 0.760 |
| lo | rerank_qa | new_nllb | 0.064 | 0.541 | 0.789 | 0.068 | 0.084 | 0.000 | 0.000 | 0.090 | 0.678 |
| lo | rerank_qa | negatives | | | | | | off-topic 0.386 | 0.000 | | |
| vi | norerank | in_bank | 0.810 | 0.907 | 0.978 | 0.860 | 0.936 | 0.026 | 0.001 | 0.893 | 0.055 |
| vi | norerank | in_bank_nllb | 0.696 | 0.828 | 0.940 | 0.768 | 0.861 | 0.011 | 0.000 | 0.823 | 0.092 |
| vi | norerank | new_sealion | 0.082 | 0.674 | 0.879 | 0.076 | 0.090 | 0.002 | 0.002 | 0.092 | 0.781 |
| vi | norerank | new_nllb | 0.080 | 0.635 | 0.846 | 0.072 | 0.086 | 0.000 | 0.000 | 0.092 | 0.740 |
| vi | norerank | negatives | | | | | | off-topic 0.474 | 0.000 | | |
| vi | rerank_q | in_bank | 0.810 | 0.907 | 0.978 | 0.878 | 0.944 | 0.026 | 0.001 | 0.900 | 0.048 |
| vi | rerank_q | in_bank_nllb | 0.696 | 0.828 | 0.940 | 0.801 | 0.877 | 0.011 | 0.000 | 0.839 | 0.076 |
| vi | rerank_q | new_sealion | 0.082 | 0.674 | 0.879 | 0.082 | 0.092 | 0.002 | 0.002 | 0.094 | 0.779 |
| vi | rerank_q | new_nllb | 0.080 | 0.635 | 0.846 | 0.074 | 0.088 | 0.000 | 0.000 | 0.094 | 0.738 |
| vi | rerank_q | negatives | | | | | | off-topic 0.474 | 0.000 | | |
| vi | rerank_qa | in_bank | 0.810 | 0.907 | 0.978 | 0.891 | 0.948 | 0.000 | 0.000 | 0.930 | 0.044 |
| vi | rerank_qa | in_bank_nllb | 0.696 | 0.828 | 0.940 | 0.801 | 0.878 | 0.000 | 0.000 | 0.851 | 0.076 |
| vi | rerank_qa | new_sealion | 0.082 | 0.674 | 0.879 | 0.088 | 0.092 | 0.000 | 0.000 | 0.096 | 0.781 |
| vi | rerank_qa | new_nllb | 0.080 | 0.635 | 0.846 | 0.078 | 0.090 | 0.000 | 0.000 | 0.096 | 0.736 |
| vi | rerank_qa | negatives | | | | | | off-topic 0.474 | 0.000 | | |

## ft-all

| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | direct right | direct WRONG | suggest hit@2 | none -> page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| en | norerank | in_bank | 0.844 | 0.927 | 0.986 | 0.886 | 0.953 | 0.029 | 0.003 | 0.906 | 0.052 |
| en | norerank | in_bank_nllb | 0.719 | 0.842 | 0.936 | 0.785 | 0.864 | 0.015 | 0.002 | 0.815 | 0.097 |
| en | norerank | new_sealion | 0.088 | 0.693 | 0.887 | 0.082 | 0.094 | 0.000 | 0.002 | 0.105 | 0.805 |
| en | norerank | new_nllb | 0.082 | 0.639 | 0.846 | 0.074 | 0.086 | 0.000 | 0.000 | 0.090 | 0.758 |
| en | norerank | negatives | | | | | | off-topic 0.456 | 0.000 | | |
| en | rerank_q | in_bank | 0.844 | 0.927 | 0.986 | 0.904 | 0.958 | 0.029 | 0.003 | 0.912 | 0.046 |
| en | rerank_q | in_bank_nllb | 0.719 | 0.842 | 0.936 | 0.805 | 0.869 | 0.015 | 0.001 | 0.819 | 0.094 |
| en | rerank_q | new_sealion | 0.088 | 0.693 | 0.887 | 0.084 | 0.094 | 0.000 | 0.002 | 0.105 | 0.805 |
| en | rerank_q | new_nllb | 0.082 | 0.639 | 0.846 | 0.072 | 0.084 | 0.000 | 0.000 | 0.088 | 0.760 |
| en | rerank_q | negatives | | | | | | off-topic 0.456 | 0.000 | | |
| en | rerank_qa | in_bank | 0.844 | 0.927 | 0.986 | 0.910 | 0.962 | 0.028 | 0.003 | 0.916 | 0.042 |
| en | rerank_qa | in_bank_nllb | 0.719 | 0.842 | 0.936 | 0.804 | 0.869 | 0.015 | 0.002 | 0.818 | 0.095 |
| en | rerank_qa | new_sealion | 0.088 | 0.693 | 0.887 | 0.086 | 0.094 | 0.000 | 0.002 | 0.105 | 0.805 |
| en | rerank_qa | new_nllb | 0.082 | 0.639 | 0.846 | 0.072 | 0.084 | 0.000 | 0.000 | 0.088 | 0.760 |
| en | rerank_qa | negatives | | | | | | off-topic 0.456 | 0.000 | | |
| km | norerank | in_bank | 0.821 | 0.919 | 0.981 | 0.860 | 0.935 | 0.002 | 0.000 | 0.922 | 0.058 |
| km | norerank | in_bank_nllb | 0.582 | 0.724 | 0.868 | 0.674 | 0.768 | 0.000 | 0.000 | 0.737 | 0.130 |
| km | norerank | new_sealion | 0.082 | 0.701 | 0.881 | 0.076 | 0.092 | 0.000 | 0.000 | 0.100 | 0.779 |
| km | norerank | new_nllb | 0.070 | 0.539 | 0.742 | 0.072 | 0.080 | 0.000 | 0.000 | 0.080 | 0.639 |
| km | norerank | negatives | | | | | | off-topic 0.351 | 0.000 | | |
| km | rerank_q | in_bank | 0.821 | 0.919 | 0.981 | 0.882 | 0.942 | 0.002 | 0.000 | 0.930 | 0.050 |
| km | rerank_q | in_bank_nllb | 0.582 | 0.724 | 0.868 | 0.691 | 0.769 | 0.000 | 0.000 | 0.737 | 0.131 |
| km | rerank_q | new_sealion | 0.082 | 0.701 | 0.881 | 0.080 | 0.090 | 0.000 | 0.000 | 0.098 | 0.781 |
| km | rerank_q | new_nllb | 0.070 | 0.539 | 0.742 | 0.070 | 0.082 | 0.000 | 0.000 | 0.082 | 0.637 |
| km | rerank_q | negatives | | | | | | off-topic 0.351 | 0.000 | | |
| km | rerank_qa | in_bank | 0.821 | 0.919 | 0.981 | 0.886 | 0.947 | 0.002 | 0.000 | 0.935 | 0.045 |
| km | rerank_qa | in_bank_nllb | 0.582 | 0.724 | 0.868 | 0.691 | 0.775 | 0.000 | 0.000 | 0.743 | 0.124 |
| km | rerank_qa | new_sealion | 0.082 | 0.701 | 0.881 | 0.080 | 0.092 | 0.000 | 0.000 | 0.100 | 0.779 |
| km | rerank_qa | new_nllb | 0.070 | 0.539 | 0.742 | 0.076 | 0.086 | 0.000 | 0.000 | 0.084 | 0.635 |
| km | rerank_qa | negatives | | | | | | off-topic 0.351 | 0.000 | | |
| lo | norerank | in_bank | 0.814 | 0.909 | 0.975 | 0.856 | 0.927 | 0.004 | 0.000 | 0.906 | 0.064 |
| lo | norerank | in_bank_nllb | 0.643 | 0.768 | 0.910 | 0.735 | 0.825 | 0.001 | 0.000 | 0.781 | 0.115 |
| lo | norerank | new_sealion | 0.082 | 0.684 | 0.881 | 0.076 | 0.090 | 0.000 | 0.000 | 0.094 | 0.752 |
| lo | norerank | new_nllb | 0.064 | 0.570 | 0.795 | 0.068 | 0.086 | 0.000 | 0.000 | 0.086 | 0.680 |
| lo | norerank | negatives | | | | | | off-topic 0.404 | 0.000 | | |
| lo | rerank_q | in_bank | 0.814 | 0.909 | 0.975 | 0.872 | 0.934 | 0.004 | 0.000 | 0.912 | 0.058 |
| lo | rerank_q | in_bank_nllb | 0.643 | 0.768 | 0.910 | 0.743 | 0.827 | 0.001 | 0.000 | 0.782 | 0.114 |
| lo | rerank_q | new_sealion | 0.082 | 0.684 | 0.881 | 0.076 | 0.090 | 0.000 | 0.000 | 0.094 | 0.752 |
| lo | rerank_q | new_nllb | 0.064 | 0.570 | 0.795 | 0.072 | 0.082 | 0.000 | 0.000 | 0.082 | 0.684 |
| lo | rerank_q | negatives | | | | | | off-topic 0.404 | 0.000 | | |
| lo | rerank_qa | in_bank | 0.814 | 0.909 | 0.975 | 0.881 | 0.941 | 0.004 | 0.000 | 0.919 | 0.051 |
| lo | rerank_qa | in_bank_nllb | 0.643 | 0.768 | 0.910 | 0.740 | 0.831 | 0.001 | 0.000 | 0.787 | 0.110 |
| lo | rerank_qa | new_sealion | 0.082 | 0.684 | 0.881 | 0.078 | 0.092 | 0.000 | 0.000 | 0.094 | 0.752 |
| lo | rerank_qa | new_nllb | 0.064 | 0.570 | 0.795 | 0.072 | 0.084 | 0.000 | 0.000 | 0.084 | 0.682 |
| lo | rerank_qa | negatives | | | | | | off-topic 0.404 | 0.000 | | |
| vi | norerank | in_bank | 0.833 | 0.911 | 0.982 | 0.878 | 0.947 | 0.015 | 0.001 | 0.916 | 0.047 |
| vi | norerank | in_bank_nllb | 0.726 | 0.843 | 0.947 | 0.793 | 0.881 | 0.004 | 0.000 | 0.841 | 0.079 |
| vi | norerank | new_sealion | 0.088 | 0.668 | 0.893 | 0.082 | 0.096 | 0.000 | 0.002 | 0.102 | 0.779 |
| vi | norerank | new_nllb | 0.084 | 0.633 | 0.850 | 0.076 | 0.092 | 0.000 | 0.000 | 0.096 | 0.736 |
| vi | norerank | negatives | | | | | | off-topic 0.491 | 0.000 | | |
| vi | rerank_q | in_bank | 0.833 | 0.911 | 0.982 | 0.894 | 0.953 | 0.015 | 0.001 | 0.921 | 0.042 |
| vi | rerank_q | in_bank_nllb | 0.726 | 0.843 | 0.947 | 0.812 | 0.890 | 0.004 | 0.000 | 0.848 | 0.072 |
| vi | rerank_q | new_sealion | 0.088 | 0.668 | 0.893 | 0.084 | 0.094 | 0.000 | 0.002 | 0.100 | 0.781 |
| vi | rerank_q | new_nllb | 0.084 | 0.633 | 0.850 | 0.076 | 0.088 | 0.000 | 0.000 | 0.092 | 0.740 |
| vi | rerank_q | negatives | | | | | | off-topic 0.491 | 0.000 | | |
| vi | rerank_qa | in_bank | 0.833 | 0.911 | 0.982 | 0.899 | 0.957 | 0.000 | 0.000 | 0.940 | 0.039 |
| vi | rerank_qa | in_bank_nllb | 0.726 | 0.843 | 0.947 | 0.812 | 0.891 | 0.000 | 0.000 | 0.852 | 0.072 |
| vi | rerank_qa | new_sealion | 0.088 | 0.668 | 0.893 | 0.084 | 0.092 | 0.000 | 0.000 | 0.098 | 0.785 |
| vi | rerank_qa | new_nllb | 0.084 | 0.633 | 0.850 | 0.074 | 0.092 | 0.000 | 0.000 | 0.096 | 0.736 |
| vi | rerank_qa | negatives | | | | | | off-topic 0.491 | 0.000 | | |

## split-ft-odd

| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | direct right | direct WRONG | suggest hit@2 | none -> page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| en | norerank | in_bank | 0.823 | 0.923 | 0.987 | 0.871 | 0.943 | 0.032 | 0.002 | 0.895 | 0.056 |
| en | norerank | in_bank_nllb | 0.702 | 0.820 | 0.926 | 0.761 | 0.841 | 0.019 | 0.001 | 0.796 | 0.105 |
| en | norerank | new_sealion | 0.086 | 0.830 | 0.961 | 0.078 | 0.094 | 0.000 | 0.002 | 0.100 | 0.867 |
| en | norerank | new_nllb | 0.078 | 0.750 | 0.908 | 0.072 | 0.086 | 0.000 | 0.000 | 0.094 | 0.816 |
| en | norerank | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| en | rerank_qa | in_bank | 0.823 | 0.923 | 0.987 | 0.893 | 0.959 | 0.002 | 0.000 | 0.941 | 0.042 |
| en | rerank_qa | in_bank_nllb | 0.702 | 0.820 | 0.926 | 0.781 | 0.855 | 0.001 | 0.000 | 0.827 | 0.093 |
| en | rerank_qa | new_sealion | 0.086 | 0.830 | 0.961 | 0.084 | 0.092 | 0.000 | 0.000 | 0.098 | 0.871 |
| en | rerank_qa | new_nllb | 0.078 | 0.750 | 0.908 | 0.068 | 0.080 | 0.000 | 0.000 | 0.088 | 0.822 |
| en | rerank_qa | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| km | norerank | in_bank | 0.812 | 0.935 | 0.986 | 0.843 | 0.930 | 0.009 | 0.000 | 0.913 | 0.064 |
| km | norerank | in_bank_nllb | 0.539 | 0.704 | 0.848 | 0.607 | 0.705 | 0.000 | 0.000 | 0.678 | 0.172 |
| km | norerank | new_sealion | 0.086 | 0.883 | 0.963 | 0.082 | 0.094 | 0.000 | 0.000 | 0.096 | 0.863 |
| km | norerank | new_nllb | 0.068 | 0.623 | 0.787 | 0.064 | 0.078 | 0.000 | 0.000 | 0.080 | 0.715 |
| km | norerank | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| km | rerank_qa | in_bank | 0.812 | 0.935 | 0.986 | 0.884 | 0.945 | 0.009 | 0.000 | 0.928 | 0.050 |
| km | rerank_qa | in_bank_nllb | 0.539 | 0.704 | 0.848 | 0.634 | 0.722 | 0.000 | 0.000 | 0.695 | 0.155 |
| km | rerank_qa | new_sealion | 0.086 | 0.883 | 0.963 | 0.084 | 0.092 | 0.000 | 0.000 | 0.094 | 0.865 |
| km | rerank_qa | new_nllb | 0.068 | 0.623 | 0.787 | 0.068 | 0.076 | 0.000 | 0.000 | 0.078 | 0.717 |
| km | rerank_qa | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| lo | norerank | in_bank | 0.782 | 0.912 | 0.983 | 0.843 | 0.924 | 0.060 | 0.000 | 0.847 | 0.074 |
| lo | norerank | in_bank_nllb | 0.602 | 0.721 | 0.888 | 0.680 | 0.777 | 0.011 | 0.000 | 0.723 | 0.148 |
| lo | norerank | new_sealion | 0.080 | 0.863 | 0.943 | 0.078 | 0.084 | 0.002 | 0.000 | 0.086 | 0.855 |
| lo | norerank | new_nllb | 0.064 | 0.668 | 0.855 | 0.066 | 0.078 | 0.002 | 0.000 | 0.078 | 0.791 |
| lo | norerank | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| lo | rerank_qa | in_bank | 0.782 | 0.912 | 0.983 | 0.874 | 0.934 | 0.004 | 0.000 | 0.913 | 0.064 |
| lo | rerank_qa | in_bank_nllb | 0.602 | 0.721 | 0.888 | 0.700 | 0.786 | 0.001 | 0.000 | 0.742 | 0.139 |
| lo | rerank_qa | new_sealion | 0.080 | 0.863 | 0.943 | 0.078 | 0.084 | 0.000 | 0.000 | 0.088 | 0.855 |
| lo | rerank_qa | new_nllb | 0.064 | 0.668 | 0.855 | 0.068 | 0.084 | 0.000 | 0.000 | 0.086 | 0.785 |
| lo | rerank_qa | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| vi | norerank | in_bank | 0.810 | 0.926 | 0.988 | 0.862 | 0.941 | 0.026 | 0.001 | 0.898 | 0.061 |
| vi | norerank | in_bank_nllb | 0.696 | 0.833 | 0.947 | 0.761 | 0.858 | 0.012 | 0.000 | 0.813 | 0.104 |
| vi | norerank | new_sealion | 0.082 | 0.846 | 0.971 | 0.076 | 0.090 | 0.002 | 0.002 | 0.090 | 0.879 |
| vi | norerank | new_nllb | 0.080 | 0.766 | 0.916 | 0.070 | 0.084 | 0.000 | 0.000 | 0.088 | 0.828 |
| vi | norerank | negatives | | | | | | off-topic 0.211 | 0.000 | | |
| vi | rerank_qa | in_bank | 0.810 | 0.926 | 0.988 | 0.897 | 0.954 | 0.000 | 0.000 | 0.937 | 0.049 |
| vi | rerank_qa | in_bank_nllb | 0.696 | 0.833 | 0.947 | 0.798 | 0.876 | 0.000 | 0.000 | 0.843 | 0.086 |
| vi | rerank_qa | new_sealion | 0.082 | 0.846 | 0.971 | 0.088 | 0.092 | 0.000 | 0.000 | 0.094 | 0.879 |
| vi | rerank_qa | new_nllb | 0.080 | 0.766 | 0.916 | 0.078 | 0.088 | 0.000 | 0.000 | 0.092 | 0.824 |
| vi | rerank_qa | negatives | | | | | | off-topic 0.211 | 0.000 | | |

## split-ft-all

| lang | variant | kind | flat@1 | section@1 | section@3 | sec-first@1 | sec-first@2 | direct right | direct WRONG | suggest hit@2 | none -> page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| en | norerank | in_bank | 0.844 | 0.923 | 0.987 | 0.886 | 0.953 | 0.029 | 0.002 | 0.907 | 0.046 |
| en | norerank | in_bank_nllb | 0.719 | 0.820 | 0.926 | 0.775 | 0.857 | 0.015 | 0.001 | 0.815 | 0.089 |
| en | norerank | new_sealion | 0.088 | 0.830 | 0.961 | 0.082 | 0.094 | 0.000 | 0.002 | 0.100 | 0.867 |
| en | norerank | new_nllb | 0.082 | 0.750 | 0.908 | 0.074 | 0.086 | 0.000 | 0.000 | 0.094 | 0.816 |
| en | norerank | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| en | rerank_qa | in_bank | 0.844 | 0.923 | 0.987 | 0.910 | 0.962 | 0.028 | 0.002 | 0.918 | 0.036 |
| en | rerank_qa | in_bank_nllb | 0.719 | 0.820 | 0.926 | 0.794 | 0.860 | 0.015 | 0.001 | 0.817 | 0.087 |
| en | rerank_qa | new_sealion | 0.088 | 0.830 | 0.961 | 0.086 | 0.094 | 0.000 | 0.002 | 0.100 | 0.867 |
| en | rerank_qa | new_nllb | 0.082 | 0.750 | 0.908 | 0.072 | 0.084 | 0.000 | 0.000 | 0.092 | 0.818 |
| en | rerank_qa | negatives | | | | | | off-topic 0.193 | 0.000 | | |
| km | norerank | in_bank | 0.821 | 0.935 | 0.986 | 0.860 | 0.936 | 0.002 | 0.000 | 0.925 | 0.059 |
| km | norerank | in_bank_nllb | 0.582 | 0.704 | 0.848 | 0.636 | 0.734 | 0.000 | 0.000 | 0.707 | 0.143 |
| km | norerank | new_sealion | 0.082 | 0.883 | 0.963 | 0.076 | 0.092 | 0.000 | 0.000 | 0.094 | 0.865 |
| km | norerank | new_nllb | 0.070 | 0.623 | 0.787 | 0.068 | 0.078 | 0.000 | 0.000 | 0.080 | 0.715 |
| km | norerank | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| km | rerank_qa | in_bank | 0.821 | 0.935 | 0.986 | 0.887 | 0.949 | 0.002 | 0.000 | 0.939 | 0.046 |
| km | rerank_qa | in_bank_nllb | 0.582 | 0.704 | 0.848 | 0.658 | 0.744 | 0.000 | 0.000 | 0.716 | 0.133 |
| km | rerank_qa | new_sealion | 0.082 | 0.883 | 0.963 | 0.080 | 0.092 | 0.000 | 0.000 | 0.094 | 0.865 |
| km | rerank_qa | new_nllb | 0.070 | 0.623 | 0.787 | 0.072 | 0.084 | 0.000 | 0.000 | 0.086 | 0.709 |
| km | rerank_qa | negatives | | | | | | off-topic 0.088 | 0.000 | | |
| lo | norerank | in_bank | 0.814 | 0.912 | 0.983 | 0.861 | 0.932 | 0.004 | 0.000 | 0.911 | 0.066 |
| lo | norerank | in_bank_nllb | 0.643 | 0.721 | 0.888 | 0.711 | 0.803 | 0.001 | 0.000 | 0.757 | 0.124 |
| lo | norerank | new_sealion | 0.082 | 0.863 | 0.943 | 0.076 | 0.088 | 0.000 | 0.000 | 0.092 | 0.850 |
| lo | norerank | new_nllb | 0.064 | 0.668 | 0.855 | 0.068 | 0.084 | 0.000 | 0.000 | 0.086 | 0.785 |
| lo | norerank | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| lo | rerank_qa | in_bank | 0.814 | 0.912 | 0.983 | 0.887 | 0.947 | 0.004 | 0.000 | 0.925 | 0.053 |
| lo | rerank_qa | in_bank_nllb | 0.643 | 0.721 | 0.888 | 0.718 | 0.810 | 0.001 | 0.000 | 0.763 | 0.118 |
| lo | rerank_qa | new_sealion | 0.082 | 0.863 | 0.943 | 0.076 | 0.090 | 0.000 | 0.000 | 0.094 | 0.848 |
| lo | rerank_qa | new_nllb | 0.064 | 0.668 | 0.855 | 0.070 | 0.082 | 0.000 | 0.000 | 0.084 | 0.787 |
| lo | rerank_qa | negatives | | | | | | off-topic 0.105 | 0.000 | | |
| vi | norerank | in_bank | 0.833 | 0.926 | 0.988 | 0.879 | 0.949 | 0.015 | 0.001 | 0.916 | 0.054 |
| vi | norerank | in_bank_nllb | 0.726 | 0.833 | 0.947 | 0.786 | 0.877 | 0.004 | 0.000 | 0.838 | 0.088 |
| vi | norerank | new_sealion | 0.088 | 0.846 | 0.971 | 0.082 | 0.096 | 0.000 | 0.002 | 0.098 | 0.873 |
| vi | norerank | new_nllb | 0.084 | 0.766 | 0.916 | 0.074 | 0.090 | 0.000 | 0.000 | 0.094 | 0.822 |
| vi | norerank | negatives | | | | | | off-topic 0.211 | 0.000 | | |
| vi | rerank_qa | in_bank | 0.833 | 0.926 | 0.988 | 0.902 | 0.960 | 0.000 | 0.000 | 0.942 | 0.043 |
| vi | rerank_qa | in_bank_nllb | 0.726 | 0.833 | 0.947 | 0.806 | 0.886 | 0.000 | 0.000 | 0.849 | 0.079 |
| vi | rerank_qa | new_sealion | 0.088 | 0.846 | 0.971 | 0.084 | 0.092 | 0.000 | 0.000 | 0.094 | 0.879 |
| vi | rerank_qa | new_nllb | 0.084 | 0.766 | 0.916 | 0.074 | 0.090 | 0.000 | 0.000 | 0.094 | 0.822 |
| vi | rerank_qa | negatives | | | | | | off-topic 0.211 | 0.000 | | |

