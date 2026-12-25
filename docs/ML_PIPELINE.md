# Offline research experiment

Use Python 3.13 with `uv sync --locked --group training`. Activate .venv from the repository root. Set MLFLOW_DISABLE_TELEMETRY=true. Run each step explicitly.

```mermaid
flowchart LR
 Archives -->|python -m ml_training.dataset| Profile
 Profile -->|python -m ml_training.prepare| Deduplication
 Deduplication --> Reservoir
 Reservoir --> Train
 Reservoir --> Validation --> Selection
 Train --> Optuna --> Selection
 Selection --> Calibration --> HeldOutTest --> MLflow
```

Run `python -m ml_training.train` for the bounded experiment. Preserve the official partitions, discard minors and later occurrences of identical observed features, and use seeded uniform reservoir sampling. Use 24,000 training records, two disjoint 4,000-row validation halves for selection and calibration, and 6,000 test rows. Full-population evaluation requires a separate study.

Scale age by 100, encode release sex and one-hot or multi-hot reported catalogue values. Unreported tokens have zero report count. The representation cannot model explicit negatives. No vitals, diagnosis labels, probabilities, history text or report values enter training. Compare two grid settings per family using Optuna and validation macro F1. Fit a scalar temperature on the second validation half. Calculate multiclass Brier as summed squared error per row and ECE in ten confidence bins. Coverage at 0.5 illustrates a research operating point only.

Artifacts are local trusted files. Never load arbitrary joblib input. Read artifacts/latest to find the run directory and use `mlflow ui --backend-store-uri sqlite:///artifacts/tracking.db --host 127.0.0.1` from the root to inspect runs. Keep the tracking DB, mlruns and artifacts out of Git.
Run python -m ml_training.audit after training to verify loading, measure missingness sensitivity, compute SHAP and register the trusted bundle in local MLflow.
Run python -m ml_training.export to check parity against sklearn on ten saved synthetic records and publish artifacts/serving/model.npz. Only the linear winner has a serving exporter. Recreate the ml container after publishing. Do not force a different winner to use this format.

## Partial inputs

After preparing the splits, run python -m ml_training.partial. Four randomly masked views of each of 24,000 training rows retain up to ten symptom tokens, optional history and age. Sex is masked with probability 0.25. Select among three regularization settings on 4,000 validation cases and fit temperature on a separate 4,000. The 6,000 test rows receive one masked view each. Masking may make initially distinct records identical.

Run python -m ml_training.partial_report to check the exported arrays and regenerate PARTIAL_EVALUATION.md. Recreate the ml service with docker compose up -d --force-recreate ml. Keep artifacts/serving/partial.npz local. The 972 possible evidence tokens represent 223 fields. Only reported positive values enter the feature vector. The adapted catalogue and value labels derive from the DDXPlus release credited in DATASET_DOCUMENTATION.md.

## Separate NHAMCS experiment

See [the 2016-2022 survey integration and training guide](NHAMCS.md) and [held-out results](NHAMCS_EVALUATION.md). This model has a distinct input contract and output vocabulary.
