# from django.db import models

# Create your models here.

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.core.exceptions import ValidationError
from .validators import validate_video, validate_image

def private_storage():

    return FileSystemStorage(
        location=settings.PRIVATE_MEDIA_ROOT,
        base_url="/private-media-not-served/"
    )


class Person(models.Model):

    employee_id = models.CharField(
        max_length=20,
        unique=True
    )

    name = models.CharField(max_length=100)

    volunteer_opt_in = models.BooleanField(
        default=False,
        help_text="I have documented this volunteer's explicit consent for the local recognition demo."
    )

    def clean(self):
        super().clean()
        if not self.volunteer_opt_in:
            return
        others = Person.objects.filter(volunteer_opt_in=True).exclude(pk=self.pk)
        if others.count() >= 5:
            raise ValidationError({"volunteer_opt_in":
                "All five volunteer places are in use. You may still save a directory entry without opting in."})
        if self.pk and self.reference_photos.count() > 3:
            raise ValidationError("Resolve excess reference photos in Admin before opting in.")

    def __str__(self):
        return f"{self.employee_id} - {self.name}"


def check_roster():
    """Validate counts without reading private images. Worker rechecks at processing."""
    people = list(Person.objects.filter(volunteer_opt_in=True)
                  .annotate(photo_count=models.Count("reference_photos"))
                  .order_by("pk")[:6])
    if not 2 <= len(people) <= 5:
        raise ValidationError("SFace needs 2–5 opted-in volunteers. Check Employees.")
    if any(not 2 <= p.photo_count <= 3 for p in people):
        raise ValidationError("Check Employees. Each opted-in volunteer needs 2–3 reference photos.")


class ReferencePhoto(models.Model):

    def clean(self):
        super().clean()
        if self.person_id:
            others = ReferencePhoto.objects.filter(person_id=self.person_id).exclude(pk=self.pk)
            if others.count() >= 3:
                raise ValidationError("This employee already has three reference photos.")


    person = models.ForeignKey(
        Person,
        on_delete=models.CASCADE,
        related_name="reference_photos"
    )

    image = models.ImageField(
        storage=private_storage,
        upload_to="reference_photos/",
        validators=[validate_image],
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Reference photo of {self.person.name}"

from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_video_size(file):

    max_size = 50 * 1024 * 1024

    if file.size > max_size:
        raise ValidationError(
            "Video must be smaller than 50 MiB"
        )


class Recording(models.Model):

    class Status(models.TextChoices):

        UPLOADED = "uploaded", "Uploaded"
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETE = "complete", "Complete"
        FAILED = "failed", "Failed"

    video = models.FileField(
        storage=private_storage,
        upload_to="recordings/",
        validators=[
            FileExtensionValidator(["mp4"]),
            validate_video_size,
            validate_video,
        ]
    )

    start_time = models.DateTimeField(
        default=timezone.now
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED
    )

    error_message = models.TextField(blank=True)

    demo_mode = models.BooleanField(
        default=False,
        help_text="Keep results separate from official attendance."
    )

    volunteer_matching = models.BooleanField(
        default=False,
        help_text="Demo only: everyone in this clip has consented to this recognition demonstration."
    )

    def clean(self):
        super().clean()
        if self.volunteer_matching and not self.demo_mode:
            raise ValidationError("Volunteer matching requires demo mode.")
        if self.volunteer_matching and self._state.adding:
            check_roster()

    def __str__(self):
        return f"Recording {self.pk}"
    class Meta:
        indexes = [
            models.Index(
                fields=["status", "uploaded_at"],
                name="recording_status_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(volunteer_matching=False) | models.Q(demo_mode=True),
                name="volunteer_matching_demo_only",
            )
        ]

class MatchSuggestion(models.Model):

    class Decision(models.TextChoices):

        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        REJECTED = "rejected", "Rejected"

    recording = models.ForeignKey(
        Recording,
        on_delete=models.CASCADE,
        related_name="suggestions"
    )

    person = models.ForeignKey(
        Person,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    similarity_score = models.FloatField(
        null=True,
        blank=True
    )

    first_seen_offset = models.FloatField()

    crop = models.ImageField(
        storage=private_storage,
        upload_to="evidence/",
        blank=True
    )

    crop_offset = models.FloatField(
        null=True,
        blank=True
    )

    decision = models.CharField(
        max_length=20,
        choices=Decision.choices,
        default=Decision.PENDING
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):

        return (
            self.person.name
            if self.person
            else "Unknown"
        )
    class Meta:
        indexes = [
            models.Index(
                fields=["recording", "decision"],
                name="suggestion_review_idx",
            ),
        ]


class Attendance(models.Model):

    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT
    )

    local_date = models.DateField()

    first_seen = models.DateTimeField()

    source_suggestion = models.ForeignKey(
        MatchSuggestion,
        on_delete=models.PROTECT
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=["person", "local_date"],
                name="unique_daily_attendance"
            )
        ]
class DemoAttendance(models.Model):

    person = models.ForeignKey(
        Person,
        on_delete=models.PROTECT
    )

    local_date = models.DateField()

    first_seen = models.DateTimeField()

    source_suggestion = models.ForeignKey(
        MatchSuggestion,
        on_delete=models.PROTECT
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["person", "local_date"],
                name="unique_demo_daily_attendance"
            )
        ]

    def __str__(self):
        return f"{self.person} - {self.local_date}"