import httpx
from patients.library import medline


def test_source_links(monkeypatch):
    def fake(url, **kw):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={
                "feed": {
                    "entry": [
                        {"link": [{"href": u}]}
                        for u in (
                            "https://medlineplus.gov/",
                            "https://medlineplus.gov.example.org/",
                        )
                    ]
                }
            },
        )

    monkeypatch.setattr(httpx, "get", fake)
    assert medline("fixture") == ["https://medlineplus.gov/"]


import pytest
from patients.library import MedicineView, PharmacyView
from patients.records import Medicine, Pharmacy


@pytest.mark.django_db
def test_unreviewed_entries_hidden():
    Medicine.objects.create(name="fixture")
    Pharmacy.objects.create(
        name="fixture", url="https://example.org", verified="2024-01-01"
    )
    assert not MedicineView.queryset.all().exists()
    assert not PharmacyView.queryset.all().exists()
