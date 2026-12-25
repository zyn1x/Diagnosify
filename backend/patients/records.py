from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils import timezone
from pgvector.django import VectorField

from .base import Owned, Timed


class Symptom(Timed):
    code = models.SlugField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ("name",)


class Assessment(Owned):
    status = models.CharField(max_length=40, default="draft")
    research = models.JSONField(default=dict, blank=True)
    safety_version = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ("-id",)
        indexes = [  # noqa: RUF012
            models.Index(fields=["owner", "-created"])
        ]


STATES = [(s, s) for s in ("present", "absent", "unknown", "unasked")]


class Finding(Timed):
    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name="findings"
    )
    symptom = models.ForeignKey(Symptom, on_delete=models.PROTECT)
    state = models.CharField(max_length=10, choices=STATES)
    values = models.JSONField(default=list, blank=True)
    severity = models.CharField(max_length=40, blank=True)
    duration = models.CharField(max_length=80, blank=True)
    frequency = models.CharField(max_length=80, blank=True)
    onset = models.CharField(max_length=80, blank=True)
    location = models.CharField(max_length=100, blank=True)
    aggravating = models.CharField(max_length=250, blank=True)
    relieving = models.CharField(max_length=250, blank=True)
    associated = models.CharField(max_length=250, blank=True)

    class Meta:
        unique_together = (("assessment", "symptom"),)


class Vital(Owned):
    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name="vitals", null=True
    )
    kind = models.CharField(max_length=24)
    value = models.FloatField()
    unit = models.CharField(max_length=16)
    normalized = models.FloatField()
    measured = models.DateTimeField(default=timezone.now, db_index=True)
    source = models.CharField(max_length=40, default="self")
    validation = models.CharField(max_length=20, default="format_checked")


class SafetyPolicy(Timed):
    version = models.CharField(max_length=32, unique=True)
    source = models.URLField()
    enabled = models.BooleanField(default=True)


class Question(Timed):
    field = models.CharField(max_length=40, unique=True)
    prompt = models.CharField(max_length=250)
    priority = models.PositiveSmallIntegerField()


class Answer(Timed):
    assessment = models.ForeignKey(
        Assessment, related_name="answers", on_delete=models.CASCADE
    )
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    text = models.CharField(max_length=250)

    class Meta:
        unique_together = (("assessment", "question"),)


class Report(Owned):
    file = models.FileField(upload_to="reports/")
    status = models.CharField(max_length=24, default="queued")


class Lab(Timed):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="labs")
    name = models.CharField(max_length=70)
    unit = models.CharField(max_length=20)
    value = models.DecimalField(max_digits=11, decimal_places=5)
    page = models.PositiveSmallIntegerField()
    original = models.TextField()
    measured = models.DateField(null=True)
    confirmed = models.BooleanField(default=False)


@receiver(post_delete, sender=Report)
def remove_private_file(sender, instance, **kwargs):
    transaction.on_commit(lambda: instance.file.delete(save=False))


class Disease(Timed):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField()
    symptoms = models.TextField()
    causes = models.TextField()
    risks = models.TextField()
    investigations = models.TextField()
    treatments = models.TextField()
    complications = models.TextField()
    reference = models.URLField()
    verified = models.DateField(null=True, blank=True)


class Medicine(Timed):
    name = models.CharField(max_length=160, unique=True)
    category = models.CharField(max_length=100)
    indications = models.TextField()
    contraindications = models.TextField()
    interactions = models.TextField()
    side_effects = models.TextField()
    prescription_required = models.BooleanField(default=True)
    reference = models.URLField()
    reviewed = models.DateField(null=True, blank=True)


class Brand(Timed):
    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, related_name="brands"
    )
    name = models.CharField(max_length=150, unique=True)


class Indication(Timed):
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE)
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE)
    reviewed = models.DateField()
    reference = models.URLField()

    class Meta:
        unique_together = (("disease", "medicine"),)


class Pharmacy(Timed):
    name = models.CharField(max_length=80, unique=True)
    url = models.URLField(unique=True)
    verified = models.DateField(null=True, blank=True)


class MedicalSource(Timed):
    title = models.CharField(max_length=200)
    url = models.URLField(unique=True)
    license = models.CharField(max_length=200)
    content = models.TextField(max_length=100000)
    approved = models.BooleanField(default=False)


class Passage(Timed):
    source = models.ForeignKey(
        MedicalSource, on_delete=models.CASCADE, related_name="passages"
    )
    text = models.TextField()
    embedding = VectorField(dimensions=512)


class ModelVersion(Timed):
    version = models.CharField(max_length=128, unique=True)
    scope = models.JSONField()


class Prediction(Owned):
    model = models.ForeignKey(ModelVersion, on_delete=models.PROTECT)
    case = models.PositiveSmallIntegerField()
    result = models.JSONField()
