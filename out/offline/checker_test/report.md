# Checker mutation test

Bank `out/offline/qa_bank.jsonl`, 500 Q&A items, 150 chunks per language, seed 0. A checker should flag every mutated case and none of the clean ones (the `clean` row is the false-alarm rate).

| checker | error injected | n | flagged (judge: not 'yes'; meaning: major) | meaning: minor or major | rule checks |
|---|---|---|---|---|---|
| judge | clean | 500 | 2% | - | - |
| judge | comparator_flipped | 54 | 96% | - | - |
| judge | negation_removed | 19 | 63% | - | - |
| judge | number_changed | 173 | 87% | - | - |
| judge | numbers_swapped | 100 | 87% | - | - |
| judge | sentence_dropped | 52 | 23% | - | - |
| meaning_km | clean | 150 | 22% | 47% | 0% |
| meaning_km | comparator_flipped | 40 | 90% | 95% | 100% |
| meaning_km | line_dropped | 143 | 31% | 52% | 30% |
| meaning_km | negation_removed | 114 | 35% | 55% | 4% |
| meaning_km | number_changed | 125 | 62% | 81% | 98% |
| meaning_km | numbers_swapped | 101 | 78% | 89% | 98% |
| meaning_lo | clean | 150 | 10% | 28% | 0% |
| meaning_lo | comparator_flipped | 45 | 71% | 91% | 100% |
| meaning_lo | line_dropped | 145 | 18% | 40% | 39% |
| meaning_lo | negation_removed | 123 | 24% | 46% | 4% |
| meaning_lo | number_changed | 126 | 67% | 84% | 99% |
| meaning_lo | numbers_swapped | 110 | 82% | 92% | 99% |
| meaning_vi | clean | 150 | 5% | 11% | 0% |
| meaning_vi | comparator_flipped | 51 | 86% | 90% | 100% |
| meaning_vi | line_dropped | 144 | 12% | 18% | 36% |
| meaning_vi | negation_removed | 93 | 29% | 43% | 4% |
| meaning_vi | number_changed | 129 | 64% | 74% | 99% |
| meaning_vi | numbers_swapped | 108 | 80% | 91% | 100% |

Judge rows: the item's English answer was mutated, the excerpt is the real chunk. Meaning rows: the chunk translation was mutated; the rule-check column is translate_chunks.check() on the same text (including the comparator and number-order checks added on 2026-12-10).