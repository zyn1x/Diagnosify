from uuid import uuid4

from django.db import transaction
from django.http import FileResponse
from kombu.exceptions import OperationalError
from redis.exceptions import RedisError
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from .api import OwnedView, model_schema
from .documents import validate_upload
from .records import Lab, Report
from .tasks import process


class LabSchema(serializers.ModelSerializer):
    class Meta:
        model = Lab
        exclude = ("report",)


class ReportSchema(model_schema(Report, ("status",))):
    file = serializers.FileField(write_only=True)
    labs = LabSchema(many=True, read_only=True)

    def validate_file(self, file):
        try:
            extension = validate_upload(file)
        except Exception as exc:
            raise serializers.ValidationError(
                "Use a valid PDF, JPEG or PNG up to 5 MiB and 8 pages."
            ) from exc
        file.name = uuid4().hex + extension
        return file


class ReportView(OwnedView):
    serializer_class = ReportSchema
    parser_classes = (MultiPartParser, JSONParser)
    http_method_names = ("get", "post", "delete", "head", "options")

    def get_queryset(self):
        return super().get_queryset().prefetch_related("labs")

    def perform_create(self, serializer):
        report = serializer.save(owner=self.request.user)
        try:
            process.apply_async(args=[report.pk], retry=False)
        except (OSError, ConnectionError, OperationalError, RedisError):
            report.status = "queue_failed"
            report.save()

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        report = self.get_object()
        return FileResponse(
            report.file.open("rb"),
            as_attachment=True,
            content_type="application/octet-stream",
        )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def verify(self, request, pk=None):
        report = self.get_queryset().select_for_update().get(pk=self.get_object().pk)
        ids = request.data.get("ids")
        if (
            report.status != "review"
            or not isinstance(ids, list)
            or not ids
            or not all(type(i) is int for i in ids)
            or report.labs.filter(pk__in=ids).count() != len(ids)
        ):
            return Response({"error": "Select valid unconfirmed results."}, status=400)
        report.labs.filter(pk__in=ids).update(confirmed=True)
        report.status = "verified"
        report.save()
        return Response({"status": report.status})
