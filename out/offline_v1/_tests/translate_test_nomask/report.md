# Chunk translation (chunks_256, 20 chunks, Gemma-SEA-LION-v4-27B-IT)

| lang | translated | all checks pass | greedy ok | fixed by sampling | numbers | units | negation | drugs | script | loop | cut off |
|---|---|---|---|---|---|---|---|---|---|---|---|
| km | 20 | 19 (95.0%) | 20 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| lo | 20 | 20 (100.0%) | 19 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| vi | 20 | 19 (95.0%) | 20 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

Failure columns count chunks that still fail that check after retries. "fixed by sampling" = the kept translation is a sampled one (it had fewer failed checks than greedy).

## Chunks for native review (2)

- `s01_assessment_the_patients_in_emergency_roo_0001` vi: script (Ch. I §1 Assessment the Patients in Emergency Room, p. 4)
- `s01_assessment_the_patients_in_emergency_roo_0014` km: numbers (Ch. I §1 Assessment the Patients in Emergency Room, p. 8)
