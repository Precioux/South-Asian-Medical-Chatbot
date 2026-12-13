# Hand decisions, made by looking at the crops. In-image titles are confirmed against MinerU OCR / text layer in build.py.
IN_IMAGE={
 876:"Titrate oxygen in adult",878:"Titrate oxygen in children",880:"Titrate oxygen in neonates",
 1542:"Hospital management of hemorrhagic shock",1821:"MANAGEMENT OF PATIENT WITH STROKE SYNDROME",
 2817:"Organophosphate / Carbamate poisoning",
 3059:"Diagnosis algorithm for methanol poisoning without ABGs",3061:"Diagnosis algorithm for methanol poisoning with ABGs",
 3152:"Adult OHCA Chain of Survival",3160:"Adult IHCA Chain of Survival",
 3196:"Ventricular fibrillation",3197:"Pulseness ventricular tachycardia",
 3250:"Algorithm for VF/ pulseless VT management",
 3295:"Manual left uterine displacement by the one-handed technique from the right of the patient during adult resuscitation.",
 3525:"Treatment hyperosmolar hyperglycemic state (HHS) in adult",
 3730:"Decision making algorithm, peri-arrest situation and trauma",
 3959:"Hemothorax",3977:"Flail Chest",3992:"Rib Fracture",4001:"Pulmonary Contusion",4010:"BLUNT CHEST TRAUMA",
 4731:"Algorithm for the treatment of hypernatremia",4921:"Treatment of Severe Symptomatic Hyponatremia",
 5129:"Treatment of Septic Shock",5314:"Management of a patient with suspected influenza pneumonia in the ICU",
 5937:"Management of STEMI patients",6001:"Normal, Inverted T waves, or ST depression",6381:"Bradycardia",
 6797:"From diagnosis to management",7037:"Diagnostic algorithm for heart failure",
 7099:"Optimising Drug Therapy In Chronic HFrEF",7132:"Management of HFrEF",7260:"Aortic Regurgitation",
 7316:"Management of patients with aortic regurgitation",7420:"Management of patients with severe aortic stenosis",
 7667:"Carpentier's Classification",7742:"Management of patients with severe chronic primary mitral regurgitation",
 7797:"Figure 1. A, Normal left ventricular (LV), left atrial, and aortic (Ao) pressure tracings are shown.",
 7798:"Figure 1. A, Normal left ventricular (LV), left atrial, and aortic (Ao) pressure tracings are shown.",
 7800:"Figure 2. Pathophysiology of MS.",
 7888:"Management of tricuspid regurgitation (TR)",
 8287:"Surgical timing for patient with left-sided infective endocarditis",
}
# caption text printed in a separate caption image
IN_IMAGE_SOURCE_RID={7797:7799,7798:7799}
# Map caption links that are wrong or incomplete (checked on the page image). picture -> caption region ids
CAPTION_FIX={5376:[5379],5382:[5384],5383:[5385],6610:[6612],6613:[6614],5129:[],5366:[5367,5368,5369,5370,5371,5372,5373]}
# captions printed away from their picture (next page / above two paragraphs)
CAPTION_FIX.update({2566:[2563],5983:[5985]})
# headings printed directly above one picture of a pair (map linked both to the left picture)
HEADING_FIX={3271:3269,3272:3270}
CAPTION_FIX.update({3271:[],3272:[]})
