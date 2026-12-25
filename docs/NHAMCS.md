# NHAMCS emergency department comparison

This optional model estimates a distribution over **nine groups of recorded primary ED codes**. It is a coding experiment for synthetic check-ins. It has no clinical validation and should never guide treatment or triage. See [annual cohort sizes, feature comparisons and group metrics](NHAMCS_EVALUATION.md).

## Data and reproduction

Source: CDC/NCHS, National Hospital Ambulatory Medical Care Survey, emergency department public-use files, 2016 through 2022. See the [CDC documentation](https://www.cdc.gov/nchs/nhamcs/documentation/index.html), [Stata releases](https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Dataset_Documentation/NHAMCS/stata/) and [2022 codebook](https://ftp.cdc.gov/pub/Health_Statistics/NCHS/dataset_documentation/nhamcs/doc22-ed-508.pdf). Use for statistical analysis only. Do not attempt reidentification.

Run from the repository root with Python 3.13 and the locked training group. The download flag fetches missing annual Stata archives. Omit it for offline operation when the archives are present. Each SHA-256 digest pins the bytes obtained during the original download. These are local reproducibility checks, not CDC signatures. No downloaded scripts are executed.

```powershell
uv sync --locked --group training
.venv\Scripts\python.exe -m ml_training.nhamcs --download
docker compose up -d --build --wait
```

Recreate the ml service after replacing the cached model with another fit. The loader reads just the DTA member of each ZIP into memory. The data directory stays out of Git and Docker build contexts. Only the aggregate evaluation and code belong in source control. The local non-pickle bundle is artifacts/serving/nhamcs.npz. Its schema, feature order, labels, dimensions, scales and numeric values are checked independently from DDXPlus. Test-set probabilities from the NumPy implementation must match sklearn before replacement.

## Cohort and contract

* Use AGE 18–94, a valid DIAG1 prefix, PRDIAG1 equal to zero, at least one mapped complaint and two usable measurements. An ED visit is the unit of analysis. There are 123,040 source visits and 40,669 eligible visits. Repeat patients cannot be ruled out across years.
* Use up to five RFV fields. Integer division by ten maps detailed codes to broad groups, including for 2018 where the separate broad fields were unavailable. The 17 mappings in [the shared schema](../ml_service/nhamcs.py) are approximate. For example, throat complaints can be broader than a sore throat. Other reasons for visit are ignored. No diagnosis text or subsequent procedures enter the predictors.
* History signals include HIV, diabetes of any recorded type, hyperlipidemia, depression, hypertension, heart failure and COPD. These are encounter-level chronic-condition flags. They can include conditions recognized during the visit, creating possible target leakage. They cannot establish what the person knew on arrival. See the variant without history. Only positive reports activate features. Unknown, unasked and explicitly absent remain distinct in the application.
* Use initial temperature in Celsius converted from tenths of Fahrenheit, pulse, respiratory rate, systolic and diastolic blood pressure and oxygen saturation. Drop nonpositive, sentinel and out-of-range values, including 998 Doppler entries. Ignore both pressures in inconsistent survey pairs. Reject inconsistent submitted pairs. Missing values use training medians and explicit missing indicators. These are encoding checks with no clinical interpretation. Glucose, height and weight do not enter the model.
* Group the primary ICD-10-CM code by A/B plus U07, I, J, K, M, N, R, S/T or remaining codes. R includes symptom-based diagnoses. This outcome is distinct from the 47 synthetic labels. Never average the models' scores.

## Evaluation and limits

Train multinomial logistic regression with L2 regularization. Use training-only scaling, clipped deviations and absolute vital deviations. Compare inverse regularization strengths 0.01, 0.1, 1 and 10 by 2021 log loss. Report the fixed models on 2022, including a training-frequency baseline and feature ablations. Top-3 measures whether the recorded group appears in the first three ranks. Brier sums squared errors over groups. ECE uses ten equal-width confidence bins. The paired bootstrap samples visits with replacement 2,000 times using seed 42.

The results describe an unweighted selected sample, not population prevalence. Sampling design, repeat visits, coding changes, the pandemic, missingness and differences between triage measurements and home inputs limit transfer. Most visits have all six measurements. Performance with two inputs may differ substantially. The evaluation does not simulate the app's additional eligibility or emergency rules. Several groups have very low recall. No external or prospective clinical validation has been performed.

## Local comparison

In the [checker](http://localhost:5173/check), use a synthetic adult profile with research consent. For example select cough, fever, chills, sore throat and diabetes, then enter pulse 78, oxygen 97 and blood pressure 120/80. Select **Compare with the NHAMCS research model** and save. The checkbox defaults off. The standard direct eligibility rules apply first, including three reported modeled fields with a symptom. Django sends only age, positive mapped codes and supported normalized measurements to FastAPI. The saved comparison shows the inputs used. Missing or invalid comparison responses leave the existing DDXPlus result intact.

Set WITH_NHAMCS=1, WITH_PARTIAL_MODEL=1 and WITH_MODEL=1 when running the synthetic local journey in Playwright against a stack with all three bundles installed. No Gemini access is needed.
