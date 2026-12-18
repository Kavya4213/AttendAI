
from django.contrib import admin
from .models import DemoAttendance
from .models import (
    Person,
    ReferencePhoto,
    Recording,
    MatchSuggestion,
    Attendance
)


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):

    list_display = ("employee_id", "name", "volunteer_opt_in")

    search_fields = ("employee_id", "name")


admin.site.register(ReferencePhoto)


@admin.register(Recording)
class RecordingAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "video",
        "start_time",
        "status",
        "demo_mode",
        "volunteer_matching"
    )

    list_filter = ("status", "demo_mode")

    readonly_fields = (
        "status",
        "error_message",
        "uploaded_at"
    )

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj:
            return fields + ("video", "start_time", "demo_mode", "volunteer_matching")
        return fields

    actions = ["queue_recordings"]

    @admin.action(description="Queue selected recordings", permissions=["change"])
    def queue_recordings(self, request, queryset):

        count = queryset.filter(
            status__in=[
                Recording.Status.UPLOADED,
                Recording.Status.FAILED
            ]
        ).update(
            status=Recording.Status.PENDING,
            error_message=""
        )

        self.message_user(
            request,
            f"{count} recordings queued"
        )


class ReadOnlyAdmin(admin.ModelAdmin):

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MatchSuggestion)
class SuggestionAdmin(ReadOnlyAdmin):

    list_display = (
        "id",
        "recording",
        "person",
        "first_seen_offset",
        "decision"
    )

    list_filter = ("decision",)


@admin.register(Attendance)
class AttendanceAdmin(ReadOnlyAdmin):

    list_display = (
        "person",
        "local_date",
        "first_seen"
    )
@admin.register(DemoAttendance)
class DemoAttendanceAdmin(ReadOnlyAdmin):

    list_display = (
        "person",
        "local_date",
        "first_seen",
        "source_suggestion"
    )

    list_filter = ("local_date",)

    search_fields = (
        "person__employee_id",
        "person__name"
    )

admin.site.site_header = "AttendAI Administration"

admin.site.site_title = "AttendAI Admin"

admin.site.index_title = "Attendance Management Console"
admin.site.site_url = "/"