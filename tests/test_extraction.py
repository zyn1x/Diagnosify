import pytest
from django.core.management import call_command
from patients.models import Consent, User
from patients.providers import Extracted, Gemini, normalize
from rest_framework.test import APIClient


def test_normalization():
    assert normalize(
        [" SORE THROAT ", "sore-throat", "x"], {"sore-throat": "Sore throat"}
    ) == ["sore-throat"]


@pytest.mark.django_db
def test_extraction(monkeypatch):
    call_command("seed")
    user = User.objects.create(username="a")
    c = APIClient()
    c.force_login(user)

    def submit():
        return c.post("/api/v1/extract/", {"text": "test"})

    assert submit().status_code == 403
    Consent.objects.create(owner=user, research=True, external_ai=True)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert submit().status_code == 503
    monkeypatch.setattr(
        Gemini, "generate", lambda *args: Extracted(present=["COUGH", "invented"])
    )
    assert submit().json() == {"proposals": ["cough"]}
    assert not user.assessment_set.exists()
