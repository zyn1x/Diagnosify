# NHAMCS ED research evaluation

Bundle 66f5dc4a85d5c1ba. Adult visits with a mapped complaint, at least two supported measurements and a usable primary code without a probable or rule-out flag. Complete means all six measurements. Counts are unweighted.

|Year|Source visits|Eligible|Complete vitals|
|---|---:|---:|---:|
|2016|19467|6525|5826|
|2017|16709|5497|5036|
|2018|20291|6790|6180|
|2019|19481|6319|5837|
|2020|14860|4927|4540|
|2021|16207|5437|5061|
|2022|16025|5174|4799|

Fit on 30058 visits from 2016–2020. Selected C per variant by 2021 log loss on 5437 visits. Evaluated on 5174 visits in 2022. Age is included in all fitted variants. Lower loss, Brier and ten-bin calibration error are better.

|Features|C|Top 1|Top 3|Macro F1|Log loss|Brier|ECE|
|---|---:|---:|---:|---:|---:|---:|---:|
|Training prior|-|0.3467|0.5922|0.0572|2.0036|0.8238|0.0080|
|Symptoms|1.0|0.4256|0.7764|0.2258|1.6334|0.7424|0.0279|
|Symptoms + history|10.0|0.4264|0.7799|0.2371|1.6196|0.7389|0.0394|
|Symptoms + vitals|1.0|0.4267|0.7837|0.2405|1.6146|0.7364|0.0340|
|Full|10.0|0.4291|0.7907|0.2515|1.6036|0.7338|0.0337|

Adding vitals reduced mean log loss by 0.0159 (exploratory paired visit bootstrap 95% interval 0.0098 to 0.0222, ignoring survey clustering).

|Primary code group|Support|Precision|Recall|F1|
|---|---:|---:|---:|---:|
|Infectious and parasitic diseases including U07|465|0.263|0.011|0.021|
|Circulatory system|210|0.494|0.200|0.285|
|Respiratory system|481|0.426|0.696|0.529|
|Digestive system|424|0.139|0.012|0.022|
|Musculoskeletal and connective tissue|344|0.470|0.756|0.580|
|Genitourinary system|328|0.250|0.009|0.018|
|Symptoms, signs or abnormal findings|1794|0.434|0.812|0.566|
|Injury, poisoning and related consequences|339|0.312|0.029|0.054|
|Other primary codes|789|0.350|0.131|0.190|

These are ED coding outcomes, not validated disease probabilities. See [methods and limitations](NHAMCS.md).
