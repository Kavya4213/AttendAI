"""AttendAI staff workspace. Existing processor and attendance service stay unchanged."""
import csv
from datetime import date, timedelta
from functools import wraps
from zoneinfo import ZoneInfo
from django import forms
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count
from django.db import transaction
from urllib.parse import urlencode
from django.http import FileResponse, Http404, HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from ..models import Person, ReferencePhoto, Recording, MatchSuggestion, Attendance, DemoAttendance
from .. import views as original_views
from ..models import check_roster

IST = ZoneInfo("Asia/Kolkata")


def staff(view):
    return staff_member_required(never_cache(view), login_url="premium_login")


def allowed(user, model, action="view"):
    return user.has_perm(f"attendance.{action}_{model._meta.model_name}")


def check(user, model, action="view"):
    if not allowed(user, model, action):
        raise PermissionDenied


class StaffLoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise ValidationError("This workspace is for authorized staff.", code="not_staff")


class WorkspaceLogin(LoginView):
    template_name = "premium/login.html"
    authentication_form = StaffLoginForm
    next_page = "dashboard"


class WorkspaceLogout(LogoutView):
    next_page = "premium_login"


class PersonForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = ("employee_id", "name", "volunteer_opt_in")
        labels = {"volunteer_opt_in": "Enroll in the SFace demo (up to five volunteers)"}


class RecordingForm(forms.ModelForm):
    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"],
        initial=lambda: timezone.localtime(timezone.now()).replace(second=0,microsecond=0),
        help_text="Local recording start time (India). Use the actual recording start, not the upload time.",
    )
    processing = forms.ChoiceField(
        label="Processing mode",
        choices=[
            ("", "Choose how to process this clip"),
            ("sface", "SFace demo · compare faces with reference photos"),
            ("real", "Real · detect faces for manual identification"),
            ("simulation", "Simulation · sample cards without face images"),
        ],
        help_text="Only SFace compares faces. SFace and simulation write demo records only.",
    )
    volunteer_matching = forms.BooleanField(
        required=False,
        label="SFace only — I have documented consent from everyone in this clip.",
        help_text="Leave unchecked for Real or Simulation.",
    )

    class Meta:
        model = Recording
        fields = ("video", "start_time", "processing", "volunteer_matching")
        widgets = {"video": forms.ClearableFileInput(attrs={"accept": ".mp4,video/mp4"})}

    def clean(self):
        data = super().clean()
        mode = data.get("processing")
        consent = data.get("volunteer_matching", False)
        self.instance.demo_mode = mode != "real"
        if mode and consent != (mode == "sface"):
            self.add_error("volunteer_matching", (
                "SFace requires documented consent from everyone in the video."
                if mode == "sface" else "Only select this checkbox for the SFace demo."
            ))
        return data

    def clean_video(self):
        f = self.cleaned_data["video"]
        if not f.name.lower().endswith(".mp4") or not 0 < f.size <= 50 * 1024 * 1024:
            raise ValidationError("Upload a non-empty MP4 file of at most 50 MiB.")
        return f


def mode_for(request):
    return request.GET.get("mode", "demo" if allowed(request.user, DemoAttendance) else "real")


def report_model(request, mode):
    if mode not in ("demo", "real"):
        raise ValueError("Invalid dataset")
    model = DemoAttendance if mode == "demo" else Attendance
    check(request.user, model)
    return model


def report_date(request):
    selected = request.GET.get("date", timezone.localdate(timezone=IST).isoformat())
    result = date.fromisoformat(selected)
    if not 1900 <= result.year <= 9998:
        raise ValueError("Invalid date")
    return result


def trend_data(model, end):
    dates = {end-timedelta(days=i): 0 for i in range(6,-1,-1)}
    for row in model.objects.filter(local_date__range=(min(dates),end)).values("local_date").annotate(n=Count("pk")):
        dates[row["local_date"]] = row["n"]
    peak = max(1,*dates.values())
    return [{"date":d.isoformat(),"label":d.strftime("%a"),"count":n,"height":round(n*100/peak)} for d,n in dates.items()]


def snapshot(request, mode, day):
    model = report_model(request, mode)
    trend = trend_data(model, day)
    permitted = allowed(request.user, Recording)
    states = None
    recent = []
    if permitted:
        qs = Recording.objects.filter(demo_mode=(mode=="demo"))
        counts = {r["status"]:r["n"] for r in qs.values("status").annotate(n=Count("pk"))}
        states = {s:counts.get(s,0) for s in ("uploaded","pending","processing","complete","failed")}
        recent = [{"id":r.pk,"status":r.status,"display":r.get_status_display()} for r in qs.order_by("-uploaded_at","-pk")[:4]]
    pending = None
    if allowed(request.user, MatchSuggestion):
        pending = MatchSuggestion.objects.filter(recording__demo_mode=(mode=="demo"),recording__status=Recording.Status.COMPLETE,decision=MatchSuggestion.Decision.PENDING).count()
    return {"trend":trend,"present":trend[-1]["count"],"states":states,"recent":recent,"pending":pending,
            "employees":Person.objects.count() if allowed(request.user,Person) else None,
            "updated":timezone.now().isoformat()}


