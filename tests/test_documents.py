from pathlib import Path

import pymupdf
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from patients.documents import parse_lines
from patients.models import User
from patients.records import Report
from patients.tasks import process
from rest_framework.test import APIClient


def test_units_and_dates():
    assert not list(
        parse_lines("Glucose: 12 kg\nSodium 3 mmol/L 2024-02-31\nHemoglobin ? g/L")
    )
    assert next(parse_lines("Glucose 99 mg/dL"))["measured"] is None


@pytest.mark.django_db(transaction=True)
def test_private_review(tmp_path, monkeypatch):
    with override_settings(MEDIA_ROOT=tmp_path):
        user = User.objects.create(username="a")
        client = APIClient()
        client.force_login(user)
        monkeypatch.setattr(
            process, "apply_async", lambda args, retry: process.run(*args)
        )
        url = "/api/v1/reports/"
        assert (
            client.post(
                url, {"file": SimpleUploadedFile("x.pdf", b"wrong")}
            ).status_code
            == 400
        )
        with pymupdf.open() as doc:
            doc.new_page().insert_text((50, 50), "Glucose 96 mg/dL 2024-01-01")
            blob = doc.tobytes()
        response = client.post(
            url, {"file": SimpleUploadedFile("../../test.pdf", blob)}
        )
        assert response.status_code == 201, response.data
        path = Path(Report.objects.get().file.path)
        assert path.is_relative_to(tmp_path) and "test" not in path.name
        detail = url + str(response.data["id"]) + "/"
        lab = client.get(detail).data["labs"][0]
        assert not lab["confirmed"] and lab["page"] == 1
        client.force_login(User.objects.create(username="b"))
        assert client.get(detail + "download/").status_code == 404
        client.force_login(user)
        assert (
            client.post(
                detail + "verify/", {"ids": [lab["id"]]}, format="json"
            ).status_code
            == 200
        )
        user.delete()
        assert not path.exists()
