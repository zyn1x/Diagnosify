from django.contrib.auth.models import User
from django.db import models


class Timed(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ("-id",)


class Owned(Timed):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta(Timed.Meta):
        abstract = True
