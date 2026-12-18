"""Regression tests for the recording action in Django Admin."""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Recording


class AdminQueueTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles")
        cls.recording = Recording.objects.create(
            video="recordings/example.mp4",
            status=Recording.Status.UPLOADED,
            demo_mode=True,
        )

    def try_queue_as(self, group_name, expected_action):
        user = get_user_model().objects.create_user(username="staff", is_staff=True)
        user.groups.add(Group.objects.get(name=group_name))
        self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
        url = reverse("admin:attendance_recording_changelist")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        actions = admin.site.get_model_admin(Recording).get_actions(response.wsgi_request)
        self.assertEqual("queue_recordings" in actions, expected_action)
        self.client.post(url, {
            "action": "queue_recordings",
            "_selected_action": str(self.recording.pk),
            "index": "0",
        })
        self.recording.refresh_from_db()

    def test_reviewer_cannot_queue_in_admin(self):
        self.try_queue_as("Reviewer", expected_action=False)
        self.assertEqual(self.recording.status, Recording.Status.UPLOADED)

    def test_hr_manager_can_queue_in_admin(self):
        self.try_queue_as("HR Manager", expected_action=True)
        self.assertEqual(self.recording.status, Recording.Status.PENDING)
