from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class ProfileTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            "alice",
            password="test-password",
            first_name="Alice",
            last_name="Example",
            email="alice@example.org",
            role="Surgeon",
        )
        self.client.force_login(self.alice)

    def test_user_can_edit_their_name(self):
        self.client.post(reverse("profile"), {"first_name": "Alicia", "last_name": "Sample"})
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.get_full_name(), "Alicia Sample")

    def test_role_and_email_cannot_be_changed(self):
        self.client.post(
            reverse("profile"),
            {
                "first_name": "Alice",
                "last_name": "Example",
                "role": "Administrator",
                "email": "someone.else@example.org",
            },
        )
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.role, "Surgeon")
        self.assertEqual(self.alice.email, "alice@example.org")
