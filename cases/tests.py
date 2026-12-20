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

    def test_a_measurement_is_saved_with_a_number(self):
        self.client.force_login(self.alice)
        url = reverse("measurement_add", args=[self.alice_case.id])
        points = [[0, 0, 0], [30, 40, 0]]
        response = self.client.post(url, points, content_type="application/json")
        self.assertEqual(response.json(), {"number": 1})
        self.alice_case.refresh_from_db()
        self.assertEqual(self.alice_case.measurements, [{"number": 1, "points": points}])

    def test_measurement_numbers_are_never_reused(self):
        self.client.force_login(self.alice)
        add = reverse("measurement_add", args=[self.alice_case.id])
        delete_1 = reverse("measurement_delete", args=[self.alice_case.id, 1])
        self.client.post(add, [[0, 0, 0], [30, 40, 0]], content_type="application/json")
        self.client.post(add, [[0, 0, 0], [0, 0, 10]], content_type="application/json")
        self.client.post(delete_1)
        self.client.post(add, [[0, 0, 0], [0, 6, 8]], content_type="application/json")
        self.alice_case.refresh_from_db()
        self.assertEqual([m["number"] for m in self.alice_case.measurements], [2, 3])
        rows = [(c.field, c.old_value, c.new_value) for c in CaseChange.objects.order_by("id")]
        self.assertEqual(
            rows,
            [
                ("measurement 1", "", "50.0 mm"),
                ("measurement 2", "", "10.0 mm"),
                ("measurement 1", "50.0 mm", "deleted"),
                ("measurement 3", "", "10.0 mm"),
            ],
        )

    def test_bad_measurements_are_refused(self):
        self.client.force_login(self.alice)
        url = reverse("measurement_add", args=[self.alice_case.id])
        same_point_twice = [[1, 1, 1], [1, 1, 1]]
        for bad_data in ["not a list", [[1, 2, 3]], [[0, 0], [1, 1]], [["x", 0, 0], [1, 1, 1]], same_point_twice]:
            response = self.client.post(url, bad_data, content_type="application/json")
            self.assertEqual(response.status_code, 400)
        self.alice_case.refresh_from_db()
        self.assertEqual(self.alice_case.measurements, [])

    def test_user_cannot_change_measurements_on_another_users_case(self):
        self.bob_case.measurements = [{"number": 1, "points": [[0, 0, 0], [1, 1, 1]]}]
        self.bob_case.save()
        self.client.force_login(self.alice)
        add = reverse("measurement_add", args=[self.bob_case.id])
        delete_1 = reverse("measurement_delete", args=[self.bob_case.id, 1])
        response = self.client.post(add, [[0, 0, 0], [2, 2, 2]], content_type="application/json")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.post(delete_1).status_code, 404)
        self.bob_case.refresh_from_db()
        self.assertEqual(len(self.bob_case.measurements), 1)
