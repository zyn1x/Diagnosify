"""Fit and validate partial-report models using the disjoint prepared adult splits."""

import os

os.environ.update(
    OPENBLAS_NUM_THREADS="2",
    OMP_NUM_THREADS="2",
    MKL_NUM_THREADS="2",
    MLFLOW_DISABLE_TELEMETRY="true",
)
import json
import random
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss

from ml_service.features import scale

from .train import OUT, evaluate, read


def mask(row, history, rng, limit=None):
    age, sex, evidence, _, _ = row
    symptoms = [t for t in evidence if t.split("_@_")[0] not in history]
    prior = [t for t in evidence if t not in symptoms]
    if not symptoms:
        raise ValueError("No symptom in source row")
    n = limit or rng.choice((1, 2, 3, 4, 5, 6, 8, 10))
    tokens = rng.sample(symptoms, min(n, len(symptoms)))
    if not limit:
        tokens.extend(
            rng.sample(prior, min(len(prior), rng.choice((0, 0, 1, 2, 4, 8))))
        )
    return age, sex if rng.random() < 0.75 else "U", tokens


def design(rows, history, index, labels, seed, copies=1, limit=None):
    rng = random.Random(seed)
    indices = []
    values = []
    ptr = [0]
    y = []
    counts = []
    for row in rows:
        for _ in range(copies):
            age, sex, tokens = mask(row, history, rng, limit)
            indices.append(0)
            values.append(age / 100)
            if sex != "U":
                indices.append(1 if sex == "F" else 2)
                values.append(1)
            indices.extend(3 + index[t] for t in tokens)
            values.extend([1] * len(tokens))
            ptr.append(len(indices))
            counts.append(len({t.split("_@_")[0] for t in tokens}))
            y.append(labels.index(row[3]))
    return (
        csr_matrix((values, indices, ptr), shape=(len(y), len(index) + 3)),
        np.array(y),
        np.array(counts),
    )


def main():
    import mlflow

    mlflow.set_tracking_uri("sqlite:///artifacts/tracking.db")
    mlflow.set_experiment("partial-adult-reports")
    evidence = json.loads(Path("dataset/release_evidences.json").read_bytes())
    history = {k for k, v in evidence.items() if v["is_antecedent"]}
    train, validation = read("train"), read("validate")
    labels = sorted({r[3] for r in train})
    tokens = read("tokens")
    index = {key: i for i, key in enumerate(tokens)}
    assert len(labels) == 47 and len(history) == 113

    def matrix(rows, seed, **options):
        return design(rows, history, index, labels, seed, **options)

    X, y, _ = matrix(train, 120, copies=4)
    V, v, _ = matrix(validation[:4000], 121)
    C, c, _ = matrix(validation[4000:], 122)
    trials = []
    for strength in (0.25, 1.0, 4.0):
        model = LogisticRegression(C=strength, max_iter=500, random_state=42).fit(X, y)
        loss = log_loss(v, model.predict_proba(V), labels=np.arange(47))
        print("Validation", strength, loss, flush=True)
        trials.append((loss, model))
    _, winner = min(trials, key=lambda pair: pair[0])
    raw = winner.predict_proba(C)
    temp = float(
        minimize_scalar(
            lambda t: log_loss(c, scale(raw, t), labels=np.arange(47)),
            bounds=(0.3, 4),
            method="bounded",
        ).x
    )
    with mlflow.start_run() as run:
        version = run.info.run_id
        folder = OUT / version
        folder.mkdir()
        test = read("test")
        T, t, n = matrix(test, 123)
        assert len(set(t)) == 47
        scores = scale(winner.predict_proba(T), temp)
        metrics, details = evaluate(t, scores, labels)
        selected = (n >= 3) & (scores.max(1) >= 0.5)
        metrics.update(
            coverage=float(selected.mean()),
            selective_accuracy=float(
                (scores.argmax(1)[selected] == t[selected]).mean()
            ),
            uncalibrated_loss=log_loss(t, winner.predict_proba(T)),
        )
        for k in (1, 3, 5):
            sparse, truth, _ = matrix(test, 123 + k, limit=k)
            metrics[f"symptoms_up_to_{k}"] = float(
                (winner.predict(sparse) == truth).mean()
            )
        details.update(
            metrics=metrics,
            labels=labels,
            temperature=temp,
            validation_losses=[float(loss) for loss, _ in trials],
            C=winner.C,
        )
        (folder / "evaluation.json").write_text(json.dumps(details, indent=2))
        mlflow.log_metrics(metrics)
        mlflow.log_params(
            {"temperature": temp, "C": winner.C, "copies": 4, "schema": "partial-v1"}
        )
        mlflow.log_artifact(str(folder / "evaluation.json"))
        out = OUT / "serving"
        out.mkdir(exist_ok=True)
        target = out / "partial.pending.npz"
        np.savez(
            target,
            version=version,
            schema="partial-v1",
            labels=labels,
            tokens=tokens,
            history=sorted(history),
            weights=winner.coef_,
            bias=winner.intercept_,
            temperature=temp,
            age_max=max(r[0] for r in train),
        )
        np.testing.assert_allclose(
            T[:30].toarray() @ winner.coef_.T + winner.intercept_,
            winner.decision_function(T[:30]),
            atol=1e-6,
        )
        target.replace(out / "partial.npz")
        (OUT / "partial_latest").write_text(version)
        print(version, metrics, flush=True)


if __name__ == "__main__":
    main()
