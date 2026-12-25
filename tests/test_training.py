import numpy as np
import pytest

from ml_service.features import scale, vector
from ml_training.prepare import sample


def test_sample_is_reproducible_disjoint_and_adult():
    source = [((age, "F", ("a",), "x"), "[]") for age in range(12, 40)]
    seen = set()
    result = sample(source, seen, 10, 42)
    assert result == sample(source, set(), 10, 42)
    assert len(result) == 10 and min(row[0] for row in result) >= 18
    assert not sample(source, seen, 10, 43)


def test_reported_feature_order():
    index = {"b": 0, "a": 1}
    np.testing.assert_allclose(vector(20, "M", ["a"], index), [0.2, 0, 0, 1])
    for tokens in (["c"], []):
        with pytest.raises(ValueError):
            vector(20, "M", tokens, index)


def test_temperature_preserves_ranking():
    p = scale([[0.2, 0.7, 0.1]], 2)
    assert p.sum() == pytest.approx(1)
    assert p.argmax() == 1 and p.max() < 0.7
    for bad in ([[0, 0]], [[np.nan, 1]], [[1.1, -0.1]]):
        with pytest.raises(ValueError):
            scale(bad, 1)
