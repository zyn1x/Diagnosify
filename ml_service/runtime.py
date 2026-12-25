from pathlib import Path

import numpy as np

from .contracts import Result
from .features import scale


class Bundle:
    def __init__(self, path: Path):
        with np.load(path, allow_pickle=False) as data:
            self.labels = data["labels"].tolist()
            self.version = str(data["version"])
            self.features = data["features"].tolist()
            self.weights = data["weights"]
            self.bias = data["bias"]
            self.cases = data["cases"]
            self.mean = data["mean"]
            self.temperature = float(data["temperature"])
        n = len(self.features)
        k = len(self.labels)
        if (
            not self.version
            or len(set(self.features)) != n
            or len(set(self.labels)) != k
            or k < 2
            or self.weights.shape != (k, n)
            or self.bias.shape != (k,)
            or self.cases.shape != (10, n)
            or self.mean.shape != (n,)
            or not 0 < self.temperature <= 5
        ):
            raise ValueError("Incompatible bundle")
        for arr in (self.weights, self.bias, self.cases, self.mean):
            if not np.isfinite(arr).all():
                raise ValueError("Nonfinite model")

    def scores(self, case):
        logits = self.weights @ self.cases[case] + self.bias
        raw = np.exp(logits - logits.max())
        return scale([raw / raw.sum()], self.temperature)[0]

    def predict(self, case):
        p = self.scores(case)
        x = self.cases[case]
        abstain = p.max() < 0.5
        return Result(
            version=self.version,
            status="abstained" if abstain else "synthetic_replay",
            safety="research_only",
            scope=self.labels,
            candidates=[]
            if abstain
            else [
                {"condition": self.labels[i], "score": float(p[i])}
                for i in np.argsort(-p)[:5]
            ],
            uncertainty=1 - float(p.max()),
            available=[v for i, v in enumerate(self.features) if i < 2 or x[i]],
            missing=[v for i, v in enumerate(self.features) if i >= 2 and not x[i]],
        )

    def explain(self, case):
        i = self.scores(case).argmax()
        contributions = self.weights[i] * (self.cases[case] - self.mean)
        return {
            "condition": self.labels[i],
            "scale": "linear SHAP, unscaled logit",
            "contributions": {
                self.features[j]: float(contributions[j])
                for j in np.argsort(-abs(contributions))[:8]
            },
        }