@staff
@require_GET
def dashboard(request):
    mode=mode_for(request)
    if mode not in ("demo","real"):
        return HttpResponseBadRequest("Invalid dataset")
    both = (allowed(request.user,DemoAttendance),allowed(request.user,Attendance))
    if not any(both):
        return render(request,"premium/dashboard.html",{"mode":mode,"day":timezone.localdate(timezone=IST),"restricted":True})
    if not both[0 if mode=="demo" else 1]:
        mode="real" if mode=="demo" else "demo"
    day=timezone.localdate(timezone=IST)
    return render(request,"premium/dashboard.html",{"mode":mode,"day":day,"data":snapshot(request,mode,day)})


@staff
@require_GET
def dashboard_data(request):
    try:
        return JsonResponse(snapshot(request,mode_for(request),report_date(request)))
    except (ValueError,OverflowError):
        return JsonResponse({"error":"Invalid date or dataset"},status=400)


@staff
@require_GET
def employees(request):
    check(request.user,Person)
    from django.db.models import Q
    query=request.GET.get("q","").strip()[:100]
    people=Person.objects.annotate(photo_count=Count("reference_photos")).order_by("employee_id")
    if query:
        people=people.filter(Q(employee_id__icontains=query)|Q(name__icontains=query))
    return render(request,"premium/employees.html",{"people":people[:200],"query":query,"total":people.count(),
        "opted_count":Person.objects.filter(volunteer_opt_in=True).count()})


@staff
@require_http_methods(["GET","POST"])
@transaction.atomic
def employee_form(request, pk=None):
    check(request.user,Person,"change" if pk else "add")
    if request.method == "POST" and request.POST.get("volunteer_opt_in"):
        list(Person.objects.select_for_update().filter(volunteer_opt_in=True).order_by("pk").values_list("pk", flat=True))
    person=get_object_or_404(Person,pk=pk) if pk else None
    form=PersonForm(request.POST if request.method=="POST" else None,instance=person)
    if request.method=="POST" and form.is_valid():
        form.save()
        messages.success(request,"Employee details saved.")
        return redirect("employees") if allowed(request.user,Person) else redirect("dashboard")
    return render(request,"premium/form.html",{"form":form,"heading":"Edit employee" if pk else "Add employee","description":"Register a unique employee ID and name.","back":"employees","section":"employees"})


@staff
@require_http_methods(["GET","POST"])
@transaction.atomic
def reference_form(request, pk):
    check(request.user, ReferencePhoto, "add")
    check(request.user, Person)
    person = get_object_or_404(Person.objects.select_for_update(), pk=pk)
    form_class = forms.modelform_factory(ReferencePhoto, fields=["image"])
    form = form_class(request.POST if request.method=="POST" else None,
                      request.FILES if request.method=="POST" else None,
                      instance=ReferencePhoto(person=person))
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Reference image saved privately.")
        return redirect("employees")
    return render(request, "premium/form.html", {
        "form":form, "heading":"Add reference photo",
        "description":f"{person.employee_id} · {person.name} · {person.reference_photos.count()} of 3 photos saved. Use a different, clear photo with exactly one face.",
        "back":"employees", "section":"employees",
    })


@staff
@require_GET
def recordings(request):
    check(request.user,Recording)
    selected=request.GET.get("status","")
    qs=Recording.objects.all().order_by("-uploaded_at","-pk")
    if selected in dict(Recording.Status.choices):
        qs=qs.filter(status=selected)
    return render(request,"premium/recordings.html",{"recordings":qs[:200],"selected":selected,"statuses":Recording.Status.choices})


@staff
@require_http_methods(["GET","POST"])
def upload(request):
    check(request.user,Recording,"add")
    data = request.POST.copy() if request.method == "POST" else None
    # Accept the existing offline test client's explicit pair of flags.
    if data is not None and "processing" not in data and data.get("demo_mode") == data.get("volunteer_matching") == "on":
        data["processing"] = "sface"
    form = RecordingForm(data, request.FILES if data is not None else None)
    if request.method=="POST" and form.is_valid():
        obj=form.save(commit=False)
        obj.status=Recording.Status.UPLOADED
        obj.save()
        messages.success(request,f"Recording #{obj.pk} uploaded. Queue it to begin processing.")
        return redirect("recordings") if allowed(request.user,Recording) else redirect("dashboard")
    return render(request,"premium/form.html",{"form":form,"heading":"Upload recording","description":"MP4 up to 50 MiB. Only upload recordings you are authorized to process.","back":"recordings","section":"recordings","upload":True})


