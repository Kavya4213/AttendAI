from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.http import FileResponse, Http404, HttpResponseBadRequest
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import MatchSuggestion, Recording, Person
from django.db import transaction
from .attendance_logic import create_attendance

@staff_member_required
@never_cache
def review_suggestions(request):

    suggestions = MatchSuggestion.objects.filter(
        recording__status=Recording.Status.COMPLETE
    ).select_related(
        "person", "recording"
    ).order_by("id")

    people = Person.objects.all().order_by("employee_id")

    context = {
    "suggestions": suggestions,
    "people": people,
    "total": suggestions.count(),
    "pending": suggestions.filter(
        decision="pending"
    ).count(),
    "reviewed": suggestions.exclude(
        decision="pending"
    ).count()
    }

    return render(
        request,
        "attendance/review.html",
        context
    )


@staff_member_required
@never_cache
def evidence(request, suggestion_id):

    suggestion = get_object_or_404(
        MatchSuggestion,
        pk=suggestion_id,
        recording__status=Recording.Status.COMPLETE
    )

    if not suggestion.crop:
        raise Http404("No evidence image")

    try:
        return FileResponse(
            suggestion.crop.open("rb"),
            content_type="image/jpeg"
        )

    except FileNotFoundError:
        raise Http404("Evidence file not found")


@staff_member_required
@permission_required(
    "attendance.change_matchsuggestion",
    raise_exception=True
)
@require_POST
def review_decision(request, suggestion_id):

    suggestion = get_object_or_404(
        MatchSuggestion,
        pk=suggestion_id,
        recording__status=Recording.Status.COMPLETE
    )

    decision = request.POST.get("decision")

    if decision not in ["confirmed", "rejected"]:
        return HttpResponseBadRequest("Invalid decision")

    updates = {
        "decision": decision,
        "reviewed_by": request.user,
        "reviewed_at": timezone.now()
    }

    if decision == "confirmed":

        person_id = request.POST.get("person_id")
        if suggestion.recording.demo_mode:
            # Bind acceptance to the stored candidate, never a client-selected ID.
            person = suggestion.person
            if not person or (person_id is not None and person_id != str(person.pk)):
                return HttpResponseBadRequest("Unknown or changed candidate.")
            if suggestion.recording.volunteer_matching and not person.volunteer_opt_in:
                return HttpResponseBadRequest("Volunteer consent withdrawn.")
        else:
            if not person_id or not person_id.isdecimal() or len(person_id) > 18:
                return HttpResponseBadRequest("Select a valid employee for manual review.")
            person = get_object_or_404(Person, pk=int(person_id))

        updates["person"] = person

    try:

        with transaction.atomic():

            updated = MatchSuggestion.objects.filter(
                pk=suggestion.id,
                decision=MatchSuggestion.Decision.PENDING
            ).update(**updates)

            if updated and decision == "confirmed":

                suggestion.refresh_from_db()

                create_attendance(suggestion)

    except ValueError as error:

        return HttpResponseBadRequest(str(error))

    return redirect("review")