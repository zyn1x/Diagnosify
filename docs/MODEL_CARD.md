# DDXPlus adult research classifiers

## Direct entry

Run 12a0ac271e8b4760a8b43e34bfc47749 uses multinomial logistic regression with temperature scaling. On 6,000 held-out masked adult simulator records, top-1 accuracy was 88.97%, top-3 96.98%, top-5 98.23%, macro F1 0.8933 and weighted F1 0.8886 before withholding. Log loss fell from 0.27037 to 0.26566 with calibration. Brier score was 0.13117 and ECE 0.01053. With no history and at most one, three or five symptom tokens, accuracy was 34.20%, 77.97% and 91.13% respectively. A token may describe one value of a multi-select field. Sampling differs from the replay experiment.

The model returned 5,114 rankings. After automatic warning exclusions, 3,325 remained and 3,153 matched the simulated label at rank one. Coverage differs by condition, including zero displayed rankings among 12 cases of the release label Larygospasm. See [per-class metrics](PARTIAL_EVALUATION.md). This test reused the project's held-out synthetic split. It cannot establish performance on actual patient reports. People choose what to report differently from random masking. Only one primary label is modeled, without a healthy category, other diagnoses or comorbidity probabilities.

## Complete-record replay

Local MLflow run c4550b39bbac4354bc5fc0346c25eaad. Reproduce with ML_PIPELINE.md. Logistic regression (C=1) achieved validation macro F1 0.99507 versus XGBoost 0.99292, random forest 0.98888 and CatBoost 0.98812. Two settings per family, seed 42. The winner was selected before viewing test results.

On 6,000 complete synthetic test observations across 47 labels, accuracy was 0.9980, macro F1 0.99794, weighted F1 0.99799, macro precision 0.99832, recall 0.99766 and specificity 0.99996. Top-3 and top-5 both reached 1.0. Log loss decreased from 0.01370 to 0.00793 with temperature scaling. Brier score 0.00348, ECE 0.00077. All observations exceeded or met the exploratory 0.5 cutoff. Average synthetic differential mass on the top prediction was only 0.26953. The primary target and differential distribution are distinct.

These results measure recovery of a simulator's labels given its complete evidence patterns. They establish no clinical performance, prevalence, general population coverage or patient-level calibration. A narrow, patterned simulator may encode shortcuts. Never use this artifact for triage, treatment or clinical decisions. SHAP contributions describe model behavior without establishing medical causality.

A seeded stress test retained up to 1, 3 or 5 random tokens from each test record. Accuracy fell to 8.72%, 39.27% and 70.58% respectively. Average top scores were 18.60%, 30.40% and 48.47%. Missingness changes calibration substantially. This complete-record artifact is restricted to isolated synthetic replay. Audit includes absolute SHAP contributions over 20 complete records with 100 background observations.

## Separate NHAMCS experiment

See [the 2016-2022 survey integration and training guide](NHAMCS.md) and [held-out results](NHAMCS_EVALUATION.md). This model has a distinct input contract and output vocabulary.
