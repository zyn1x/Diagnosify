import pytest
from fastapi.testclient import TestClient

from ml_service.main import app


@pytest.mark.django_db
def test_database(client):
    assert client.get("/api/v1/health/").json() == {"status": "ok"}


def test_inference_health():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503


def test_bundle_contract(tmp_path, monkeypatch):
    import numpy as np

    from ml_service.main import load

    model = tmp_path / "fixture.npz"
    np.savez(
        model,
        labels=["left", "right"],
        features=["age", "sex"],
        weights=np.eye(2),
        bias=[0, 0],
        cases=np.tile([0.2, 1], (10, 1)),
        mean=[0, 0],
        temperature=1,
        version="fixture",
    )
    monkeypatch.setenv("MODEL_FILE", str(model))
    load.cache_clear()
    try:
        with TestClient(app) as client:
            assert client.get("/metadata").json()["scope"] == ["left", "right"]
            assert client.get("/ready").json()["version"] == "fixture"
            result = client.post("/infer", json={"case": 1}).json()
            assert result["candidates"][0]["condition"] == "right"
            assert sum(x["score"] for x in result["candidates"]) == pytest.approx(1)
            assert client.post("/infer", json={"case": 10}).status_code == 422
            assert (
                client.post("/explain", json={"case": 0}).json()["condition"] == "right"
            )
    finally:
        load.cache_clear()
