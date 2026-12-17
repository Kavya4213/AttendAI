from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import (
    Person,
    Recording,
    MatchSuggestion,
    Attendance,
    DemoAttendance
)


class AttendanceWorkflowTests(TestCase):

    def setUp(self):

        self.admin = get_user_model().objects.create_superuser(
            username="testadmin",
            password="test-password-123"
        )

        self.client.force_login(self.admin)

        self.person = Person.objects.create(
            employee_id="EMP001",
            name="Test Employee"
        )

        self.recording = Recording.objects.create(
            video="recordings/test.mp4",
            start_time=datetime(
                2026, 12, 16, 3, 30,
                tzinfo=timezone.utc
            ),
            status=Recording.Status.COMPLETE,
            demo_mode=True
        )

    def make_suggestion(self, offset=120):

        return MatchSuggestion.objects.create(
            recording=self.recording,
            person=self.person,
            first_seen_offset=offset,
            decision=MatchSuggestion.Decision.PENDING
        )

    def submit_decision(self, suggestion, decision):

        return self.client.post(
            reverse(
                "review_decision",
                args=[suggestion.id]
            ),
            {
                "decision": decision,
                "person_id": self.person.id
            }
        )

    def test_confirmation_creates_attendance(self):

        suggestion = self.make_suggestion()

        response = self.submit_decision(
            suggestion,
            "confirmed"
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            DemoAttendance.objects.count(),
            1
        )

    def test_rejection_does_not_create_attendance(self):

        suggestion = self.make_suggestion()

        self.submit_decision(
            suggestion,
            "rejected"
        )

        self.assertEqual(
            DemoAttendance.objects.count(),
            0
        )

    def test_duplicate_attendance_prevention(self):

        first = self.make_suggestion(120)
        second = self.make_suggestion(300)

        self.submit_decision(first, "confirmed")
        self.submit_decision(second, "confirmed")

        self.assertEqual(
            DemoAttendance.objects.count(),
            1
        )

    def test_earliest_appearance_is_retained(self):

        first = self.make_suggestion(300)
        second = self.make_suggestion(60)

        self.submit_decision(first, "confirmed")
        self.submit_decision(second, "confirmed")

        record = DemoAttendance.objects.get()

        local_time = record.first_seen.astimezone(
            ZoneInfo("Asia/Kolkata")
        )

        self.assertEqual(
            local_time.strftime("%H:%M:%S"),
            "09:01:00"
        )

    def test_demo_attendance_is_separate(self):

        suggestion = self.make_suggestion()

        self.submit_decision(
            suggestion,
            "confirmed"
        )

        self.assertEqual(
            Attendance.objects.count(),
            0
        )

        self.assertEqual(
            DemoAttendance.objects.count(),
            1
        )

    def test_unauthenticated_access(self):

        self.client.logout()

        response = self.client.get(
            reverse("daily_report")
        )

        self.assertEqual(response.status_code, 302)

    def test_csv_export(self):

        suggestion = self.make_suggestion()

        self.submit_decision(
            suggestion,
            "confirmed"
        )

        response = self.client.get(
            reverse("export_csv"),
            {
                "date": "2026-12-16",
                "mode": "demo"
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "text/csv",
            response["Content-Type"]
        )

        self.assertContains(response, "EMP001")

    def test_invalid_report_date(self):

        response = self.client.get(
            reverse("daily_report"),
            {
                "date": "invalid-date",
                "mode": "demo"
            }
        )

        self.assertEqual(response.status_code, 400)