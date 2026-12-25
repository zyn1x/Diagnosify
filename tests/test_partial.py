import httpx
import pytest
from django.core.management import call_command
from patients.education import TOPICS
from patients.models import Consent, Profile, User
from patients.vocabulary import CATALOGUE
from pydantic import ValidationError
from rest_framework.test import APIClient

from ml_service.partial import Observation, Ranking


@pytest.fixture
def patient(db):
    call_command("seed")
    user = User.objects.create(username="partial")
    Profile.objects.create(owner=user, age=32)
    Consent.objects.create(owner=user, research=True)
    client = APIClient()
    client.force_login(user)
    return client


def submit(client, extra=None):
    body = {
        "direct": True,
        "findings": [
            {"symptom": v, "state": "present"} for v in ["cough", "fever", "E_69"]
        ]
        + (extra or []),
        "vitals": [{"kind": "heart_rate", "value": 75, "unit": "bpm"}],
    }
    return client.post("/api/v1/assessments/", body, format="json")


def test_vocabulary_and_topic_coverage(patient):
    data = patient.get("/api/v1/symptoms/?all=1").json()["results"]
    assert sum(i["category"] == "history" for i in data) == 113
    assert sum(i["category"] == "symptom" for i in data) == 110
    assert len({i["feature"] for i in data if i["feature"]}) == 223
    assert len(CATALOGUE["E_55"]["options"]) == 165
    topics = patient.get("/api/v1/diseases/?all=1").json()["results"]
    assert len(topics) == 47
    assert {t["name"] for t in topics} == set(TOPICS)
    assert all(
        t["description"] and t["treatments"] and t["reference"].startswith("https://")
        for t in topics
    )


def test_projection_and_persistence(patient, monkeypatch):
    def infer(url, json, **kwargs):
        assert url.endswith("/partial")
        assert sorted(json["tokens"]) == sorted(["E_201", "E_91", "E_69", "E_56_@_3"])
        assert set(json) == {"age", "sex", "schema_id", "tokens"}
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "version": "fixture",
                "status": "research_estimates",
                "candidates": [
                    {"condition": name, "score": 0.54 if i == 0 else 0.01}
                    for i, name in enumerate(TOPICS)
                ],
            },
        )

    monkeypatch.setattr(httpx, "post", infer)
    r = submit(
        patient,
        [
            {"symptom": "E_56", "state": "present", "values": ["3"]},
            {"symptom": "E_124", "state": "unknown"},
            {"symptom": "E_79", "state": "absent"},
        ],
    )
    assert r.status_code == 201, r.data
    assert r.data["status"] == "research_estimates"
    detail = f"/api/v1/assessments/{r.data['id']}/"
    assert len(patient.get(detail).data["research"]["candidates"]) == 47
    patient.force_login(User.objects.create(username="other"))
    assert patient.get(detail).status_code == 404


def test_invalid_option_and_safety(patient, monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("Must not score"))
    assert (
        submit(
            patient, [{"symptom": "E_56", "state": "present", "values": ["11"]}]
        ).status_code
        == 400
    )
    for code in ["E_14", "breathing-difficulty", "loss-of-consciousness"]:
        assert (
            submit(patient, [{"symptom": code, "state": "present"}]).data["status"]
            == "emergency"
        )
    assert (
        submit(
            patient, [{"symptom": "E_55", "state": "present", "values": ["V_101"]}]
        ).data["status"]
        == "emergency"
    )
    Profile.objects.update(age=15)
    assert submit(patient).data["status"] == "unsupported"


def test_unavailable(patient, monkeypatch):
    def offline(*args, **kwargs):
        raise httpx.ReadTimeout("offline")

    monkeypatch.setattr(httpx, "post", offline)
    response = submit(patient)
    assert (
        response.data["status"] == "model_unavailable" and not response.data["research"]
    )


def test_contract():
    with pytest.raises(ValidationError):
        Observation(age=30, sex="U", schema_id="partial-v1", tokens=["E_1", "E_1"])
    with pytest.raises(ValidationError):
        Ranking(
            version="fixture",
            status="research_estimates",
            candidates=[{"condition": "x", "score": 1}],
        )


def test_partial_serving_thresholds_and_input_scope(tmp_path):
    import numpy as np

    from ml_service.partial import PartialModel

    path = tmp_path / "fixture.npz"
    tokens = [f"E_{i}" for i in range(972)]
    weights = np.zeros((47, 975))
    weights[4, 203] = 9
    np.savez(
        path,
        schema="partial-v1",
        version="fixture",
        labels=[f"Label {i}" for i in range(47)],
        tokens=tokens,
        history=tokens[:113],
        weights=weights,
        bias=np.zeros(47),
        temperature=1.0,
        age_max=95,
    )
    model = PartialModel(path)

    def predict(*indices, age=30):
        return model.predict(
            Observation(
                schema_id="partial-v1",
                age=age,
                sex="U",
                tokens=[f"E_{i}" for i in indices],
            )
        )

    assert predict(200, 1).status == "insufficient_information"
    assert predict(0, 1, 2).status == "insufficient_information"
    assert predict(200, 1, 2, age=96).status == "unsupported"
    assert predict(200, 1, 972).status == "unsupported"
    assert predict(201, 1, 2).status == "low_confidence"
    result = predict(200, 1, 2)
    assert len(result.candidates) == 47
    assert result.candidates[0].condition == "Label 4"
    assert sum(item.score for item in result.candidates) == pytest.approx(1)


def test_optional_nhamcs_flow(patient, monkeypatch):
    from ml_service.nhamcs import LABELS, SCHEMA

    payload = {
        "direct": True,
        "compare_nhamcs": True,
        "findings": [
            {"symptom": k, "state": "present"} for k in ["fever", "E_69", "cough"]
        ]
        + [{"symptom": "E_104", "state": "unknown"}],
        "vitals": [
            {"kind": "temperature", "unit": "°F", "value": 98.6},
            {"kind": "oxygen", "unit": "%", "value": 97},
            {"kind": "height", "unit": "cm", "value": 175},
        ],
    }
    calls = []
    scores = dict.fromkeys(LABELS, 1 / len(LABELS))

    def infer(url, json, **kwargs):
        calls.append(url)
        if url.endswith("/partial"):
            data = {"status": "low_confidence", "version": "fixture", "candidates": []}
        else:
            assert url.endswith("/nhamcs")
            assert json == {
                "age": 32,
                "symptoms": ["cough", "fever"],
                "history": ["E_69"],
                "schema_id": SCHEMA,
                "vitals": {"temperature": pytest.approx(37), "oxygen": 97},
            }
            data = {
                "schema_id": SCHEMA,
                "version": "0123456789abcdef",
                "scores": scores,
            }
        return httpx.Response(200, request=httpx.Request("POST", url), json=data)

    monkeypatch.setattr(httpx, "post", infer)

    def post():
        return patient.post("/api/v1/assessments/", payload, format="json").data

    result = post()
    assert result["status"] == "low_confidence"
    assert len(result["research"]["nhamcs"]["groups"]) == 9
    scores.clear()
    assert post()["research"]["nhamcs"] == {"status": "unavailable"}
    payload["vitals"].pop(1)
    assert post()["research"]["nhamcs"] == {"status": "unsupported"}
    calls.clear()
    payload["findings"].append({"symptom": "chest-discomfort", "state": "present"})
    assert post()["status"] == "emergency"
    assert not calls
