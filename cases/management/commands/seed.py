"""Create the test data:  python manage.py seed"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from cases.models import Case

User = get_user_model()

TEST_PASSWORD = "hip-demo-2026"

# username, first name, last name, role
USERS = [
    ("dwhitfield", "Dana", "Whitfield", "Orthopaedic surgeon"),
    ("sokafor", "Sam", "Okafor", "Radiologist"),
]

# patient name, patient ID, age, username of the assigned user (all made up)
CASES = [
    ("Lena Hartwell", "P-1001", 14, "dwhitfield"),
    ("Owen Bixby", "P-1002", 9, "dwhitfield"),
    ("Mira Castellan", "P-1003", 16, "sokafor"),
    ("Theo Albright", "P-1004", 11, "sokafor"),
]


class Command(BaseCommand):
    help = "Create the two test users and their cases. Safe to run again: it resets them."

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

        for patient_name, patient_id, age, username in CASES:
            Case.objects.update_or_create(
                patient_id=patient_id,
                defaults={
                    "patient_name": patient_name,
                    "age": age,
                    "assigned_to": User.objects.get(username=username),
                },
            )
        self.stdout.write(
            self.style.SUCCESS(f"Created {len(USERS)} test users and {len(CASES)} cases.")
        )
