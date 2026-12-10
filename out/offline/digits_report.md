# Digits and number check

Native digits converted to 0-9; decimal commas fixed only where the English has the dotted number. "numbers OK" = every number of the English text is in the translation. "extra numbers" = the translation has numbers the English does not: often added content (e.g. the model continued a chunk that ends mid-sentence), worth retranslating.

## chunks: `out/offline/chunks_256.translated.jsonl`

| lang | texts | with native digits | digits converted | decimal commas fixed | unit words -> abbreviations | numbers OK | extra numbers |
|---|---|---|---|---|---|---|---|
| km | 1022 | 0 | 0 | 0 | 0 | 1004 (98.2%) | 54 |
| lo | 1022 | 0 | 0 | 0 | 0 | 1009 (98.7%) | 40 |
| vi | 1022 | 0 | 0 | 0 | 0 | 1009 (98.7%) | 51 |

### Missing or extra numbers (179 texts; first 100)

- chunk s01_assessment_patients_emergency_0002 km: missing [], extra ['15', '5'] — EN 
- chunk s01_assessment_patients_emergency_0003 km: missing [], extra ['1', '2', '3', '4', '5'] — EN 
- chunk s01_assessment_patients_emergency_0019 vi: missing [], extra ['2', '2', '3', '4', '6', '8'] — EN 
- chunk s02_oxygen_therapy_respiratory_0003 km: missing [], extra ['1'] — EN 
- chunk s02_oxygen_therapy_respiratory_0003 vi: missing [], extra ['1', '2'] — EN 
- chunk s02_oxygen_therapy_respiratory_0017 vi: missing [], extra ['6'] — EN 
- chunk s03_early_warning_score_0001 km: missing [], extra ['6'] — EN 
- chunk s03_early_warning_score_0005 lo: missing ['2'], extra [] — EN `2` ...s, systolic blood pressure ≤100 mmHg, and respiratory rate ≥22 breaths per minute. When any 2 were positive) have been pr...
- chunk s03_early_warning_score_0007 km: missing ['1'], extra [] — EN `1` ...ing | Clinical response | | --- | --- | --- | | 0 | Minimum 12 hourly | • Continue routine NEWS monitoring | | Total 1-4 ...
- chunk s03_early_warning_score_0017 lo: missing [], extra ['19'] — EN 
- chunk s04_shock_0001 lo: missing [], extra ['4'] — EN 
- chunk s04_shock_0007 km: missing [], extra ['4'] — EN 
- chunk s04_shock_0007 lo: missing [], extra ['4'] — EN 
- chunk s04_shock_0026 km: missing [], extra ['2'] — EN 
- chunk s04_shock_0026 lo: missing [], extra ['2'] — EN 
- chunk s05_hemorrhagic_shock_0017 lo: missing [], extra ['20', '39', '50'] — EN 
- chunk s06_stroke_syndrome_emergency_0014 km: missing [], extra ['1', '2', '3', '4', '5'] — EN 
- chunk s06_stroke_syndrome_emergency_0014 vi: missing [], extra ['1', '2', '3', '4', '5'] — EN 
- chunk s06_stroke_syndrome_emergency_0016 lo: missing [], extra ['30'] — EN 
- chunk s08_allergic_reaction_0000 lo: missing [], extra ['4'] — EN 
- chunk s09_general_management_poisoning_0001 km: missing ['2007'], extra ['2017'] — EN `2007` ...t was remarkably increased from 48.7 per 100.000 person (in 2007) to 79.1 per 100.000 person (in 2016)....
- chunk s09_general_management_poisoning_0011 km: missing [], extra ['1', '2', '3', '4'] — EN 
- chunk s09_general_management_poisoning_0011 lo: missing [], extra ['1', '2', '3', '4'] — EN 
- chunk s09_general_management_poisoning_0014 km: missing ['1', '10'], extra ['9'] — EN `1` ...The minimal dose should be no less than a 10:1 ratio of AC to drug Same contraindication as gastric lav...; `10` ...The minimal dose should be no less than a 10:1 ratio of AC to drug Same contraindication as gastric lava...
- chunk s10_paracetamol_poisoning_0005 km: missing ['24', '24', '24'], extra [] — EN `24` ...nd symptoms of paracetamol poisoning develop over the first 24 hours following large ingestions. Symptoms may develop grad...
- chunk s10_paracetamol_poisoning_0006 vi: missing [], extra ['1'] — EN 
- chunk s10_paracetamol_poisoning_0014 vi: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0015 km: missing [], extra ['30'] — EN 
- chunk s12_organophosphate_carbamate_insecticides_0003 km: missing [], extra ['50', '50', '50', '50', '50', '60', '60', '60', '60', '600', '70', '70', '70', '70', '70', '70', '70', '70', '80'] — EN 
- chunk s12_organophosphate_carbamate_insecticides_0012 lo: missing [], extra ['5', '5'] — EN 
- chunk s12_organophosphate_carbamate_insecticides_0012 vi: missing [], extra ['5', '5'] — EN 
- chunk s12_organophosphate_carbamate_insecticides_0013 vi: missing [], extra ['6'] — EN 
- chunk s13_methanol_ethylene_glycol_0012 lo: missing [], extra ['1', '2', '4'] — EN 
- chunk s13_methanol_ethylene_glycol_0012 vi: missing ['2'], extra ['4'] — EN `2` ...and end of dialysis was 1–3 hr from last dose, administer 1/2 of next scheduled dose • If time between last dose and end ...
- chunk s13_methanol_ethylene_glycol_0013 vi: missing ['2'], extra [] — EN `2` ...o Ethanol is the 2nd-choice antidote if fomepizole is not available o Initiate...
- chunk s14_cardiopulmonary_arrest_basic_0020 vi: missing [], extra ['2', '2'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_0027 vi: missing [], extra ['5'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_0028 vi: missing [], extra ['5'] — EN 
- chunk s15_acute_metabolic_complication_0012 km: missing [], extra ['1', '1'] — EN 
- chunk s15_acute_metabolic_complication_0012 lo: missing [], extra ['1', '1', '1'] — EN 
- chunk s15_acute_metabolic_complication_0012 vi: missing [], extra ['1', '1', '1'] — EN 
- chunk s15_acute_metabolic_complication_0013 lo: missing ['1', '2'], extra [] — EN `1` ... risk for developing cerebral edema o Decrease drip rate by 1/2 when serum glucose < 250 mg/dL o Adjust insulin drip to m...; `2` ...isk for developing cerebral edema o Decrease drip rate by 1/2 when serum glucose < 250 mg/dL o Adjust insulin drip to mai...
- chunk s16_traumatism_adult_0002 vi: missing [], extra ['4', '5'] — EN 
- chunk s16_traumatism_adult_0011 vi: missing [], extra ['3'] — EN 
- chunk s16_traumatism_adult_0012 lo: missing ['3'], extra [] — EN `3` ...▪ Open chest wounds: Cover with a 3-sided adherent dressing and consider tube thoracostomy. ▪ F...
- chunk s16_traumatism_adult_0012 vi: missing [], extra ['3'] — EN 
- chunk s16_traumatism_adult_0019 km: missing [], extra ['6'] — EN 
- chunk s17_initial_management_head_0002 lo: missing ['5', '9'], extra ['00', '00', '17', '21'] — EN `5` ...Patients with a presentation GCS score of 13–15 who are stable or improving are unlikely to have CT scan fi...; `9` ...larly lethal; the overall mortality rate is estimated to be 90%, with 70% of deaths occurring at the scene. TBIs in Cambo...
- chunk s17_initial_management_head_0002 vi: missing ['5', '9'], extra ['17', '21'] — EN `5` ...Patients with a presentation GCS score of 13–15 who are stable or improving are unlikely to have CT scan fi...; `9` ...larly lethal; the overall mortality rate is estimated to be 90%, with 70% of deaths occurring at the scene. TBIs in Cambo...
- chunk s17_initial_management_head_0005 km: missing ['15', '20'], extra [] — EN `15` ... oxygen consumption of the body and requiring approximately 15% of total cardiac output. Hypertension, alkalosis, and hypo...; `20` ...extremely high metabolic rate, accounting for approximately 20% of the entire oxygen consumption of the body and requiring...
- chunk s17_initial_management_head_0015 vi: missing [], extra ['2'] — EN 
- chunk s18_initial_management_chest_0017 km: missing [], extra ['2', '5'] — EN 
- chunk s20_hyperkalemia_0007 km: missing [], extra ['6'] — EN 
- chunk s20_hyperkalemia_0010 lo: missing [], extra ['12'] — EN 
- chunk s20_hyperkalemia_0010 vi: missing [], extra ['12'] — EN 
- chunk s21_hypokalemia_0001 km: missing [], extra ['2'] — EN 
- chunk s21_hypokalemia_0001 lo: missing [], extra ['2'] — EN 
- chunk s22_hypernatremia_0010 lo: missing [], extra ['5'] — EN 
- chunk s22_hypernatremia_0012 vi: missing [], extra ['2', '2', '3'] — EN 
- chunk s23_hyponatremia_0013 lo: missing ['1'], extra [] — EN `1` ...Begin with infusion of 3 mL/kg of 5% dextrose in water over 1 hour. Repeat Na^+ measurement. Be cautious, dextrose infusi...
- chunk s24_sepsis_septic_shock_0013 lo: missing [], extra ['1'] — EN 
- chunk s24_sepsis_septic_shock_0015 lo: missing [], extra ['6', '8'] — EN 
- chunk s24_sepsis_septic_shock_0015 vi: missing [], extra ['6', '8'] — EN 
- chunk s24_sepsis_septic_shock_0016 km: missing ['4'], extra [] — EN `4` ... septic shock, administer o hydrocortisone 200 mg/day IV in 4 divided doses or o as a 100-mg bolus followed by continuous...
- chunk s25_severe_acute_respiratory_0005 lo: missing [], extra ['3'] — EN 
- chunk s25_severe_acute_respiratory_0012 km: missing [], extra ['65'] — EN 
- chunk s25_severe_acute_respiratory_0013 lo: missing [], extra ['1'] — EN 
- chunk s25_severe_acute_respiratory_0018 km: missing ['8'], extra [] — EN `8` ...(adapted from: Textbook of Critical Care, 8TH EDITION, Jean-Louis Vincent, MD, PhD) ** Because of prolo...
- chunk s25_severe_acute_respiratory_0018 lo: missing ['8'], extra [] — EN `8` ...(adapted from: Textbook of Critical Care, 8TH EDITION, Jean-Louis Vincent, MD, PhD) ** Because of prolo...
- chunk s25_severe_acute_respiratory_0018 vi: missing ['8'], extra [] — EN `8` ...(adapted from: Textbook of Critical Care, 8TH EDITION, Jean-Louis Vincent, MD, PhD) ** Because of prolo...
- chunk s25_severe_acute_respiratory_0019 vi: missing [], extra ['2', '2', '2', '2', '2'] — EN 
- chunk s26_snake_bites_0012 lo: missing [], extra ['100'] — EN 
- chunk s26_snake_bites_0025 km: missing ['2'], extra [] — EN `2` ...ourniquet and compressed bandage. C. Medication • Actually (2011), the available anti-venom are the 2 polyvalent anti ven...
- chunk s26_snake_bites_0030 lo: missing ['2'], extra [] — EN `2` ...s become worse • Additional treatment: inhaled short acting 2 agonist bronchodilator such as salbutamol or terbutaline, a...
- chunk s28_acute_coronary_syndrome_0002 vi: missing ['100000'], extra ['100.000'] — EN `100000` 
- chunk s28_acute_coronary_syndrome_0005 vi: missing [], extra ['1'] — EN 
- chunk s28_acute_coronary_syndrome_0008 km: missing [], extra ['30'] — EN 
- chunk s28_acute_coronary_syndrome_0008 lo: missing ['30'], extra [] — EN `30` ... STEMI patient. It shows strong predicted with mortality at 30 days**  | Risk indicator | Add to Score | | --- | --- | | H...
- chunk s28_acute_coronary_syndrome_0008 vi: missing ['30'], extra [] — EN `30` ... STEMI patient. It shows strong predicted with mortality at 30 days**  | Risk indicator | Add to Score | | --- | --- | | H...
- chunk s28_acute_coronary_syndrome_0009 vi: missing ['30'], extra [] — EN `30` ... STEMI patient. It shows strong predicted with mortality at 30 days**  | Total score (merged: same for 2 rows) | 30-day mo...
- chunk s28_acute_coronary_syndrome_0011 lo: missing ['2', '2'], extra ['12'] — EN `2` ...o Or Ticagrelor 90mg: 2 cp then 1cp twice daily after PCI o Or Prasugrel 10mg: 6 cp...
- chunk s28_acute_coronary_syndrome_0011 vi: missing [], extra ['2'] — EN 
- chunk s28_acute_coronary_syndrome_0013 km: missing [], extra ['1', '1'] — EN 
- chunk s28_acute_coronary_syndrome_0013 lo: missing [], extra ['1', '30'] — EN 
- chunk s28_acute_coronary_syndrome_0013 vi: missing [], extra ['1', '1'] — EN 
- chunk s28_acute_coronary_syndrome_0015 vi: missing [], extra ['1', '18'] — EN 
- chunk s29_acute_coronary_syndrome_0016 km: missing [], extra ['6'] — EN 
- chunk s29_acute_coronary_syndrome_0021 vi: missing [], extra ['2'] — EN 
- chunk s29_acute_coronary_syndrome_0022 km: missing [], extra ['24'] — EN 
- chunk s29_acute_coronary_syndrome_0023 km: missing [], extra ['72'] — EN 
- chunk s30_chronic_coronary_syndrome_0003 km: missing [], extra ['12'] — EN 
- chunk s30_chronic_coronary_syndrome_0003 lo: missing [], extra ['1', '3'] — EN 
- chunk s30_chronic_coronary_syndrome_0004 km: missing [], extra ['4', '5'] — EN 
- chunk s30_chronic_coronary_syndrome_0004 lo: missing [], extra ['4', '5'] — EN 
- chunk s30_chronic_coronary_syndrome_0004 vi: missing [], extra ['4', '5'] — EN 
- chunk s30_chronic_coronary_syndrome_0005 vi: missing [], extra ['6'] — EN 
- chunk s30_chronic_coronary_syndrome_0007 vi: missing [], extra ['1', '2', '3', '4'] — EN 
- chunk s31_emergency_tachy_arrhythmia_0001 km: missing ['2'], extra [] — EN `2` ...2 types: Tachy-arrhythmia: HR > 100bpm (at resting) and Brady...
- chunk s31_emergency_tachy_arrhythmia_0003 vi: missing ['1,2'], extra ['1.2', '5', '6'] — EN `1,2` ...xth decades of life). [2] 3 Mechanisms of tachyarrhythmia: [1,2] - Abnormal automaticity: When cells outside the normal con...
- chunk s31_emergency_tachy_arrhythmia_0005 km: missing [], extra ['24'] — EN 
## qa: `out/offline/qa_bank.jsonl`

| lang | texts | with native digits | digits converted | decimal commas fixed | unit words -> abbreviations | numbers OK | extra numbers |
|---|---|---|---|---|---|---|---|
| km | 23002 | 0 | 0 | 0 | 0 | 22968 (99.9%) | 115 |
| lo | 22998 | 0 | 0 | 0 | 0 | 22980 (99.9%) | 93 |
| vi | 23002 | 0 | 0 | 0 | 0 | 22988 (99.9%) | 46 |

### Missing or extra numbers (311 texts; first 100)

- qa s01_assessment_patients_emergency_0002_q00 answer km: missing [], extra ['5'] — EN 
- qa s01_assessment_patients_emergency_0002_q06 answer km: missing [], extra ['15'] — EN 
- qa s01_assessment_patients_emergency_0003_q00 answer km: missing [], extra ['1'] — EN 
- qa s01_assessment_patients_emergency_0003_q00 question km: missing [], extra ['1'] — EN 
- qa s01_assessment_patients_emergency_0003_q00 paraphrase0 km: missing [], extra ['1'] — EN 
- qa s01_assessment_patients_emergency_0003_q00 paraphrase1 km: missing [], extra ['1'] — EN 
- qa s01_assessment_patients_emergency_0003_q02 answer km: missing [], extra ['3'] — EN 
- qa s01_assessment_patients_emergency_0003_q02 question km: missing [], extra ['3'] — EN 
- qa s01_assessment_patients_emergency_0003_q02 paraphrase0 km: missing [], extra ['3'] — EN 
- qa s01_assessment_patients_emergency_0003_q02 paraphrase1 km: missing [], extra ['3'] — EN 
- qa s01_assessment_patients_emergency_0021_q00 question lo: missing [], extra ['4'] — EN 
- qa s01_assessment_patients_emergency_0024_q01 paraphrase1 km: missing ['10'], extra [] — EN `10` ...What does a CN9 and 10 exam involve?...
- qa s02_oxygen_therapy_respiratory_0003_q01 answer km: missing [], extra ['1'] — EN 
- qa s02_oxygen_therapy_respiratory_0018_q00 question lo: missing [], extra ['3'] — EN 
- qa s02_oxygen_therapy_respiratory_0029_q01 answer lo: missing [], extra ['2'] — EN 
- qa s02_oxygen_therapy_respiratory_0029_q01 answer vi: missing [], extra ['2'] — EN 
- qa s02_oxygen_therapy_respiratory_0031_q04 answer km: missing [], extra ['20'] — EN 
- qa s03_early_warning_score_0001_q01 answer km: missing [], extra ['6'] — EN 
- qa s03_early_warning_score_0001_q01 question km: missing [], extra ['6'] — EN 
- qa s03_early_warning_score_0001_q01 paraphrase1 km: missing [], extra ['6'] — EN 
- qa s03_early_warning_score_0001_q03 answer km: missing [], extra ['2012'] — EN 
- qa s03_early_warning_score_0017_q00 question lo: missing [], extra ['3'] — EN 
- qa s04_shock_0001_q01 answer lo: missing [], extra ['4'] — EN 
- qa s04_shock_0001_q01 question lo: missing [], extra ['4'] — EN 
- qa s04_shock_0001_q05 question lo: missing [], extra ['2'] — EN 
- qa s04_shock_0007_q05 answer km: missing [], extra ['4'] — EN 
- qa s04_shock_0007_q05 answer lo: missing [], extra ['4'] — EN 
- qa s04_shock_0018_q00 question km: missing [], extra ['0', '6'] — EN 
- qa s04_shock_0018_q01 question km: missing [], extra ['10', '12'] — EN 
- qa s04_shock_0018_q02 question km: missing [], extra ['16', '24'] — EN 
- qa s04_shock_0020_q01 question lo: missing [], extra ['4'] — EN 
- qa s04_shock_0026_q01 answer km: missing [], extra ['2'] — EN 
- qa s04_shock_0026_q01 answer lo: missing [], extra ['2'] — EN 
- qa s04_shock_0026_q01 answer vi: missing [], extra ['2'] — EN 
- qa s04_shock_0026_q05 answer km: missing [], extra ['2'] — EN 
- qa s04_shock_0026_q05 answer lo: missing [], extra ['2'] — EN 
- qa s06_stroke_syndrome_emergency_0012_q02 paraphrase1 km: missing [], extra ['0'] — EN 
- qa s06_stroke_syndrome_emergency_0012_q02 paraphrase1 vi: missing [], extra ['0'] — EN 
- qa s06_stroke_syndrome_emergency_0033_q00 question km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_emergency_0033_q10 answer km: missing [], extra ['1'] — EN 
- qa s06_stroke_syndrome_emergency_0033_q10 paraphrase1 km: missing [], extra ['1'] — EN 
- qa s06_stroke_syndrome_emergency_0033_q10 paraphrase1 lo: missing [], extra ['1'] — EN 
- qa s07_coma_0001_q02 paraphrase0 km: missing ['2'], extra [] — EN `2` ...2nd most common age altered consciousness Korea?...
- qa s07_coma_0001_q02 paraphrase0 lo: missing ['2'], extra [] — EN `2` ...2nd most common age altered consciousness Korea?...
- qa s07_coma_0001_q02 paraphrase0 vi: missing ['2'], extra [] — EN `2` ...2nd most common age altered consciousness Korea?...
- qa s08_allergic_reaction_0000_q02 question lo: missing [], extra ['4'] — EN 
- qa s08_allergic_reaction_0000_q03 answer lo: missing [], extra ['4'] — EN 
- qa s08_allergic_reaction_0002_q04 paraphrase0 km: missing ['100'], extra ['100000'] — EN `100` ...anaphylaxis cases per 100k?...
- qa s09_general_management_poisoning_0029_q01 paraphrase0 km: missing ['3'], extra [] — EN `3` ...3rd trimester poisoning?...
- qa s09_general_management_poisoning_0029_q01 paraphrase0 vi: missing ['3'], extra [] — EN `3` ...3rd trimester poisoning?...
- qa s10_paracetamol_poisoning_0002_q00 question lo: missing [], extra ['3'] — EN 
- qa s10_paracetamol_poisoning_0006_q00 question km: missing [], extra ['6'] — EN 
- qa s10_paracetamol_poisoning_0006_q00 paraphrase0 km: missing [], extra ['6'] — EN 
- qa s10_paracetamol_poisoning_0006_q00 paraphrase1 km: missing [], extra ['6'] — EN 
- qa s10_paracetamol_poisoning_0015_q04 answer km: missing [], extra ['30'] — EN 
- qa s12_organophosphate_carbamate_insecticides_0002_q00 answer lo: missing [], extra ['4'] — EN 
- qa s12_organophosphate_carbamate_insecticides_0002_q00 question lo: missing [], extra ['4'] — EN 
- qa s12_organophosphate_carbamate_insecticides_0002_q03 question lo: missing [], extra ['2'] — EN 
- qa s12_organophosphate_carbamate_insecticides_0002_q03 paraphrase1 lo: missing [], extra ['2'] — EN 
- qa s12_organophosphate_carbamate_insecticides_0012_q00 answer km: missing ['5'], extra [] — EN `5` ...e is no clinical response, the dose should be doubled every 5 minutes until muscarinic findings subside....
- qa s12_organophosphate_carbamate_insecticides_0012_q02 answer km: missing ['5'], extra [] — EN `5` ...the initial atropine dose, the dose should be doubled every 5 minutes until muscarinic findings subside....
- qa s12_organophosphate_carbamate_insecticides_0013_q00 answer km: missing ['6'], extra [] — EN `6` ...n IV. It may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_carbamate_insecticides_0013_q00 answer lo: missing ['6'], extra [] — EN `6` ...n IV. It may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_carbamate_insecticides_0013_q01 answer km: missing ['6'], extra [] — EN `6` ...n IV. It may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_carbamate_insecticides_0013_q01 answer lo: missing ['6'], extra [] — EN `6` ...n IV. It may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_carbamate_insecticides_0013_q02 answer km: missing ['6'], extra [] — EN `6` ...ial dose may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_carbamate_insecticides_0013_q02 answer lo: missing ['6'], extra [] — EN `6` ...ial dose may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s13_methanol_ethylene_glycol_0012_q01 answer km: missing [], extra ['2'] — EN 
- qa s13_methanol_ethylene_glycol_0012_q01 answer lo: missing [], extra ['2'] — EN 
- qa s13_methanol_ethylene_glycol_0012_q01 answer vi: missing [], extra ['2'] — EN 
- qa s13_methanol_ethylene_glycol_0012_q03 answer km: missing [], extra ['2'] — EN 
- qa s13_methanol_ethylene_glycol_0021_q01 question lo: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0011_q00 answer km: missing [], extra ['4'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0011_q00 question km: missing [], extra ['4'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0053_q00 answer km: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0053_q00 answer lo: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0053_q00 answer vi: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0027_q03 answer vi: missing [], extra ['5'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0028_q00 answer vi: missing [], extra ['5'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0050_q02 paraphrase1 km: missing [], extra ['1'] — EN 
- qa s14_cardiopulmonary_arrest_basic_0050_q02 paraphrase1 lo: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0008_q06 answer km: missing ['1'], extra [] — EN `1` ...New-onset type 1 diabetes is more commonly associated with DKA....
- qa s15_acute_metabolic_complication_0012_q01 answer lo: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q01 question lo: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q01 paraphrase1 lo: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q01 answer vi: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q03 answer km: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q03 answer lo: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q04 answer km: missing [], extra ['1'] — EN 
- qa s15_acute_metabolic_complication_0012_q04 answer vi: missing [], extra ['1'] — EN 
- qa s16_traumatism_adult_0011_q04 answer vi: missing [], extra ['3'] — EN 
- qa s17_initial_management_head_0002_q04 answer lo: missing ['5', '9'], extra ['00', '00', '17', '21'] — EN `5` ...34% of TBIs in Cambodia occur during 5-9pm....; `9` ...34% of TBIs in Cambodia occur during 5-9pm....
- qa s17_initial_management_head_0002_q04 question lo: missing ['5', '9'], extra ['00', '00', '17', '21'] — EN `5` ...What percentage of TBIs in Cambodia occur between 5-9pm?...; `9` ...What percentage of TBIs in Cambodia occur between 5-9pm?...
- qa s17_initial_management_head_0002_q04 paraphrase1 lo: missing ['5', '9'], extra ['00', '00', '17', '21'] — EN `5` ...at is the percentage of TBIs in Cambodia that occur between 5 PM and 9 PM?...; `9` ... percentage of TBIs in Cambodia that occur between 5 PM and 9 PM?...
- qa s17_initial_management_head_0002_q04 answer vi: missing ['5', '9'], extra ['17', '21'] — EN `5` ...34% of TBIs in Cambodia occur during 5-9pm....; `9` ...34% of TBIs in Cambodia occur during 5-9pm....
- qa s17_initial_management_head_0002_q04 question vi: missing ['5', '9'], extra ['17', '21'] — EN `5` ...What percentage of TBIs in Cambodia occur between 5-9pm?...; `9` ...What percentage of TBIs in Cambodia occur between 5-9pm?...
- qa s17_initial_management_head_0002_q04 paraphrase1 vi: missing ['5', '9'], extra ['17', '21'] — EN `5` ...at is the percentage of TBIs in Cambodia that occur between 5 PM and 9 PM?...; `9` ... percentage of TBIs in Cambodia that occur between 5 PM and 9 PM?...
- qa s18_initial_management_chest_0017_q00 answer km: missing [], extra ['2', '5'] — EN 
- qa s20_hyperkalemia_0010_q01 answer lo: missing [], extra ['12'] — EN 
- qa s20_hyperkalemia_0010_q01 answer vi: missing [], extra ['12'] — EN 
