from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Case, CaseChange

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

    def test_note_and_status_are_saved(self):
        self.client.force_login(self.alice)
        url = reverse("case_save", args=[self.alice_case.id])
        self.client.post(url, {"status": "reviewed", "note": "Looks normal."})
        self.alice_case.refresh_from_db()
        self.assertEqual(self.alice_case.status, "reviewed")
        self.assertEqual(self.alice_case.note, "Looks normal.")

    def test_changes_are_recorded_in_the_history(self):
        self.client.force_login(self.alice)
        url = reverse("case_save", args=[self.alice_case.id])
        self.client.post(url, {"status": "in_review", "note": ""})
        change = CaseChange.objects.get()  # one row: the status changed, the note did not
        self.assertEqual(change.user, self.alice)
        self.assertEqual((change.field, change.old_value, change.new_value), ("status", "New", "In review"))

    def test_user_cannot_save_a_note_on_another_users_case(self):
        self.client.force_login(self.alice)
        url = reverse("case_save", args=[self.bob_case.id])
        response = self.client.post(url, {"status": "reviewed", "note": "Not mine."})
        self.assertEqual(response.status_code, 404)
        self.bob_case.refresh_from_db()
        self.assertEqual(self.bob_case.status, "new")
        self.assertEqual(self.bob_case.note, "")

    def test_measurements_are_saved(self):
        self.client.force_login(self.alice)
        url = reverse("case_measurements", args=[self.alice_case.id])
        measurement = [[0, 0, 0], [30, 40, 0]]
        response = self.client.post(url, [measurement], content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.alice_case.refresh_from_db()
        self.assertEqual(self.alice_case.measurements, [measurement])

    def test_bad_measurements_are_refused(self):
        self.client.force_login(self.alice)
        url = reverse("case_measurements", args=[self.alice_case.id])
        for bad_data in ["not a list", [[1, 2, 3]], [[[0, 0], [1, 1]]], [[["x", 0, 0], [1, 1, 1]]]]:
            response = self.client.post(url, bad_data, content_type="application/json")
            self.assertEqual(response.status_code, 400)
        self.alice_case.refresh_from_db()
        self.assertEqual(self.alice_case.measurements, [])

    def test_user_cannot_save_measurements_on_another_users_case(self):
        self.client.force_login(self.alice)
        url = reverse("case_measurements", args=[self.bob_case.id])
        response = self.client.post(url, [[[0, 0, 0], [1, 1, 1]]], content_type="application/json")
        self.assertEqual(response.status_code, 404)
        self.bob_case.refresh_from_db()
        self.assertEqual(self.bob_case.measurements, [])
