"""Create the test data:  python manage.py seed"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()

TEST_PASSWORD = "hip-demo-2026"

# username, first name, last name, role
USERS = [
    ("dwhitfield", "Dana", "Whitfield", "Orthopaedic surgeon"),
    ("sokafor", "Sam", "Okafor", "Radiologist"),
]


class Command(BaseCommand):
    help = "Create the two test users. Safe to run again: it resets them."

    def handle(self, *args, **options):
        for username, first_name, last_name, role in USERS:
            user, _ = User.objects.update_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "role": role,
                    "email": f"{username}@example.org",
                },
            )
            user.set_password(TEST_PASSWORD)
            user.save()
        self.stdout.write(self.style.SUCCESS(f"Created {len(USERS)} test users."))
