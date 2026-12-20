from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Case

User = get_user_model()


class CaseAccessTests(TestCase):
    """Who can see what. Alice and Bob have one case each; Alice makes the requests."""

    def setUp(self):
        self.alice = User.objects.create_user("alice", password="test-password")
        self.bob = User.objects.create_user("bob", password="test-password")
        self.alice_case = Case.objects.create(
            patient_name="Ann Example", patient_id="T-1", age=12, assigned_to=self.alice
        )
        self.bob_case = Case.objects.create(
            patient_name="Ben Example", patient_id="T-2", age=15, assigned_to=self.bob
        )

    def test_logged_out_visitor_is_sent_to_login(self):
        response = self.client.get(reverse("case_list"))
        self.assertRedirects(response, "/login/?next=/")
        response = self.client.get(reverse("case_review", args=[self.alice_case.id]))
        self.assertEqual(response.status_code, 302)

    def test_case_list_shows_only_my_cases(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_list"))
        self.assertContains(response, "Ann Example")
        self.assertNotContains(response, "Ben Example")

    def test_user_can_open_their_own_case(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_review", args=[self.alice_case.id]))
        self.assertContains(response, "Ann Example")

    def test_user_cannot_open_another_users_case(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_review", args=[self.bob_case.id]))
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, "Ben Example", status_code=404)