@staff
@require_POST
def queue(request,pk):
    check(request.user,Recording,"change")
    if Recording.objects.filter(pk=pk, volunteer_matching=True).exists():
        try:
            check_roster()
        except ValidationError as error:
            messages.error(request, error.messages[0])
            return redirect("recordings")
    count=Recording.objects.filter(pk=pk,status__in=[Recording.Status.UPLOADED,Recording.Status.FAILED]).update(status=Recording.Status.PENDING,error_message="")
    messages.success(request,"Recording queued. Start the worker if it is not running.") if count else messages.warning(request,"Recording is not eligible for queuing.")
    return redirect("recordings")


@staff
@require_GET
def review(request):
    check(request.user,MatchSuggestion)
    check(request.user,Person)
    mode = request.GET.get("mode", "matches")
    decision = request.GET.get("decision", "pending")
    recording = request.GET.get("recording", "")
    filters = {
        "matches": {"recording__volunteer_matching": True},
        "simulation": {"recording__demo_mode": True, "recording__volunteer_matching": False},
        "real": {"recording__demo_mode": False},
        "demo": {"recording__demo_mode": True}, "all": {},
    }
    if mode not in filters or decision not in ("all", "pending", "confirmed", "rejected"):
        return HttpResponseBadRequest("Invalid filter")
    qs = MatchSuggestion.objects.filter(
        recording__status=Recording.Status.COMPLETE, **filters[mode]
    ).select_related("recording", "person", "reviewed_by").order_by("-recording_id", "pk")
    if recording:
        if not recording.isdecimal() or len(recording) > 18:
            return HttpResponseBadRequest("Invalid recording")
        qs = qs.filter(recording_id=int(recording))
    total = qs.count()
    pending = qs.filter(decision="pending").count()
    if decision != "all":
        qs = qs.filter(decision=decision)
    return render(request, "premium/review.html", {
        "suggestions":qs[:200], "people":Person.objects.order_by("employee_id"),
        "mode":mode, "decision":decision, "recording":recording,
        "total":total, "pending":pending, "reviewed":total-pending,
    })


@staff
@require_GET
def evidence(request,suggestion_id):
    check(request.user,MatchSuggestion)
    item=get_object_or_404(MatchSuggestion,pk=suggestion_id,recording__status=Recording.Status.COMPLETE)
    if request.GET.get("reference") == "1":
        check(request.user, ReferencePhoto)
        check(request.user, Person)
        if not (item.recording.volunteer_matching and item.person and item.person.volunteer_opt_in):
            raise Http404("No active reference")
        photo = item.person.reference_photos.order_by("pk").first()
        if not photo:
            raise Http404("No reference")
        try:
            response = FileResponse(photo.image.open("rb"), content_type="image/png" if photo.image.name.lower().endswith(".png") else "image/jpeg")
            response["X-Content-Type-Options"] = "nosniff"
            return response
        except FileNotFoundError:
            raise Http404("Reference unavailable")
    if not item.crop:
        raise Http404("Evidence not available")
    try:
        return FileResponse(item.crop.open("rb"),content_type="image/jpeg")
    except FileNotFoundError:
        raise Http404("Evidence not available")


@staff
@require_POST
def review_decision(request,suggestion_id):
    check(request.user,MatchSuggestion,"change")
    check(request.user,Person)
    # The existing view performs validation, atomic confirmation, and attendance creation.
    response = original_views.review_decision(request, suggestion_id)
    if response.status_code == 302 and "mode" in request.POST:
        params = {k:request.POST[k] for k in ("mode", "recording") if request.POST.get(k)}
        params["decision"] = request.POST.get("filter_decision", "pending")
        return redirect(reverse("review") + "?" + urlencode(params))
    return response


def records_for(request):
    mode=mode_for(request)
    model=report_model(request,mode)
    day=report_date(request)
    qs=model.objects.filter(local_date=day).select_related("person","source_suggestion__recording").order_by("first_seen")
    return mode,day,qs


@staff
@require_GET
def report(request):
    try:
        mode,day,records=records_for(request)
    except (ValueError,OverflowError):
        return HttpResponseBadRequest("Invalid date or dataset")
    return render(request,"premium/report.html",{"mode":mode,"day":day,"records":records,"data":snapshot(request,mode,day)})


def csv_safe(value):
    value=str(value)
    if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")):
        return "'"+value
    return value


@staff
@require_GET
def export_csv(request):
    try:
        mode,day,records=records_for(request)
    except (ValueError,OverflowError):
        return HttpResponseBadRequest("Invalid date or dataset")
    response=HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]=f'attachment; filename="{mode}_attendance_{day.isoformat()}.csv"'
    writer=csv.writer(response)
    writer.writerow(["Employee ID","Employee Name","Date","First Seen IST","Recording ID","Report Type"])
    for row in records:
        writer.writerow([csv_safe(row.person.employee_id),csv_safe(row.person.name),row.local_date,timezone.localtime(row.first_seen,timezone=IST).strftime("%H:%M:%S"),row.source_suggestion.recording_id,mode])
    return response
