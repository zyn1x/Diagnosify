"""Offline DDXPlus experiment. Never import this module in a web request."""

import os

os.environ.update(
    OPENBLAS_NUM_THREADS="2",
    MKL_NUM_THREADS="2",
    OMP_NUM_THREADS="2",
    MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR="false",
)
import ast
import json
from pathlib import Path

import joblib
import numpy as np
import optuna
from scipy.optimize import minimize_scalar
from scipy.sparse import csr_matrix
from sklearn import metrics as m
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

from ml_service.features import scale, vector

OUT = Path("artifacts")


def read(name):
    return json.loads((OUT / f"{name}.json").read_bytes())


def candidate(name, level):
    if name == "linear":
        return LogisticRegression(C=[1, 5][level], max_iter=400, random_state=42)
    if name == "forest":
        return RandomForestClassifier(
            n_estimators=60, max_depth=[20, 35][level], n_jobs=2, random_state=42
        )
    if name == "xgb":
        from xgboost import XGBClassifier

        return XGBClassifier(
            n_estimators=32,
            max_depth=[3, 5][level],
            n_jobs=2,
            random_state=42,
            tree_method="hist",
        )
    from catboost import CatBoostClassifier

    return CatBoostClassifier(
        iterations=50,
        depth=[4, 6][level],
        thread_count=2,
        random_seed=42,
        verbose=False,
        allow_writing_files=False,
    )


def evaluate(y, p, labels):
    prediction = p.argmax(1)
    ids = np.arange(len(labels))
    matrix = m.confusion_matrix(y, prediction, labels=ids)
    report = m.classification_report(
        y,
        prediction,
        labels=ids,
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )
    for label, (tn, fp, fn, tp) in zip(
        labels,
        m.multilabel_confusion_matrix(y, prediction, labels=ids).reshape(-1, 4),
        strict=True,
    ):
        report[label]["specificity"] = float(tn / max(1, tn + fp))
        report[label]["sensitivity"] = report[label]["recall"]
    confidence = p.max(1)
    bins = []
    for i in range(10):
        selected = np.minimum((confidence * 10).astype(int), 9) == i
        if selected.any():
            bins.append(
                [
                    i,
                    int(selected.sum()),
                    float(confidence[selected].mean()),
                    float((prediction[selected] == y[selected]).mean()),
                ]
            )
    metrics = {
        "accuracy": float((y == prediction).mean()),
        "macro_f1": report["macro avg"]["f1-score"],
        "weighted_f1": report["weighted avg"]["f1-score"],
        "precision": report["macro avg"]["precision"],
        "recall": report["macro avg"]["recall"],
        "specificity": float(np.mean([report[k]["specificity"] for k in labels])),
        "log_loss": m.log_loss(y, p, labels=ids),
        "brier": float(np.square(np.eye(len(ids))[y] - p).sum(1).mean()),
        "ece": sum(n * abs(c - a) for _, n, c, a in bins) / len(y),
        "coverage_at_0_5": float((confidence >= 0.5).mean()),
        **{
            f"top_{k}": float(
                (np.argsort(-p, axis=1)[:, :k] == y[:, None]).any(1).mean()
            )
            for k in (3, 5)
        },
    }
    return metrics, {"classes": report, "matrix": matrix.tolist(), "reliability": bins}


def main():
    import mlflow

    mlflow.set_tracking_uri("sqlite:///artifacts/tracking.db")
    mlflow.set_experiment("ddxplus-adult")
    train = read("train")
    validation = read("validate")
    labels = sorted({r[3] for r in train})
    if len(labels) != 47:
        raise ValueError("Incomplete training label support")
    tokens = read("tokens")
    index = {key: i for i, key in enumerate(tokens)}

    def encode(records):
        return csr_matrix(np.stack([vector(*r[:3], index) for r in records])), np.array(
            [labels.index(r[3]) for r in records]
        )

    X, y = encode(train)
    V, v = encode(validation[:4000])
    C, c = encode(validation[4000:])
    best = -1
    winner = family = choice = None
    with mlflow.start_run() as run:
        version = run.info.run_id
        for name in ("linear", "forest", "xgb", "cat"):

            def objective(trial, name=name):
                nonlocal best, winner, family, choice
                level = trial.suggest_categorical("level", [0, 1])
                model = candidate(name, level)
                model.fit(X, y)
                scores = scale(model.predict_proba(V), 1)
                value = float(m.f1_score(v, scores.argmax(1), average="macro"))
                mlflow.log_metric(f"validation_{name}_{level}", value)
                print(name, level, value, flush=True)
                if value > best:
                    best, winner, family, choice = value, model, name, level
                return value

            study = optuna.create_study(
                direction="maximize",
                sampler=optuna.samplers.GridSampler({"level": [0, 1]}, seed=42),
            )
            study.optimize(objective, n_trials=2)
        raw = winner.predict_proba(C)
        temp = float(
            minimize_scalar(
                lambda t: m.log_loss(c, scale(raw, t), labels=np.arange(len(labels))),
                bounds=(0.2, 5),
                method="bounded",
            ).x
        )
        test = read("test")
        T, t = encode(test)
        raw = winner.predict_proba(T)
        p = scale(raw, temp)
        metrics, details = evaluate(t, p, labels)
        metrics["uncalibrated_loss"] = m.log_loss(
            t, scale(raw, 1), labels=np.arange(len(labels))
        )
        metrics["differential_top1_mass"] = float(
            np.mean(
                [
                    dict(ast.literal_eval(row[4])).get(labels[i], 0)
                    for row, i in zip(test, p.argmax(1), strict=True)
                ]
            )
        )
        meta = {
            "version": version,
            "family": family,
            "level": choice,
            "temperature": temp,
            "labels": labels,
            "tokens": tokens,
            "age_max": max(r[0] for r in train),
            "validation_macro": best,
        }
        path = OUT / version
        path.mkdir()
        joblib.dump(winner, path / "model.joblib")
        for key, value in [
            ("metadata", meta),
            ("evaluation", details),
            ("metrics", metrics),
        ]:
            (path / f"{key}.json").write_text(json.dumps(value, indent=2))
        mlflow.log_metrics(metrics)
        mlflow.log_params(
            {"family": family, "level": choice, "temperature": temp, "seed": 42}
        )
        mlflow.log_artifacts(str(path), "bundle")
        print(family, version, metrics, flush=True)
        (OUT / "latest").write_text(version)


if __name__ == "__main__":
    main()
