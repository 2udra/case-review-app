from django.conf import settings
from django.db import models


class Case(models.Model):
    """One patient case, assigned to one user."""

    patient_name = models.CharField(max_length=100)
    patient_id = models.CharField(max_length=20, unique=True)
    age = models.PositiveSmallIntegerField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cases"
    )

    def __str__(self):
        return f"{self.patient_id} {self.patient_name}"
