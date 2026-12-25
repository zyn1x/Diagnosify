# Partial report evaluation

Run 12a0ac271e8b4760a8b43e34bfc47749 on 6000 masked synthetic adult records. Each row represents a different complete feature signature before masking. Identical partial inputs are possible. Scores below are pre-abstention. The last column counts rows receiving a ranking after the model and direct-entry warning filters. It does not measure clinical safety.

Model returned 5114 rankings before the warning screen. The screen flagged 1993 records including some already withheld. 3325 rankings would be shown (3153 correct top labels).

|Label|Test rows|Precision|Recall|F1|Specificity|Shown|
|---|---:|---:|---:|---:|---:|---:|
|Acute COPD exacerbation / infection|98|0.906|0.888|0.897|0.998|41|
|Acute dystonic reactions|142|1.000|0.979|0.989|1.000|59|
|Acute laryngitis|150|0.938|0.707|0.806|0.999|125|
|Acute otitis media|155|0.889|0.929|0.909|0.997|131|
|Acute pulmonary edema|156|0.979|0.910|0.944|0.999|55|
|Acute rhinosinusitis|79|0.968|0.380|0.545|1.000|67|
|Allergic sinusitis|54|0.946|0.981|0.964|0.999|45|
|Anaphylaxis|147|0.978|0.905|0.940|0.999|96|
|Anemia|294|0.935|0.935|0.935|0.997|214|
|Atrial fibrillation|110|0.982|0.991|0.986|1.000|32|
|Boerhaave|119|0.902|0.924|0.913|0.998|40|
|Bronchiectasis|110|0.866|0.882|0.874|0.997|12|
|Bronchitis|152|0.885|0.862|0.873|0.997|41|
|Bronchospasm / acute asthma exacerbation|65|0.690|0.892|0.779|0.996|9|
|Chagas|41|0.833|0.854|0.843|0.999|28|
|Chronic rhinosinusitis|133|0.722|0.955|0.822|0.992|117|
|Cluster headache|132|0.945|0.909|0.927|0.999|109|
|Ebola|3|1.000|1.000|1.000|1.000|1|
|Epiglottitis|101|0.979|0.941|0.960|1.000|51|
|GERD|143|0.950|0.930|0.940|0.999|50|
|Guillain-Barré syndrome|80|0.976|1.000|0.988|1.000|19|
|HIV (initial infection)|157|0.979|0.892|0.933|0.999|132|
|Influenza|146|0.949|0.897|0.923|0.999|126|
|Inguinal hernia|127|0.960|0.945|0.952|0.999|110|
|Larygospasm|12|1.000|1.000|1.000|1.000|0|
|Localized edema|168|0.970|0.976|0.973|0.999|146|
|Myasthenia gravis|59|0.966|0.949|0.957|1.000|9|
|Myocarditis|66|0.821|0.833|0.827|0.998|10|
|PSVT|119|0.991|0.899|0.943|1.000|74|
|Pancreatic neoplasm|156|0.935|0.917|0.926|0.998|137|
|Panic attack|177|0.970|0.915|0.942|0.999|69|
|Pericarditis|160|0.780|0.931|0.849|0.993|38|
|Pneumonia|141|0.963|0.922|0.942|0.999|62|
|Possible NSTEMI / STEMI|168|0.837|0.762|0.798|0.996|63|
|Pulmonary embolism|156|0.955|0.962|0.958|0.999|15|
|Pulmonary neoplasm|123|0.920|0.846|0.881|0.998|29|
|SLE|76|0.985|0.882|0.931|1.000|45|
|Sarcoidosis|116|0.932|0.948|0.940|0.999|80|
|Scombroid food poisoning|116|0.904|0.974|0.938|0.998|85|
|Spontaneous pneumothorax|66|0.931|0.818|0.871|0.999|21|
|Spontaneous rib fracture|32|0.929|0.812|0.867|1.000|11|
|Stable angina|146|0.576|0.671|0.620|0.988|39|
|Tuberculosis|80|0.841|0.863|0.852|0.998|7|
|URTI|399|0.878|0.922|0.900|0.991|361|
|Unstable angina|182|0.676|0.538|0.599|0.992|59|
|Viral pharyngitis|372|0.776|0.970|0.863|0.982|241|
|Whooping cough|16|0.941|1.000|0.970|1.000|14|
