import pytest
from django.contrib.auth.models import User
from django.core import mail
from patients.models import History
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_lifecycle(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    c = APIClient(enforce_csrf_checks=True)

    def post(action, **data):
        return c.post("/api/v1/auth/" + action + "/", data, format="json")

    values = {"email": "test@example.org", "password": "a synthetic phrase 90210"}
    assert post("register", **values).status_code == 403

    def csrf():
        c.credentials(HTTP_X_CSRFTOKEN=c.get("/api/v1/session/").json()["csrf"])

    csrf()
    assert post("register", **values).status_code == 200
    assert post("login", **values).status_code == 400

    def code():
        uid, token = mail.outbox[-1].body.split()[-1].split(".")
        return {"uid": uid, "token": token}

    verify = code()
    assert post("verify", **verify).status_code == 200
    assert post("reset", **verify, password="different phrase 293").status_code == 400
    assert post("login", **values).status_code == 200
    csrf()
    assert c.patch("/api/v1/profile/", {"age": 29}, format="json").json()["age"] == 29
    assert (
        c.post(
            "/api/v1/history/", {"category": "family", "name": "fixture"}
        ).status_code
        == 201
    )
    assert post("logout").status_code == 200
    csrf()
    assert post("forgot", email=values["email"]).status_code == 200
    values["password"] = "updated fixture phrase 8704"
    assert post("reset", **code(), password=values["password"]).status_code == 200
    assert post("login", **values).status_code == 200
    csrf()
    assert post("delete", password=values["password"]).status_code == 200
    assert not History.objects.exists()


def test_ownership():
    c = APIClient()
    assert c.get("/api/v1/history/").status_code == 403
    user = User.objects.create(username="one")
    other = User.objects.create(username="two")
    item = History.objects.create(owner=other, name="test", category="family")
    c.force_login(user)
    assert c.delete(f"/api/v1/history/{item.pk}/").status_code == 404
    assert c.patch("/api/v1/profile/", {"age": -5}, format="json").status_code == 400
    assert c.post("/api/v1/consent/", {"research": True}, format="json").json()[
        "research"
    ]


def test_anonymous_session_does_not_consume_account_limit():
    from django.core.cache import cache

    cache.clear()
    c = APIClient()
    for _ in range(21):
        assert c.get("/api/v1/session/").status_code == 200
    for _ in range(20):
        assert c.post("/api/v1/auth/login/", {}, format="json").status_code == 400
    assert c.post("/api/v1/auth/login/", {}, format="json").status_code == 429
    cache.clear()
