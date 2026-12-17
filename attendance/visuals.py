"""Read-only dashboard telemetry; does not identify people or modify attendance."""
from datetime import date, timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import JsonResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import Attendance, DemoAttendance, MatchSuggestion, Recording


@staff_member_required
@never_cache
@require_GET
def dashboard_data(request):
    mode = request.GET.get("mode", "demo")
    if mode not in ("demo", "real"):
        return JsonResponse({"error": "Invalid report mode"}, status=400)
    try:
        end = date.fromisoformat(request.GET.get("date", timezone.localdate().isoformat()))
        start = end - timedelta(days=6)
    except (ValueError, OverflowError):
        return JsonResponse({"error": "Invalid date"}, status=400)

    model = DemoAttendance if mode == "demo" else Attendance
    if not request.user.has_perm(f"attendance.view_{model._meta.model_name}"):
        raise PermissionDenied

    dates = {start + timedelta(days=i): 0 for i in range(7)}
    counts = model.objects.filter(local_date__range=(start, end)).values("local_date").annotate(total=Count("pk"))
    for item in counts:
        dates[item["local_date"]] = item["total"]
    data = {
        "trend": [{"date": d.isoformat(), "label": d.strftime("%a"), "count": n} for d, n in dates.items()],
        "recordings": None, "recent": [], "evidence": None,
        "selected_count": dates[end],
        "updated": timezone.now().isoformat(),
    }

    if request.user.has_perm("attendance.view_recording"):
        qs = Recording.objects.filter(demo_mode=(mode == "demo"))
        states = {item["status"]: item["total"] for item in qs.values("status").annotate(total=Count("pk"))}
        data["recordings"] = {key: states.get(key, 0) for key in ("uploaded", "pending", "processing", "complete", "failed")}
        data["recent"] = [
            {"id": r.pk, "status": r.status}
            for r in qs.order_by("-uploaded_at", "-pk")[:5]
        ]
        if request.user.has_perm("attendance.view_matchsuggestion"):
            latest = (MatchSuggestion.objects.filter(
                recording__in=qs.filter(status=Recording.Status.COMPLETE),
            ).exclude(crop="").exclude(crop__isnull=True)
              .order_by("-recording__uploaded_at", "-pk").first())
            if latest and latest.crop:
                data["evidence"] = {
                    "url": reverse("evidence", args=[latest.pk]),
                    "recording": latest.recording_id,
                }

    return JsonResponse(data)
