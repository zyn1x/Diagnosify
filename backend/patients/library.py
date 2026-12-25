import os
from urllib.parse import urlsplit

import httpx
from rest_framework import filters, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .records import Disease, Medicine, Pharmacy


def medline(code: str):
    response = httpx.get(
        "https://connect.medlineplus.gov/service",
        params={
            "mainSearchCriteria.v.cs": "2.16.840.1.113883.6.90",
            "mainSearchCriteria.v.c": code,
            "knowledgeResponseType": "application/json",
            "informationRecipient.languageCode.c": "en",
        },
        timeout=5,
        trust_env=False,
    )
    response.raise_for_status()
    links = []
    for item in response.json()["feed"]["entry"]:
        url = item["link"][0]["href"]
        parsed = urlsplit(url)
        if parsed.scheme == "https" and parsed.hostname == "medlineplus.gov":
            links.append(url)
    return links


class DiseaseSchema(serializers.ModelSerializer):
    class Meta:
        model = Disease
        fields = "__all__"


class CatalogueView(viewsets.ReadOnlyModelViewSet):
    filter_backends = (filters.SearchFilter,)
    search_fields = ("name",)


class DiseaseView(CatalogueView):
    serializer_class = DiseaseSchema
    queryset = Disease.objects.filter(verified__isnull=False).order_by("name")

    def get_queryset(self):
        qs = super().get_queryset()
        name = self.request.query_params.get("name")
        return qs.filter(name=name) if name else qs

    def paginate_queryset(self, queryset):
        if self.request.query_params.get("all") == "1":
            self.paginator.page_size = 100
        return super().paginate_queryset(queryset)

    @action(detail=True)
    def references(self, request, pk=None):
        disease = self.get_object()
        if disease.code.startswith("DDX-") or os.getenv("ENABLE_MEDLINE") != "1":
            return Response({"links": [disease.reference]})
        try:
            return Response({"links": medline(disease.code) or [disease.reference]})
        except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError):
            return Response({"links": [disease.reference], "unavailable": True})


class MedicineSchema(serializers.ModelSerializer):
    brands = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Medicine
        fields = "__all__"


class MedicineView(CatalogueView):
    serializer_class = MedicineSchema
    queryset = Medicine.objects.filter(reviewed__isnull=False).prefetch_related(
        "brands"
    )


class PharmacySchema(serializers.ModelSerializer):
    class Meta:
        model = Pharmacy
        fields = ("name", "url", "verified")


class PharmacyView(CatalogueView):
    serializer_class = PharmacySchema
    queryset = Pharmacy.objects.filter(
        verified__isnull=False,
        url__in=[
            "https://www.1mg.com/",
            "https://pharmeasy.in/",
            "https://www.apollopharmacy.in/",
        ],
    )
