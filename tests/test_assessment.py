import pytest
from django.contrib.auth.models import User
from django.core.management import call_command
from patients.assessment import VitalSchema
from patients.models import Consent
from rest_framework.test import APIClient


@pytest.mark.parametrize(
    "kind,unit,value,expected",
    [
        ("temperature", "°F", 98.6, 37),
        ("height", "in", 60, 152.4),
        ("oxygen", "%", 101, None),
        ("heart_rate", "kg", 80, None),
        ("weight", "kg", float("nan"), None),
    ],
)
def test_measurements(kind, unit, value, expected):
    form = VitalSchema(data={"kind": kind, "unit": unit, "value": value})
    assert form.is_valid() == (expected is not None)
    if expected:
        assert form.validated_data["normalized"] == pytest.approx(expected)


@pytest.mark.django_db
def test_submit():
    call_command("seed")
    call_command("seed")
    user = User.objects.create(username="a")
    c = APIClient()
    c.force_login(user)
    body = {
        "findings": [{"symptom": "cough", "state": "unknown"}],
        "vitals": [{"kind": "oxygen", "unit": "%", "value": 98}],
    }
    url = "/api/v1/assessments/"
    assert c.post(url, body, format="json").status_code == 403
    Consent.objects.create(owner=user, research=True)
    response = c.post(url, body, format="json")
    assert response.status_code == 201, response.data
    assert response.data["findings"][0]["state"] == "unknown"
    body["findings"] *= 2
    assert c.post(url, body, format="json").status_code == 400
    c.force_login(User.objects.create(username="b"))
    assert c.get(url + str(response.data["id"]) + "/").status_code == 404
