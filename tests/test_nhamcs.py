import numpy as np
import pytest
from pydantic import ValidationError

from ml_service.nhamcs import (
    FEATURES,
    HISTORY,
    LABELS,
    SCHEMA,
    VITALS,
    Distribution,
    SurveyModel,
    Visit,
)


def visit(**changes):
    data = {
        "schema_id": SCHEMA,
        "age": 38,
        "symptoms": ["cough"],
        "history": ["E_69"],
        "vitals": {"temperature": 37.0, "oxygen": 97.0},
    }
    return Visit(**(data | changes))


@pytest.mark.parametrize(
    "changes",
    [
        {"age": 17},
        {"age": 95},
        {"symptoms": ["unknown"]},
        {"symptoms": ["cough", "cough"]},
        {"history": ["cough"]},
        {"vitals": {"oxygen": 98}},
        {"vitals": {"systolic": 100, "diastolic": 101}},
        {"vitals": {"oxygen": 102, "temperature": 37}},
        {"vitals": {"oxygen": 98, "temperature": float("nan")}},
        {"schema_id": "partial-v1"},
        {"diagnosis": "J"},
    ],
)
def test_reject_bad_features(changes):
    with pytest.raises(ValidationError):
        visit(**changes)


def test_bundle_and_schema(tmp_path):
    path = tmp_path / "test.npz"
    n = len(FEATURES)
    weights = np.zeros((len(LABELS), n + 12))
    weights[0, FEATURES.index("temperature")] = 0.5
    data = {
        "schema": SCHEMA,
        "version": "0123456789abcdef",
        "labels": list(LABELS),
        "features": FEATURES,
        "median": np.zeros(n),
        "spread": np.full(n, 10.0),
        "weights": weights,
        "bias": np.zeros(len(LABELS)),
    }
    np.savez(path, **data)
    model = SurveyModel(path)
    score = model.predict(visit())
    assert (
        score.scores["ABU07"]
        > model.predict(visit(vitals={"temperature": 36, "oxygen": 97})).scores["ABU07"]
    )
    assert sum(score.scores.values()) == pytest.approx(1)
    np.savez(path, **(data | {"features": FEATURES[::-1]}))
    with pytest.raises(ValueError):
        SurveyModel(path)
    with pytest.raises(ValidationError):
        Distribution(schema_id=SCHEMA, version="0123456789abcdef", scores={"J": 1.0})


def test_synthetic_survey_projection():
    pd = pytest.importorskip("pandas")
    pytest.importorskip("sklearn")
    from ml_training.nhamcs import RFV, prepare

    row = {
        **dict.fromkeys(RFV, -9),
        **{col: 0 for cols in HISTORY.values() for col in cols},
        **{v[0]: -9 for v in VITALS.values()},
        "AGE": 38,
        "PRDIAG1": 0,
        "DIAG1": "J189",
        "RFV2": 14400,
        "DIABTYP2": 1,
        "TEMPF": 986,
        "POPCT": 97,
        "PULSE": 998,
    }
    x, y = prepare(
        pd.DataFrame(
            [
                row,
                row | {"AGE": 5},
                row | {"PRDIAG1": 1},
                row | {"RFV2": -9},
                row | {"POPCT": -9},
            ]
        )
    )
    assert y.tolist() == [list(LABELS).index("J")]
    np.testing.assert_allclose(x, [visit().vector()], equal_nan=True)
