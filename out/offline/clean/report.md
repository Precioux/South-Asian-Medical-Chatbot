# Q&A bank cleaning

5752 items in, **5445 out** (`out/offline/qa_bank.clean.jsonl`).

- meta questions dropped: 16
- same-question same-answer items merged into another item: 291 (246 groups; their questions/paraphrases kept as `alt_questions`)
- confusable items (question cosine >= 0.92 to an item with a different answer): 367; rewritten: 336, accepted after the pick check: 161 (failed pick 85, number leak 2)
- rewrites whose translation failed (old question kept in that language): km 7, lo 1, vi 1

## Dropped meta questions

- What types of algorithms are mentioned in this excerpt?
- Give examples of systemic poisons listed in this excerpt.
- Give examples of cancerogenic substances listed in this excerpt.
- According to this excerpt, what age range defines a 'child' for CPR purposes?
- What is this guideline section about?
- Who authored this guideline section on hyperosmolar hyperglycemia state?
- What are the two serious acute complications of diabetes mentioned in this excerpt?
- Who authored this guideline section on snake bites?
- A 70-year-old patient is diagnosed with SVT. According to this excerpt, how does their risk compare to a younger person?
- A woman is diagnosed with SVT. According to this excerpt, how does her risk compare to a man?
- What are the two main types of tachycardia mentioned in this excerpt?
- What types of LMWH are mentioned in the excerpt?
- What are the cardiovascular risk factors listed in this excerpt?
- According to this excerpt, what symptoms indicate a need for surgery in aortic stenosis?
- Name some other causes of pericarditis listed in the excerpt.
- According to this excerpt, is decision making based solely on former FDA categories recommended?

## Rewrites (first 25 accepted)

- What does the L in the L-M-N-O-P mnemonic stand for in emergency resuscitation?  ->  **During emergency resuscitation, what do the 'Laboratory studies' ('L') in the L-M-N-O-P mnemonic cover?**
- What is the purpose of the L-M-N-O-P mnemonic in emergency resuscitation?  ->  **What is the purpose of the L-M-N-O-P mnemonic for resuscitation monitoring in the emergency room?**
- What should you do regarding patient positioning?  ->  **What should you do regarding patient positioning during initial assessment in the emergency room?**
- What is the first step for external bleeding?  ->  **What is the first step for external bleeding in the emergency room?**
- What should be considered if the cause of a patient's condition is unknown?  ->  **If the cause of a patient's condition is unknown during initial assessment, what should be considered regarding potential injury?**
- How is arterial oxygen partial pressure measured?  ->  **How is arterial oxygen partial pressure measured using a blood gas analyzer?**
- What oxygen flow rates are recommended for nasal cannula in adults?  ->  **What oxygen flow rates are recommended for nasal cannula in adults requiring supplemental oxygen?**
- What pulse rate gets a score of 3 in NEWS-2?  ->  **What pulse rate gets a score of 3 on the NEWS-2 in hospital?**
- What NEWS-2 score should prompt consideration of sepsis?  ->  **What NEWS-2 score should prompt consideration of sepsis in hospital?**
- What is recommended for positioning a patient?  ->  **What is recommended for positioning a patient according to their pathology?**
- What are the neurologic signs of tissue hypoperfusion in shock?  ->  **What are the neurologic signs of shock?**
- What findings might suggest hypovolemic shock?  ->  **What findings might suggest hypovolemic shock in a patient?**
- What EKG findings suggest cardiogenic shock in a patient with undifferentiated shock?  ->  **What EKG findings suggest cardiogenic shock specifically in a patient with undifferentiated shock and clinical signs of cardiac origin?**
- What findings suggest cardiogenic shock in a patient with undifferentiated shock?  ->  **What findings besides EKG suggest cardiogenic shock in a patient with undifferentiated shock?**
- What SOFA score is associated with a mortality greater than 90%?  ->  **What SOFA score in shock is associated with a mortality greater than 90%?**
- What are the two main categories of treatment for hypovolemic shock?  ->  **What are the two main treatment categories for hypovolemic shock?**
- What should people do to prevent infection-related shock?  ->  **What should people do to prevent infection-related shock from bacterial, fungal or parasitic infections?**
- What blood volume loss defines Class I hemorrhage?  ->  **What blood volume loss defines Class I hemorrhage in a patient with a total blood volume of approximately 3850ml?**
- What INR value reliably predicts the need for massive transfusion?  ->  **What INR value reliably predicts the need for massive transfusion in hemorrhagic shock?**
- What monitoring is recommended for a patient with hemorrhagic shock?  ->  **What monitoring is recommended for a patient during resuscitation for hemorrhagic shock?**
- What is the cause of intracerebral hemorrhage (ICH)?  ->  **What causes intracerebral hemorrhage (ICH) specifically due to weakened blood vessels?**
- What are some frequent causes of intracerebral hemorrhage (ICH)?  ->  **What are some frequent causes of intracerebral hemorrhage (ICH) in stroke?**
- What are the two main objectives in the management of ischemic stroke?  ->  **What are the two initial objectives in the management of ischemic stroke?**
- How is cerebral perfusion pressure (CPP) calculated?  ->  **How is cerebral perfusion pressure (CPP) calculated in coma?**
- What GCS score is typically indicative of coma?  ->  **What GCS score is indicative of any coma?**

## Rejected rewrites (first 10)

- When assessing circulation, what should you obtain?  ->  When assessing circulation in the emergency room, what should you obtain? (pick ok False, leak [])
- What aspects of the abdomen should be observed and inspected?  ->  When assessing a patient, what aspects of the abdomen should be observed and inspected? (pick ok False, leak [])
- What should be considered if the cause of a patient's condition is unknown?  ->  When the cause of a patient's condition is unknown in the emergency room, what should be considered? (pick ok False, leak [])
- How is oxygen partial pressure measured?  ->  How is oxygen partial pressure measured using a machine? (pick ok False, leak [])
- What oxygen flow rate should be used with a nasal cannula?  ->  What oxygen flow rate should be used with a nasal cannula for routine oxygen therapy? (pick ok False, leak [])
- What respiratory rate gets a score of 3 in NEWS-2?  ->  What respiratory rate gets a score of 3 in NEWS-2 in hospital? (pick ok False, leak [])
- What are the two main categories of hypovolemic shock?  ->  What are the two main categories of hypovolemic shock? (pick ok True, leak [])
- What cutaneous signs suggest tissue hypoperfusion in shock?  ->  What cutaneous signs suggest tissue hypoperfusion in shock? (pick ok True, leak [])
- What imaging findings suggest hypovolemic shock?  ->  What imaging findings suggest hypovolemic shock? (pick ok True, leak [])
- What clinical signs suggest tension pneumothorax?  ->  What clinical signs suggest tension pneumothorax in shock? (pick ok False, leak [])
