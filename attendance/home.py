"""Read-only AttendAI homepage; reuse the existing application permissions."""
from datetime import timedelta
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import Attendance, DemoAttendance, MatchSuggestion, Person, Recording


@staff_member_required
@never_cache
@require_GET
def dashboard(request):
    user = request.user
    mode = request.GET.get("mode", "demo")
    if mode not in ("demo", "real"):
        mode = "demo"
    model = DemoAttendance if mode == "demo" else Attendance
    if not user.has_perm("attendance.view_" + model._meta.model_name):
        # A staff user with only one report permission may use that dataset.
        other = Attendance if mode == "demo" else DemoAttendance
        if user.has_perm("attendance.view_" + other._meta.model_name):
            model = other
            mode = "real" if mode == "demo" else "demo"
        else:
            raise PermissionDenied

    today = timezone.localdate()
    start = today - timedelta(days=6)
    days = {start + timedelta(days=i): 0 for i in range(7)}
    for row in model.objects.filter(local_date__range=(start,today)).values("local_date").annotate(n=Count("pk")):
        days[row["local_date"]] = row["n"]
    peak = max(1, *days.values())
    trend = [
        {"date": day, "label": day.strftime("%a"), "value": n, "height": round(100*n/peak)}
        for day,n in days.items()
    ]
    recording_count = pending = complete = processing = None
    recent = []
    if user.has_perm("attendance.view_recording"):
        recordings = Recording.objects.filter(demo_mode=(mode == "demo"))
        counts = {x["status"]: x["n"] for x in recordings.values("status").annotate(n=Count("pk"))}
        recording_count = sum(counts.values())
        processing = counts.get("processing", 0)
        complete = counts.get("complete", 0)
        recent = list(recordings.order_by("-uploaded_at", "-pk")[:5])
    if user.has_perm("attendance.view_matchsuggestion"):
        pending = MatchSuggestion.objects.filter(
            recording__demo_mode=(mode == "demo"),
            recording__status=Recording.Status.COMPLETE,
            decision=MatchSuggestion.Decision.PENDING,
        ).count()
    return render(request, "attendance/dashboard.html", {
        "mode": mode, "today": today, "trend": trend, "total": sum(days.values()),
        "employees": Person.objects.count() if user.has_perm("attendance.view_person") else None,
        "present": days[today], "recording_count": recording_count,
        "processing": processing, "complete": complete, "pending": pending, "recent": recent,
    })
