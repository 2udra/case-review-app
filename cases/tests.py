from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class CaseAccessTests(TestCase):
    """Who can see what. Alice is the user making the requests."""

    def setUp(self):
        self.alice = User.objects.create_user("alice", password="test-password")

    def test_logged_out_visitor_is_sent_to_login(self):
        response = self.client.get(reverse("case_list"))
        self.assertRedirects(response, "/login/?next=/")

    def test_logged_in_user_sees_the_case_list(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_list"))
        self.assertEqual(response.status_code, 200)
