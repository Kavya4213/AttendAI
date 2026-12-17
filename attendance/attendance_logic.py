from datetime import timedelta
from math import isfinite
from zoneinfo import ZoneInfo

from django.utils import timezone
from django.db import transaction

from .models import Attendance, DemoAttendance


@transaction.atomic
def create_attendance(suggestion):

    if suggestion.person is None:
        raise ValueError("No employee assigned")

    if suggestion.decision != "confirmed":
        raise ValueError("Suggestion is not confirmed")

    if suggestion.recording.volunteer_matching:
        if not suggestion.recording.demo_mode or not suggestion.person.volunteer_opt_in:
            raise ValueError("Volunteer attendance must be opted-in and demo-only")

    offset = suggestion.first_seen_offset

    if not isfinite(offset) or offset < 0:
        raise ValueError("Invalid appearance offset")

    first_seen = (
        suggestion.recording.start_time
        + timedelta(seconds=offset)
    )

    local_date = timezone.localtime(
        first_seen,
        timezone=ZoneInfo("Asia/Kolkata")
    ).date()

    if suggestion.recording.demo_mode:
        attendance_model = DemoAttendance
    else:
        attendance_model = Attendance

    attendance, created = attendance_model.objects.get_or_create(
        person=suggestion.person,
        local_date=local_date,
        defaults={
            "first_seen": first_seen,
            "source_suggestion": suggestion
        }
    )

    if not created:

        attendance_model.objects.filter(
            pk=attendance.pk,
            first_seen__gt=first_seen
        ).update(
            first_seen=first_seen,
            source_suggestion=suggestion
        )

        attendance.refresh_from_db()

    return attendance