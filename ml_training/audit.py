"""Audit missing evidence and model contributions on a trusted local run."""

import os

os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
import json

import joblib
import mlflow
import numpy as np
import shap

from ml_service.features import scale, vector
from ml_training.train import OUT, read


def main():
    version = (OUT / "latest").read_text().strip()
    directory = OUT / version
    meta = json.loads((directory / "metadata.json").read_bytes())
    model = joblib.load(directory / "model.joblib")
    names = ["age", "sex", *meta["tokens"]]
    index = {k: i for i, k in enumerate(meta["tokens"])}
    data = read("test")
    rng = np.random.default_rng(42)
    y = np.array([meta["labels"].index(r[3]) for r in data])
    metrics = {}
    for k in (1, 3, 5):
        x = np.stack(
            [
                vector(
                    r[0],
                    r[1],
                    rng.choice(r[2], min(k, len(r[2])), replace=False).tolist(),
                    index,
                )
                for r in data
            ]
        )
        p = scale(model.predict_proba(x), meta["temperature"])
        metrics[f"accuracy_up_to_{k}"] = float((p.argmax(1) == y).mean())
        metrics[f"confidence_up_to_{k}"] = float(p.max(1).mean())
    background = np.stack([vector(*r[:3], index) for r in read("train")[:100]])
    x = np.stack([vector(*r[:3], index) for r in data[:20]])
    explainer = (
        shap.LinearExplainer(model, background)
        if meta["family"] == "linear"
        else shap.TreeExplainer(model)
    )
    values = explainer(x).values
    if (
        values.shape != (len(x), len(names), len(meta["labels"]))
        or not np.isfinite(values).all()
    ):
        raise ValueError("Unexpected explanation shape")
    summary = dict(zip(names, np.abs(values).mean(axis=(0, 2)).tolist(), strict=True))
    output = directory / "audit.json"
    output.write_text(
        json.dumps({"mean_absolute_shap": summary, "stress": metrics}, indent=2)
    )
    print(metrics, flush=True)
    mlflow.set_tracking_uri("sqlite:///artifacts/tracking.db")
    with mlflow.start_run(run_id=version):
        mlflow.log_artifact(str(output), "bundle")
        mlflow.log_metrics(metrics)
    client = mlflow.MlflowClient()
    name = "DDXPlus-research"
    if not any(m.name == name for m in client.search_registered_models()):
        client.create_registered_model(name)
    existing = client.search_model_versions(f"name='{name}'")
    if not any(v.run_id == version for v in existing):
        client.create_model_version(
            name,
            mlflow.get_artifact_uri("bundle")
            if mlflow.active_run()
            else client.get_run(version).info.artifact_uri + "/bundle",
            run_id=version,
        )


if __name__ == "__main__":
    main()
