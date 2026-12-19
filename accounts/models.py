from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Django's built-in user (username, password, name, email) plus a role."""

    role = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.get_full_name() or self.username
