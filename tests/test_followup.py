import pytest
from django.core.management import call_command
from patients.models import Consent, Profile, User
from patients.records import Answer
from patients.safety import CRITICAL
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_question_budget():
    call_command("seed")
    user = User.objects.create(username="demo")
    Profile.objects.create(owner=user, age=24)
    Consent.objects.create(owner=user, research=True)
    client = APIClient()
    client.force_login(user)
    findings = [{"symptom": s, "state": "absent"} for s in CRITICAL] + [
        {"symptom": "cough", "state": "present", "duration": "fixture"}
    ]
    r = client.post("/api/v1/assessments/", {"findings": findings}, format="json")
    url = f"/api/v1/assessments/{r.data['id']}/followup/"
    ids = set()
    for _ in range(4):
        q = client.get(url).data["question"]
        assert q["id"] not in ids and "duration" not in q["prompt"].lower()
        ids.add(q["id"])
        payload = {"id": q["id"], "answer": "unknown"}
        response = client.post(url, payload, format="json")
        if len(ids) == 1:
            assert client.post(url, payload, format="json").status_code == 409
    assert response.data["status"] == "insufficient_information"
    assert Answer.objects.count() == 4
