from django.conf import settings
from django.db import models


class Case(models.Model):
    """One patient case, assigned to one user."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_REVIEW = "in_review", "In review"
        REVIEWED = "reviewed", "Reviewed"

    patient_name = models.CharField(max_length=100)
    patient_id = models.CharField(max_length=20, unique=True)
    age = models.PositiveSmallIntegerField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cases"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    note = models.TextField(blank=True)
    # A list of measurements. Each one has a number and two 3D points:
    # {"number": 1, "points": [[x, y, z], [x, y, z]]}.
    measurements = models.JSONField(default=list, blank=True)
    # How many measurements were ever made on this case. A new one gets the next
    # number, so a number is never used twice, even after a delete.
    measurements_made = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.patient_id} {self.patient_name}"


class CaseChange(models.Model):
    """One row of history: who changed what on a case, and when."""

    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="changes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    field = models.CharField(max_length=20)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]
