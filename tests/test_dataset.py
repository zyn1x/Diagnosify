import pytest

from ml_training.dataset import parse, signature


def test_canonical_order_and_target_exclusion():
    row = {
        "AGE": "23",
        "SEX": "F",
        "PATHOLOGY": "a",
        "INITIAL_EVIDENCE": "E_1",
        "EVIDENCES": "['E_2_@_V_1', 'E_1']",
    }
    tokens = {"E_2_@_V_1", "E_1"}
    a = parse(row, tokens, {"a", "b"})
    b = parse(
        dict(row, PATHOLOGY="b", EVIDENCES="['E_1', 'E_2_@_V_1']"), tokens, {"a", "b"}
    )
    assert signature(a[:-1]) == signature(b[:-1])
    assert a[-1] != b[-1]
    for raw in ("[]", "['E_1', 'E_9']", "['E_1']+bad"):
        with pytest.raises(ValueError):
            parse(dict(row, EVIDENCES=raw), tokens, {"a"})
