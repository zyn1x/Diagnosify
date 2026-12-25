import math

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import filters, serializers, viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from ml_service.nhamcs import HISTORY, SYMPTOMS

from . import models as m
from .api import OwnedView, model_schema
from .estimates import estimate
from .records import Assessment, Finding, Symptom, Vital
from .vocabulary import CATALOGUE, CHEST

UNITS = {
    "temperature": ("°C", "°F"),
    "heart_rate": ("bpm",),
    "respiratory_rate": ("/min",),
    "oxygen": ("%",),
    "systolic": ("mmHg",),
    "diastolic": ("mmHg",),
    "glucose": ("mg/dL", "mmol/L"),
    "height": ("cm", "in"),
    "weight": ("kg", "lb"),
}


def require_consent(user):
    record = m.consent(user)
    if not record or not record.research:
        raise PermissionDenied("Research consent required.")


class VitalSchema(model_schema(Vital, ("normalized", "validation", "assessment"))):
    def validate(self, data):
        kind = data["kind"]
        unit = data["unit"]
        value = data["value"]
        if unit not in UNITS.get(kind, ()) or not math.isfinite(value) or value <= 0:
            raise serializers.ValidationError("Check measurement and unit.")
        if data.get("measured", timezone.now()) > timezone.now():
            raise serializers.ValidationError("Future timestamp.")
        normalized = (
            (value - 32) * 5 / 9
            if unit == "°F"
            else value * {"mmol/L": 18.0182, "in": 2.54, "lb": 0.45359237}.get(unit, 1)
        )
        if normalized <= 0 or normalized > {
            "oxygen": 100,
            "temperature": 100,
            "height": 300,
            "weight": 700,
        }.get(kind, 10000):
            raise serializers.ValidationError(
                "Outside supported input range. Verify value and unit."
            )
        data["normalized"] = normalized
        return data


class VitalView(OwnedView):
    http_method_names = (
        "get",
        "post",
        "delete",
        "head",
        "options",
    )
    serializer_class = VitalSchema

    def get_queryset(self):
        qs = super().get_queryset().order_by("-measured")
        kind = self.request.query_params.get("kind")
        return qs.filter(kind=kind) if kind else qs


class SymptomSchema(serializers.ModelSerializer):
    class Meta:
        model = Symptom
        fields = (
            "code",
            "name",
            "category",
            "feature",
            "options",
            "multiple",
            "alert",
            "urgent_options",
            "nhamcs",
        )

    category = serializers.SerializerMethodField()
    feature = serializers.SerializerMethodField()
    options = serializers.SerializerMethodField()
    multiple = serializers.SerializerMethodField()
    alert = serializers.SerializerMethodField()
    urgent_options = serializers.SerializerMethodField()
    nhamcs = serializers.SerializerMethodField()

    def get_nhamcs(self, obj) -> bool:
        return obj.code in SYMPTOMS or obj.code in HISTORY

    def get_category(self, obj) -> str:
        return CATALOGUE.get(obj.code, {}).get("category", "other")

    def get_feature(self, obj) -> str:
        return CATALOGUE.get(obj.code, {}).get("feature", "")

    def get_options(self, obj) -> dict:
        return CATALOGUE.get(obj.code, {}).get("options", {})

    def get_multiple(self, obj) -> bool:
        return CATALOGUE.get(obj.code, {}).get("multiple", False)

    def get_alert(self, obj) -> bool:
        return CATALOGUE.get(obj.code, {}).get("alert", obj.code == "chest-discomfort")

    def get_urgent_options(self, obj) -> list[str]:
        return sorted(CHEST) if obj.code in {"E_55", "E_57"} else []


class Catalogue(viewsets.ReadOnlyModelViewSet):
    queryset = Symptom.objects.all()
    serializer_class = SymptomSchema

    def get_queryset(self):
        qs = super().get_queryset()
        category = self.request.query_params.get("category")
        if category:
            return qs.filter(
                pk__in=[k for k, v in CATALOGUE.items() if v["category"] == category]
            )
        return qs

    def paginate_queryset(self, queryset):
        if self.request.query_params.get("all") == "1":
            self.paginator.page_size = 300
        return super().paginate_queryset(queryset)

    filter_backends = (filters.SearchFilter,)
    search_fields = (
        "name",
        "code",
    )


class FindingSchema(serializers.ModelSerializer):
    value_labels = serializers.SerializerMethodField()

    def get_value_labels(self, obj) -> list[str]:
        labels = CATALOGUE.get(obj.symptom_id, {}).get("options", {})
        return [labels.get(value, value) for value in obj.values]

    name = serializers.CharField(source="symptom.name", read_only=True)
    values = serializers.ListField(
        child=serializers.CharField(max_length=16), max_length=165, required=False
    )

    def validate(self, data):
        entry = CATALOGUE.get(data["symptom"].pk, {})
        values = data.get("values", [])
        choices = entry.get("options", {})
        if (
            len(values) != len(set(values))
            or not set(values) <= choices.keys()
            or (len(values) > 1 and not entry.get("multiple"))
            or (data["state"] != "present" and values)
            or (data["state"] == "present" and choices and not values)
            or (len(values) > 1 and {"V_123", "V_11"}.intersection(values))
        ):
            raise serializers.ValidationError("Check the selected answer options.")
        return data

    class Meta:
        model = Finding
        exclude = ("assessment",)


class AnswerSummary(serializers.Serializer):
    prompt = serializers.CharField(source="question.prompt")
    text = serializers.CharField()


class AssessmentSchema(
    model_schema(Assessment, ("status", "safety_version", "research"))
):
    answers = AnswerSummary(many=True, read_only=True)
    direct = serializers.BooleanField(write_only=True, default=False)
    compare_nhamcs = serializers.BooleanField(write_only=True, default=False)
    findings = FindingSchema(many=True, allow_empty=False, max_length=250)
    vitals = VitalSchema(many=True, required=False, max_length=9)

    def validate(self, data):
        codes = [item["symptom"].pk for item in data["findings"]]
        kinds = [item["kind"] for item in data.get("vitals", [])]
        if len(set(codes)) != len(codes) or len(set(kinds)) != len(kinds):
            raise serializers.ValidationError("Duplicate entry.")
        return data

    @transaction.atomic
    def create(self, validated_data):
        owner = validated_data["owner"]
        require_consent(owner)
        obj = Assessment.objects.create(owner=owner)
        for item in validated_data["findings"]:
            Finding.objects.create(assessment=obj, **item)
        for item in validated_data.get("vitals", []):
            Vital.objects.create(assessment=obj, owner=owner, **item)
        from .safety import screen

        if validated_data.get("direct"):
            estimate(obj, compare=validated_data["compare_nhamcs"])
        else:
            screen(obj)
        if obj.status == "questionnaire":
            from .questions import rank

            if not rank(obj):
                obj.status = "insufficient_information"
                obj.save()
        return obj


class AssessmentView(OwnedView):
    serializer_class = AssessmentSchema
    http_method_names = (
        "get",
        "post",
        "delete",
        "head",
        "options",
    )

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .prefetch_related("findings__symptom", "vitals", "answers__question")
        )


@extend_schema(request=VitalSchema(many=True), responses={201: VitalSchema(many=True)})
@api_view(["POST"])
@transaction.atomic
def measurements(request):
    form = VitalSchema(data=request.data, many=True, max_length=9, allow_empty=False)
    form.is_valid(raise_exception=True)
    form.save(owner=request.user)
    return Response(form.data, status=201)
