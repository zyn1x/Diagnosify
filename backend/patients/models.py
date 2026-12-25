from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from . import records  # noqa: F401
from .base import Owned, Timed


class Profile(Timed):
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    name = models.CharField(max_length=80, blank=True)
    age = models.PositiveSmallIntegerField(
        null=True, validators=[MaxValueValidator(130)]
    )
    sex = models.CharField(
        max_length=1,
        choices=[("F", "Female"), ("M", "Male"), ("U", "Unspecified")],
        default="U",
    )
    height_cm = models.FloatField(
        null=True, validators=[MinValueValidator(1), MaxValueValidator(300)]
    )
    weight_kg = models.FloatField(
        null=True, validators=[MinValueValidator(1), MaxValueValidator(700)]
    )
    lifestyle = models.CharField(max_length=1500, blank=True)


class Consent(Owned):
    research = models.BooleanField(default=False)
    external_ai = models.BooleanField(default=False)


class Entry(Owned):
    name = models.CharField(max_length=160)
    notes = models.CharField(max_length=1200, blank=True)

    class Meta(Owned.Meta):
        abstract = True


class History(Entry):
    category = models.CharField(
        max_length=20,
        choices=[(k, k) for k in ("illness", "chronic", "family", "surgery")],
    )


class Allergy(Entry):
    pass


class Medication(Entry):
    current = models.BooleanField(default=True)


class Audit(Owned):
    action = models.CharField(max_length=64)


def consent(user):
    return Consent.objects.filter(owner=user).first()
