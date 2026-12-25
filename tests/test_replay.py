import httpx
import pytest
from django.contrib.auth.models import User
from pydantic import ValidationError
from rest_framework.test import APIClient

from ml_service.contracts import Result


@pytest.mark.django_db
def test_replay_failure(monkeypatch):
    c = APIClient()
    c.force_login(User.objects.create(username="demo"))

    def post(*args, **kwargs):
        raise httpx.ReadTimeout("offline")

    monkeypatch.setattr(httpx, "post", post)
    assert c.post("/api/v1/replay/", {"case": 0}, format="json").status_code == 503
    assert (
        c.post(
            "/api/v1/replay/", {"case": 0, "symptoms": []}, format="json"
        ).status_code
        == 400
    )
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **kw: httpx.Response(
            200, content=b"{}", request=httpx.Request("POST", "http://test")
        ),
    )
    assert c.post("/api/v1/replay/", {"case": 1}, format="json").status_code == 503


def test_invalid_ranking():
    with pytest.raises(ValidationError):
        Result(
            version="fixture",
            status="synthetic_replay",
            scope=["a"],
            candidates=[{"condition": "b", "score": 1}],
            safety="research_only",
            available=[],
            missing=[],
            uncertainty=0,
        )
