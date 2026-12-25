import pytest
from patients.safety import CRITICAL, evaluate


@pytest.mark.parametrize(
    "age,status",
    [(None, "profile_required"), (17, "unsupported"), (20, "insufficient_information")],
)
def test_safety(age, status):
    assert evaluate(age, {}) == status
    for key in CRITICAL:
        assert evaluate(age, {key: "present"}) == "emergency"


def test_safety_fail_closed():
    data = {**dict.fromkeys(CRITICAL, "absent"), "cough": "present"}
    assert evaluate(18, data) == "questionnaire"
    assert evaluate(18, data, False) == "safety_unavailable"
    assert (
        evaluate(18, {**data, "breathing-difficulty": "unknown"})
        == "insufficient_information"
    )
