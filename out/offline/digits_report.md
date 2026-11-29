# Digits and number check

Native digits converted to 0-9; decimal commas fixed only where the English has the dotted number. "numbers OK" = every number of the English text is in the translation. "extra numbers" = the translation has numbers the English does not: often added content (e.g. the model continued a chunk that ends mid-sentence), worth retranslating.

## chunks: `out/offline/chunks_256.translated.jsonl`

| lang | texts | with native digits | digits converted | decimal commas fixed | unit words -> abbreviations | numbers OK | extra numbers |
|---|---|---|---|---|---|---|---|
| km | 1626 | 0 | 0 | 0 | 0 | 1616 (99.4%) | 113 |
| lo | 1626 | 0 | 0 | 0 | 0 | 1614 (99.3%) | 120 |
| vi | 1626 | 0 | 0 | 0 | 0 | 1608 (98.9%) | 115 |

### Missing or extra numbers (381 texts; first 100)

- chunk s01_assessment_the_patients_in_emergency_roo_0005 km: missing [], extra ['10'] — EN 
- chunk s01_assessment_the_patients_in_emergency_roo_0006 lo: missing [], extra ['1', '2'] — EN 
- chunk s01_assessment_the_patients_in_emergency_roo_0020 km: missing [], extra ['5', '5'] — EN 
- chunk s01_assessment_the_patients_in_emergency_roo_0025 lo: missing [], extra ['512', '8'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0005 vi: missing [], extra ['1', '2'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0010 km: missing [], extra ['12'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0010 vi: missing [], extra ['12'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0017 km: missing [], extra ['5'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0017 lo: missing [], extra ['5'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0020 km: missing ['3'], extra [] — EN `3` ...| Nominal content (L):  | 340 L              | 680 L               | 1360 L            ...
- chunk s02_oxygen_therapy_and_respiratory_supports_0020 lo: missing ['3'], extra [] — EN `3` ...| Nominal content (L):  | 340 L              | 680 L               | 1360 L            ...
- chunk s02_oxygen_therapy_and_respiratory_supports_0020 vi: missing ['3'], extra [] — EN `3` ...| Nominal content (L):  | 340 L              | 680 L               | 1360 L            ...
- chunk s02_oxygen_therapy_and_respiratory_supports_0024 vi: missing [], extra ['1', '2', '2'] — EN 
- chunk s02_oxygen_therapy_and_respiratory_supports_0028 vi: missing [], extra ['1'] — EN 
- chunk s03_early_warning_score_in_hospital_0002 km: missing [], extra ['2', '2'] — EN 
- chunk s03_early_warning_score_in_hospital_0002 lo: missing [], extra ['2'] — EN 
- chunk s03_early_warning_score_in_hospital_0002 vi: missing [], extra ['2'] — EN 
- chunk s03_early_warning_score_in_hospital_0003 km: missing [], extra ['6'] — EN 
- chunk s03_early_warning_score_in_hospital_0007 km: missing [], extra ['0', '1', '1', '2', '2', '3', '3'] — EN 
- chunk s03_early_warning_score_in_hospital_0007 lo: missing [], extra ['0', '1', '1', '2', '2', '3', '3'] — EN 
- chunk s03_early_warning_score_in_hospital_0007 vi: missing [], extra ['0', '1', '1', '2', '2', '3', '3'] — EN 
- chunk s03_early_warning_score_in_hospital_0008 km: missing ['2'], extra [] — EN `2` ...- The chart has a dedicated section (SpO2 Scale 2) for use in patients with hypercapnic respiratory f...
- chunk s03_early_warning_score_in_hospital_0008 lo: missing ['2'], extra [] — EN `2` ...- The chart has a dedicated section (SpO2 Scale 2) for use in patients with hypercapnic respiratory f...
- chunk s03_early_warning_score_in_hospital_0009 lo: missing [], extra ['2', '2'] — EN 
- chunk s03_early_warning_score_in_hospital_0009 vi: missing [], extra ['2', '2'] — EN 
- chunk s03_early_warning_score_in_hospital_0010 km: missing [], extra ['3'] — EN 
- chunk s03_early_warning_score_in_hospital_0013 km: missing [], extra ['1', '12', '3', '4', '6'] — EN 
- chunk s03_early_warning_score_in_hospital_0013 lo: missing [], extra ['1', '1', '12', '3', '4', '4', '6'] — EN 
- chunk s03_early_warning_score_in_hospital_0013 vi: missing [], extra ['1', '12', '4', '6'] — EN 
- chunk s03_early_warning_score_in_hospital_0014 lo: missing [], extra ['1'] — EN 
- chunk s03_early_warning_score_in_hospital_0022 lo: missing [], extra ['2', '500'] — EN 
- chunk s04_shock_0006 km: missing [], extra ['4'] — EN 
- chunk s04_shock_0008 km: missing [], extra ['4'] — EN 
- chunk s04_shock_0008 lo: missing [], extra ['4'] — EN 
- chunk s04_shock_0012 lo: missing [], extra ['4', '4'] — EN 
- chunk s04_shock_0030 lo: missing [], extra ['2'] — EN 
- chunk s04_shock_0031 vi: missing [], extra ['3', '3'] — EN 
- chunk s04_shock_0033 lo: missing [], extra ['2'] — EN 
- chunk s04_shock_0033 vi: missing [], extra ['2'] — EN 
- chunk s04_shock_0034 vi: missing [], extra ['1'] — EN 
- chunk s04_shock_0035 lo: missing [], extra ['1', '1000'] — EN 
- chunk s04_shock_0035 vi: missing [], extra ['1', '1000', '2'] — EN 
- chunk s06_stroke_syndrome_in_emergency_0010 km: missing [], extra ['4', '4', '4'] — EN 
- chunk s06_stroke_syndrome_in_emergency_0011 km: missing [], extra ['4'] — EN 
- chunk s06_stroke_syndrome_in_emergency_0018 vi: missing [], extra ['1', '2', '3', '4', '5'] — EN 
- chunk s06_stroke_syndrome_in_emergency_0023 km: missing ['24'], extra [] — EN `24` ...Treatment of elevated blood pressure in the first 24 hours of an ischemic stroke is reserved for those with mali...
- chunk s07_coma_0020 km: missing [], extra ['3'] — EN 
- chunk s08_allergic_reaction_0002 lo: missing [], extra ['4'] — EN 
- chunk s08_allergic_reaction_0017 vi: missing [], extra ['0.9'] — EN 
- chunk s09_general_management_of_poisoning_0015 vi: missing [], extra ['1', '2', '3', '4'] — EN 
- chunk s09_general_management_of_poisoning_0023 km: missing [], extra ['4'] — EN 
- chunk s09_general_management_of_poisoning_0023 lo: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0009 km: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0010 km: missing [], extra ['1'] — EN 
- chunk s10_paracetamol_poisoning_0010 vi: missing [], extra ['1'] — EN 
- chunk s10_paracetamol_poisoning_0020 lo: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0021 km: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0021 lo: missing [], extra ['4'] — EN 
- chunk s10_paracetamol_poisoning_0024 lo: missing ['1', '1'], extra [] — EN `1` ...wn ingestion; Sent APAP levels; Sent transaminase, PT; Give 1st dose NAC | | Level available <8h; Plot on nomogram | Leve...
- chunk s10_paracetamol_poisoning_0024 vi: missing ['1', '1'], extra [] — EN `1` ...wn ingestion; Sent APAP levels; Sent transaminase, PT; Give 1st dose NAC | | Level available <8h; Plot on nomogram | Leve...
- chunk s12_organophosphate_and_carbamate_insecticid_0008 vi: missing [], extra ['3'] — EN 
- chunk s12_organophosphate_and_carbamate_insecticid_0014 km: missing [], extra ['5', '5'] — EN 
- chunk s12_organophosphate_and_carbamate_insecticid_0014 vi: missing [], extra ['5', '5'] — EN 
- chunk s12_organophosphate_and_carbamate_insecticid_0017 lo: missing [], extra ['1'] — EN 
- chunk s12_organophosphate_and_carbamate_insecticid_0017 vi: missing [], extra ['1', '6'] — EN 
- chunk s13_methanol_and_ethylene_glycol_intoxicatio_0011 vi: missing [], extra ['2', '3'] — EN 
- chunk s13_methanol_and_ethylene_glycol_intoxicatio_0014 vi: missing [], extra ['4'] — EN 
- chunk s13_methanol_and_ethylene_glycol_intoxicatio_0015 vi: missing ['2', '2'], extra [] — EN `2` ...- Occult methanol exposure can often be ruled out before 2nd dose is needed - Disadvantages: - Blurry vision - Transie...
- chunk s13_methanol_and_ethylene_glycol_intoxicatio_0016 lo: missing [], extra ['10'] — EN 
- chunk s13_methanol_and_ethylene_glycol_intoxicatio_0017 vi: missing [], extra ['4'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0011 lo: missing [], extra ['2', '5'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0013 km: missing [], extra ['6', '6'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0013 lo: missing [], extra ['6'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0024 km: missing [], extra ['6'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0024 lo: missing [], extra ['6'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0024 vi: missing [], extra ['6'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0028 km: missing [], extra ['300'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0029 km: missing [], extra ['3'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0029 lo: missing [], extra ['1', '3'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0029 vi: missing [], extra ['3'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0031 vi: missing [], extra ['2'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0032 km: missing [], extra ['5'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0035 vi: missing [], extra ['3'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0043 km: missing [], extra ['4'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0046 vi: missing [], extra ['5'] — EN 
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0053 km: missing ['62', '62'], extra [] — EN `62` ...demonstrating improved hemodynamics with sodium bicarbonate.62 If administered, ventilatory rate should be increased to co...
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0055 km: missing ['20', '23'], extra [] — EN `20` ...f alteplase 50 milligrams IV to be safe and effective, with 20 of 23 patients demonstrating ROSC.73–75 High-quality compre...; `23` ...plase 50 milligrams IV to be safe and effective, with 20 of 23 patients demonstrating ROSC.73–75 High-quality compressions...
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0060 km: missing ['1', '1'], extra [] — EN `1` ...mpressions  Assess rhythm  VF/pulseless VT  - Defibrillate: 1st shock 360 J monophasic, 200 J biphasic  - CPR after shock...
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0060 lo: missing ['1', '1'], extra [] — EN `1` ...mpressions  Assess rhythm  VF/pulseless VT  - Defibrillate: 1st shock 360 J monophasic, 200 J biphasic  - CPR after shock...
- chunk s14_cardiopulmonary_arrest_basic_and_advance_0060 vi: missing ['1', '1'], extra [] — EN `1` ...mpressions  Assess rhythm  VF/pulseless VT  - Defibrillate: 1st shock 360 J monophasic, 200 J biphasic  - CPR after shock...
- chunk s15_acute_metabolic_complication_of_diabetes_0011 lo: missing [], extra ['1', '2'] — EN 
- chunk s15_acute_metabolic_complication_of_diabetes_0012 lo: missing [], extra ['1'] — EN 
- chunk s15_acute_metabolic_complication_of_diabetes_0014 km: missing [], extra ['1', '1'] — EN 
- chunk s15_acute_metabolic_complication_of_diabetes_0015 km: missing [], extra ['1'] — EN 
- chunk s15_acute_metabolic_complication_of_diabetes_0015 lo: missing [], extra ['1'] — EN 
- chunk s15_acute_metabolic_complication_of_diabetes_0015 vi: missing [], extra ['1', '1'] — EN 
- chunk s16_traumatism_in_adult_0006 vi: missing [], extra ['4', '5'] — EN 
- chunk s16_traumatism_in_adult_0023 lo: missing [], extra ['2'] — EN 
- chunk s16_traumatism_in_adult_0028 km: missing [], extra ['6'] — EN 
- chunk s17_initial_management_of_head_trauma_0003 lo: missing ['5', '9'], extra ['00', '00', '17', '21'] — EN `5` ...e scene. TBIs in Cambodia are on the rise, 34% occur during 5-9pm and 40% during the weekend; while the vast majority is ...; `9` ...larly lethal; the overall mortality rate is estimated to be 90%, with 70% of deaths occurring at the scene. TBIs in Cambo...
## qa: `out/offline/qa_bank.jsonl`

| lang | texts | with native digits | digits converted | decimal commas fixed | unit words -> abbreviations | numbers OK | extra numbers |
|---|---|---|---|---|---|---|---|
| km | 30875 | 0 | 0 | 0 | 0 | 30852 (99.9%) | 176 |
| lo | 30875 | 0 | 0 | 0 | 0 | 30859 (99.9%) | 152 |
| vi | 30875 | 0 | 0 | 0 | 0 | 30855 (99.9%) | 82 |

### Missing or extra numbers (464 texts; first 100)

- qa s01_assessment_the_patients_in_emergency_roo_0003_q00 answer lo: missing [], extra ['5'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0020_q03 answer km: missing [], extra ['5'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0023_q01 question km: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0023_q01 question lo: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0025_q09 answer km: missing [], extra ['8'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 answer km: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 question km: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 paraphrase1 km: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 answer lo: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 question lo: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0028_q02 paraphrase1 lo: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0029_q02 answer km: missing [], extra ['4'] — EN 
- qa s01_assessment_the_patients_in_emergency_roo_0029_q02 answer lo: missing [], extra ['4'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0007_q00 answer km: missing [], extra ['1', '5'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0007_q01 answer km: missing [], extra ['15', '2'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0007_q02 answer km: missing [], extra ['10', '60'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0007_q04 answer km: missing [], extra ['10', '15'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0007_q05 answer km: missing [], extra ['10', '80'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0017_q00 answer km: missing [], extra ['5'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0017_q00 answer lo: missing [], extra ['5'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0018_q02 answer lo: missing [], extra ['5'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0026_q10 question km: missing [], extra ['2'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0029_q04 answer km: missing [], extra ['90'] — EN 
- qa s02_oxygen_therapy_and_respiratory_supports_0033_q05 answer vi: missing [], extra ['20'] — EN 
- qa s03_early_warning_score_in_hospital_0003_q02 answer km: missing [], extra ['6'] — EN 
- qa s03_early_warning_score_in_hospital_0009_q00 answer lo: missing [], extra ['2'] — EN 
- qa s03_early_warning_score_in_hospital_0009_q01 paraphrase1 km: missing ['2'], extra [] — EN `2` ...What does a qSOFA score of 2 or more indicate?...
- qa s03_early_warning_score_in_hospital_0019_q01 answer km: missing [], extra ['8'] — EN 
- qa s03_early_warning_score_in_hospital_0022_q00 answer lo: missing [], extra ['2'] — EN 
- qa s04_shock_0006_q00 question lo: missing [], extra ['4'] — EN 
- qa s04_shock_0006_q00 paraphrase1 lo: missing [], extra ['4'] — EN 
- qa s04_shock_0012_q04 answer lo: missing [], extra ['4'] — EN 
- qa s04_shock_0020_q00 paraphrase1 km: missing [], extra ['0'] — EN 
- qa s04_shock_0030_q02 answer km: missing [], extra ['2'] — EN 
- qa s04_shock_0030_q02 answer lo: missing [], extra ['2'] — EN 
- qa s04_shock_0030_q02 answer vi: missing [], extra ['2'] — EN 
- qa s04_shock_0030_q04 answer lo: missing [], extra ['2'] — EN 
- qa s05_hemorrhagic_shock_0018_q00 question lo: missing [], extra ['1'] — EN 
- qa s05_hemorrhagic_shock_0022_q00 answer km: missing [], extra ['2'] — EN 
- qa s06_stroke_syndrome_in_emergency_0010_q00 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0010_q01 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0010_q02 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0010_q03 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0011_q01 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0042_q02 answer km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0044_q00 question km: missing [], extra ['4'] — EN 
- qa s06_stroke_syndrome_in_emergency_0044_q07 question km: missing [], extra ['1'] — EN 
- qa s06_stroke_syndrome_in_emergency_0044_q07 question lo: missing [], extra ['1'] — EN 
- qa s07_coma_0002_q03 paraphrase0 km: missing [], extra ['2'] — EN 
- qa s08_allergic_reaction_0002_q01 answer lo: missing [], extra ['4'] — EN 
- qa s08_allergic_reaction_0017_q05 answer vi: missing [], extra ['0.9'] — EN 
- qa s08_allergic_reaction_0024_q02 answer km: missing [], extra ['1'] — EN 
- qa s08_allergic_reaction_0024_q02 answer lo: missing [], extra ['1'] — EN 
- qa s08_allergic_reaction_0024_q02 answer vi: missing [], extra ['1'] — EN 
- qa s09_general_management_of_poisoning_0033_q01 question km: missing [], extra ['1'] — EN 
- qa s09_general_management_of_poisoning_0033_q01 question lo: missing [], extra ['1'] — EN 
- qa s09_general_management_of_poisoning_0033_q01 question vi: missing [], extra ['1'] — EN 
- qa s09_general_management_of_poisoning_0036_q00 paraphrase0 km: missing ['1'], extra [] — EN `1` ...poisoning 1st trimester pregnancy?...
- qa s09_general_management_of_poisoning_0036_q00 paraphrase0 lo: missing ['1'], extra [] — EN `1` ...poisoning 1st trimester pregnancy?...
- qa s09_general_management_of_poisoning_0036_q00 paraphrase0 vi: missing ['1'], extra [] — EN `1` ...poisoning 1st trimester pregnancy?...
- qa s09_general_management_of_poisoning_0036_q01 paraphrase0 km: missing ['2'], extra [] — EN `2` ...2nd trimester poisoning risks?...
- qa s09_general_management_of_poisoning_0036_q01 paraphrase0 lo: missing ['2'], extra [] — EN `2` ...2nd trimester poisoning risks?...
- qa s09_general_management_of_poisoning_0036_q01 paraphrase0 vi: missing ['2'], extra [] — EN `2` ...2nd trimester poisoning risks?...
- qa s09_general_management_of_poisoning_0036_q02 paraphrase0 km: missing ['3'], extra [] — EN `3` ...3rd trimester poisoning risk?...
- qa s09_general_management_of_poisoning_0036_q02 paraphrase0 lo: missing ['3'], extra [] — EN `3` ...3rd trimester poisoning risk?...
- qa s09_general_management_of_poisoning_0036_q02 paraphrase0 vi: missing ['3'], extra [] — EN `3` ...3rd trimester poisoning risk?...
- qa s10_paracetamol_poisoning_0003_q06 question lo: missing [], extra ['3'] — EN 
- qa s10_paracetamol_poisoning_0008_q03 paraphrase1 lo: missing [], extra ['2'] — EN 
- qa s10_paracetamol_poisoning_0022_q06 paraphrase1 km: missing ['60'], extra [] — EN `60` ...A 60kg patient has received the initial dose of Muclear. How man...
- qa s10_paracetamol_poisoning_0024_q00 answer km: missing [], extra ['1'] — EN 
- qa s10_paracetamol_poisoning_0024_q00 question km: missing [], extra ['1'] — EN 
- qa s10_paracetamol_poisoning_0024_q00 paraphrase0 km: missing [], extra ['1'] — EN 
- qa s11_methamphetamines_poisoning_0003_q02 paraphrase1 km: missing [], extra ['6'] — EN 
- qa s12_organophosphate_and_carbamate_insecticid_0015_q00 answer km: missing ['6'], extra [] — EN `6` ... IV, and may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q00 answer lo: missing ['6'], extra [] — EN `6` ... IV, and may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q00 answer vi: missing ['6'], extra [] — EN `6` ... IV, and may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q01 answer lo: missing ['6'], extra [] — EN `6` ... IV, and may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q01 answer vi: missing ['6'], extra [] — EN `6` ... IV, and may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q02 answer km: missing ['6'], extra [] — EN `6` ...lidoxime may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q02 answer lo: missing ['6'], extra [] — EN `6` ...lidoxime may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0015_q02 answer vi: missing ['6'], extra [] — EN `6` ...lidoxime may be repeated in 1 hour if necessary, then every 6 hours as needed....
- qa s12_organophosphate_and_carbamate_insecticid_0017_q03 answer lo: missing [], extra ['1', '6'] — EN 
- qa s13_methanol_and_ethylene_glycol_intoxicatio_0013_q04 answer vi: missing ['12', '12'], extra [] — EN `12` ...The maintenance dose of fomepizole is 10 mg/kg every 12 hours for 4 doses, then 15 mg/kg every 12 hours until metha...
- qa s13_methanol_and_ethylene_glycol_intoxicatio_0015_q08 answer km: missing [], extra ['2'] — EN 
- qa s13_methanol_and_ethylene_glycol_intoxicatio_0015_q08 answer lo: missing [], extra ['2'] — EN 
- qa s13_methanol_and_ethylene_glycol_intoxicatio_0015_q08 paraphrase0 vi: missing ['2'], extra [] — EN `2` ...Ethanol methanol 2nd line?...
- qa s13_methanol_and_ethylene_glycol_intoxicatio_0017_q00 answer km: missing ['4'], extra [] — EN `4` ...c acid is given at 50 mg (or 1–2 mg/kg) intravenously every 4 hours for 24 hours....
- qa s14_cardiopulmonary_arrest_basic_and_advance_0032_q02 paraphrase0 km: missing ['2'], extra [] — EN `2` ...Procainamide 2nd dose timing?...
- qa s14_cardiopulmonary_arrest_basic_and_advance_0032_q02 paraphrase0 lo: missing ['2'], extra [] — EN `2` ...Procainamide 2nd dose timing?...
- qa s14_cardiopulmonary_arrest_basic_and_advance_0032_q02 paraphrase0 vi: missing ['2'], extra [] — EN `2` ...Procainamide 2nd dose timing?...
- qa s14_cardiopulmonary_arrest_basic_and_advance_0035_q02 answer km: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0035_q02 answer lo: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0035_q02 answer vi: missing [], extra ['3'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0036_q03 answer lo: missing [], extra ['2'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0036_q03 question lo: missing [], extra ['2'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0043_q02 answer km: missing [], extra ['4'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0046_q02 answer vi: missing [], extra ['5'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0053_q07 answer vi: missing [], extra ['62'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0055_q00 answer lo: missing [], extra ['72'] — EN 
- qa s14_cardiopulmonary_arrest_basic_and_advance_0058_q02 answer lo: missing [], extra ['1', '3'] — EN 
