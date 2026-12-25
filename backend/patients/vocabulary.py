"""Adapted DDXPlus vocabulary. Stable IDs preserve old patient records."""

from .choices import OPTIONS

SYMPTOMS = """9 Swollen or tender lymph nodes
13 Progressively worsening symptoms over two weeks
14 Chest pain at rest
23 Pauses in breathing during sleep
30 Abdominal bloating
32 Reduced appetite
33 Pain eased by leaning forward
38 Jaw weakness or pain
39 Recent confusion or disorientation
42 Exposure to a known allergen
43 Loss of consciousness with convulsions
45 Coughing up blood
50 Increased sweating
51 Diarrhea or frequent stools
52 Double vision
53 Pain related to the current concern
54 Pain characteristics
55 Pain location
56 Pain intensity
57 Locations where pain spreads
58 Precision of pain location
59 Speed of pain onset
63 Difficulty speaking or articulating words
64 Breathlessness with minimal exertion
65 Difficulty swallowing
66 Breathing difficulty
67 Waking at night choking or short of breath
74 Widespread eye redness
75 Choking or suffocation
76 Dizziness
77 Cough with more or discolored sputum
82 Lightheadedness or feeling faint
83 Facial or eye muscle weakness
84 Weakness in both arms or both legs
88 Exhaustion preventing usual activities
89 Persistent fatigue or unrefreshing sleep
90 Muscle weakness worse with fatigue or stress
91 Fever
92 Sudden cheek flushing
93 Foot numbness or tingling
94 Chills
96 Recent weight gain
97 Sore throat
103 Loss of smell
111 Intense fear of dying
112 Noisy inhalation after coughing
114 Irritability or unstable mood
127 Excessive tearing
128 Brief sensation of suffocation with inability to breathe
129 Rash
130 Rash color
131 Peeling skin lesions
132 Rash swelling
133 Skin lesion locations
134 Rash pain intensity
135 Skin lesions larger than 1 cm
136 Itching intensity
140 Black stools
144 Widespread muscle pain
145 Heavy or prolonged periods
148 Nausea
150 Passing stool or gas since symptoms worsened
151 Swelling
152 Swelling locations
154 Unusual paleness
155 Racing heartbeat or skipped beats
156 One-sided facial weakness or paralysis
157 Recent tingling in arms and legs
159 Loss of consciousness
161 New appetite loss or early fullness
162 Unintentional weight loss in three months
163 Vaginal discharge
164 Very irregular heartbeat
166 Vomiting after coughing
168 Difficulty keeping tongue inside mouth
169 Itchy nose or throat
170 Intense eye itching
171 Feeling detached from self or surroundings
172 Difficulty opening eyelids
173 Heartburn or acid reflux sensation
174 Unintentional weight loss or appetite loss
175 New fatigue or generalized discomfort
176 Current or previous limb weakness or paralysis
177 Current or previous numbness or tingling
178 Unusual bleeding or bruising
179 Red blood or clots in stool
180 Loss of control over eye movements
181 Nasal congestion or clear runny nose
182 Yellow or green nasal discharge
188 Pale stool with dark urine
190 Excess salivation
192 Neck spasms or soreness limiting movement
193 Involuntary muscle spasms
194 High-pitched breathing in
201 Cough
202 Whooping sound with cough
203 Intense coughing fits
205 Sudden trouble opening mouth or jaw pain
206 Painful mouth sores
210 Vomiting blood or coffee-ground material
211 Repeated vomiting or retching
212 Hoarse or altered voice
214 Wheezing when breathing out
215 Symptoms worse after meals
216 Movement increases pain
217 Worse lying down and better sitting up
218 Worse with exertion and relieved by rest
219 Symptoms worse at night
220 Pain with deep inhalation
221 Pain worse with coughing or straining"""
HISTORY = """0 Recent viral infection
1 Recent oral antibiotics for an ear infection
2 HIV infection
3 Previous pericarditis
4 Personal or family history of croup
5 Previous fluid in lungs
6 Chronic pancreatitis
7 Poor diet
8 Currently on dialysis
10 Recent NSAID use
11 Breastfeeding for more than nine months
12 Severe food allergy
15 Antipsychotic use in the past week
16 Feeling anxious
17 Asian ancestry
18 Cystic fibrosis
19 Hyperthyroidism
20 Rheumatoid arthritis
21 Previous spontaneous pneumothorax
22 Heart valve disease
24 Previous anemia
25 Family history of cluster headaches
26 Family history of anemia
27 Previous sexually transmitted infection
28 Family history of myasthenia gravis
29 Immediate family history of psychiatric illness
31 Severe COPD
34 Active cancer
35 Regular coffee or tea intake
37 Metastatic cancer
40 Contact with a person with whooping cough
41 Contact with similar symptoms in the last two weeks
44 Corticosteroid use
46 Two or more asthma attacks in the past year
47 Crohn’s disease or ulcerative colitis
48 Living with four or more people
49 Daycare attendance or employment
60 Regular energy drink use
61 Current intravenous drug use
62 Regular stimulant use
69 Diabetes
70 Significantly overweight for height
71 High cholesterol or treatment for it
72 COPD flare in the last year
73 Ebola contact in the past month
78 Excessive alcohol intake or alcohol dependence
79 Current cigarette smoking
80 History of depression
81 Chronic anxiety
86 Close family history of allergies or eczema
87 Family history of asthma
95 Parkinson’s disease
98 Hiatal hernia
99 Personal or family history of migraine
100 Hormone use
101 Hospitalization for asthma in the past year
102 High blood pressure as the reason for this visit
104 High blood pressure or treatment for it
105 Previous heart attack or angina
106 Heart failure
107 History of stroke
108 Poor circulation
109 Previous deep vein thrombosis
110 Immobile for over three days in the last four weeks
113 Chronic kidney failure
115 Unprotected sex with multiple partners in six months
116 Cold within the last two weeks
118 Previous pneumonia
119 Chronic sinusitis
120 Nasal polyps
121 Deviated nasal septum
123 Chronic obstructive pulmonary disease (COPD)
124 Asthma or past bronchodilator use
125 Diagnosed gastroesophageal reflux
126 Liver cirrhosis
137 Lymph node removal
138 Fibromyalgia
139 Heart defect
141 First menstrual period before age 12
142 Maternal asthma
143 Exercise four or more times per week
146 New oral anticoagulant use
147 Recent hospital medication for nausea or agitation
149 Calcium channel blocker use
153 Osteoporosis treatment
158 Hormone or endocrine disorder
160 Premature birth or birth complications
165 Family history of pneumothorax
167 Pregnancy or possible pregnancy
183 Rural residence
184 Vasodilator use
185 Previous head injury
186 Obstructive sleep apnea
187 Dark-fleshed fish or Swiss cheese before reaction
189 Sex with HIV-positive partner in past year
191 Former smoker
195 Suburban residence
196 Surgery in the past month
197 Kidney disorder causing protein loss
198 Agricultural work
199 Construction work
200 Mining work
204 International travel in the last four weeks
207 Large city residence
208 Underweight or BMI below 18.5
209 Vaccinations up to date
213 Recent decongestant or stimulant use
222 Daily secondhand smoke exposure
223 Family history of pancreatic cancer
224 Family history of lung cancer
225 Close relative with cardiovascular disease before age 50
226 Predisposition to allergies
227 Immunosuppression"""

LEGACY = {
    201: "cough",
    91: "fever",
    97: "sore-throat",
    76: "dizziness",
    148: "nausea",
    94: "chills",
    129: "rash",
    66: "breathing-difficulty",
    159: "loss-of-consciousness",
}
MULTI = {"E_54", "E_55", "E_57", "E_133", "E_152"}
ALERT = {
    "breathing-difficulty",
    "loss-of-consciousness",
    "chest-discomfort",
    "E_14",
    "E_43",
    "E_45",
    "E_63",
    "E_64",
    "E_67",
    "E_75",
    "E_156",
    "E_194",
    "E_210",
}
CHEST = {"V_55", "V_56", "V_29", "V_170", "V_171", "V_101"}


def build():
    for kind, lines in (("symptom", SYMPTOMS), ("history", HISTORY)):
        for row in lines.splitlines():
            num, name = row.split(" ", 1)
            key = "E_" + num
            code = LEGACY.get(int(num), key)
            yield (
                code,
                {
                    "name": name,
                    "category": kind,
                    "feature": key,
                    "options": OPTIONS.get(key, {}),
                    "multiple": key in MULTI,
                    "alert": code in ALERT,
                },
            )


CATALOGUE = dict(build())
