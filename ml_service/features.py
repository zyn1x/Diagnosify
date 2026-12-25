import numpy as np


def vector(
    age: int, sex: str, evidence: list[str], index: dict[str, int]
) -> np.ndarray:
    """Count reported tokens only. Zeros denote no positive report."""
    if (
        sex not in {"M", "F"}
        or age < 18
        or not evidence
        or set(evidence).difference(index)
    ):
        raise ValueError("Unsupported observation")
    x = np.zeros(2 + len(index), dtype=np.float32)
    x[:2] = [age / 100, sex == "F"]
    for token in evidence:
        x[2 + index[token]] = 1
    return x


def scale(scores, temperature):
    scores = np.asarray(scores, dtype=float)
    if (
        temperature <= 0
        or not np.isfinite(scores).all()
        or (scores < 0).any()
        or not np.allclose(scores.sum(axis=1), 1, atol=1e-5)
    ):
        raise ValueError("Invalid classifier distribution")
    logits = np.log(scores.clip(1e-12)) / temperature
    weights = np.exp(logits - logits.max(axis=1, keepdims=True))
    return weights / weights.sum(axis=1, keepdims=True)
