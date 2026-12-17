from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command


User = get_user_model()


class RolePermissionTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        call_command("setup_roles")

        cls.reviewer = User.objects.create_user(
            username="reviewer_test",
            is_staff=True
        )

        cls.reviewer.groups.add(
            Group.objects.get(name="Reviewer")
        )

        cls.report_viewer = User.objects.create_user(
            username="report_viewer_test",
            is_staff=True
        )

        cls.report_viewer.groups.add(
            Group.objects.get(name="Report Viewer")
        )

    def login_as(self, user):

        self.client.force_login(
            user,
            backend="django.contrib.auth.backends.ModelBackend"
        )

    def test_anonymous_user_cannot_access_review(self):

        response = self.client.get(
            "/attendance/review/"
        )

        self.assertEqual(response.status_code, 302)

    def test_reviewer_can_access_verification(self):

        self.login_as(self.reviewer)

        response = self.client.get(
            "/attendance/review/"
        )

        self.assertEqual(response.status_code, 200)

    def test_reviewer_cannot_add_employee(self):

        self.login_as(self.reviewer)

        response = self.client.get(
            "/attendance/employees/add/"
        )

        self.assertEqual(response.status_code, 403)

    def test_reviewer_cannot_upload_recording(self):

        self.login_as(self.reviewer)

        response = self.client.get(
            "/attendance/recordings/upload/"
        )

        self.assertEqual(response.status_code, 403)

    def test_report_viewer_can_access_reports(self):

        self.login_as(self.report_viewer)

        response = self.client.get(
            "/attendance/report/"
        )

        self.assertEqual(response.status_code, 200)

    def test_report_viewer_cannot_access_verification(self):

        self.login_as(self.report_viewer)

        response = self.client.get(
            "/attendance/review/"
        )

        self.assertEqual(response.status_code, 403)

    def test_report_viewer_cannot_queue_recording(self):

        self.login_as(self.report_viewer)

        response = self.client.post(
            "/attendance/recordings/1/queue/"
        )

        self.assertEqual(response.status_code, 403)