import csv
from datetime import date
from zoneinfo import ZoneInfo

from django.shortcuts import render
from django.http import HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import Attendance, DemoAttendance, Person


def get_report_data(request):

    india_timezone = ZoneInfo("Asia/Kolkata")

    selected_date = request.GET.get(
        "date",
        timezone.localdate(timezone=india_timezone).isoformat()
    )

    selected_date = date.fromisoformat(selected_date)

    mode = request.GET.get("mode", "demo")

    if mode not in ["real", "demo"]:
        raise ValueError("Invalid report mode")

    if mode == "demo":

        model = DemoAttendance
        permission = "attendance.view_demoattendance"

    else:

        model = Attendance
        permission = "attendance.view_attendance"

    if not request.user.has_perm(permission):
        raise PermissionDenied

    records = model.objects.filter(
        local_date=selected_date
    ).select_related(
        "person",
        "source_suggestion__recording"
    ).order_by("first_seen")

    return selected_date, mode, records


@staff_member_required
@never_cache
@require_GET
def daily_report(request):

    try:

        selected_date, mode, records = get_report_data(request)

    except ValueError:

        return HttpResponseBadRequest("Invalid date or mode")

    context = {
        "records": records,
        "selected_date": selected_date,
        "mode": mode,
        "present_count": records.count(),
        "employee_count": Person.objects.count()
    }

    return render(
        request,
        "attendance/report.html",
        context
    )


def safe_csv_text(value):

    value = str(value)

    if value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value

    if value.startswith(("\t", "\r", "\n")):
        return "'" + value

    return value


@staff_member_required
@never_cache
@require_GET
def export_csv(request):

    try:

        selected_date, mode, records = get_report_data(request)

    except ValueError:

        return HttpResponseBadRequest("Invalid date or mode")

    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    filename = f"{mode}_attendance_{selected_date}.csv"

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Employee ID",
        "Employee Name",
        "Date",
        "First Seen IST",
        "Recording ID",
        "Report Type"
    ])

    for record in records:

        local_time = timezone.localtime(
            record.first_seen,
            timezone=ZoneInfo("Asia/Kolkata")
        )

        writer.writerow([
            safe_csv_text(record.person.employee_id),
            safe_csv_text(record.person.name),
            record.local_date,
            local_time.strftime("%H:%M:%S"),
            record.source_suggestion.recording_id,
            mode
        ])

    return response