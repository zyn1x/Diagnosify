"""Convert trusted local sklearn coefficients to a non-executable replay bundle."""

import json

import joblib
import numpy as np

from ml_service.features import scale, vector
from ml_service.runtime import Bundle

from .train import OUT, read


def main():
    directory = OUT / (OUT / "latest").read_text().strip()
    meta = json.loads((directory / "metadata.json").read_bytes())
    if meta["family"] != "linear":
        raise ValueError("Only reviewed linear format supported")
    model = joblib.load(directory / "model.joblib")
    index = {k: i for i, k in enumerate(meta["tokens"])}

    def matrix(split, n):
        return np.stack([vector(*r[:3], index) for r in read(split)[:n]])

    x = matrix("test", 10)
    target = OUT / "serving"
    target.mkdir(exist_ok=True)
    path = target / "pending.npz"
    np.savez(
        path,
        labels=meta["labels"],
        features=["age", "sex", *meta["tokens"]],
        weights=model.coef_,
        bias=model.intercept_,
        cases=x,
        temperature=meta["temperature"],
        mean=matrix("train", 100).mean(0),
        version=meta["version"],
    )
    bundle = Bundle(path)
    np.testing.assert_allclose(
        np.stack([bundle.scores(i) for i in range(10)]),
        scale(model.predict_proba(x), meta["temperature"]),
        atol=1e-6,
    )
    for i in range(10):
        bundle.predict(i)
    path.replace(target / "model.npz")


if __name__ == "__main__":
    main()
