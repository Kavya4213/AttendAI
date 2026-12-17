from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import Group, Permission
from django.db import transaction


ROLE_PERMISSIONS = {

    "HR Manager": [
        "view_person",
        "add_person",
        "change_person",

        "view_referencephoto",
        "add_referencephoto",

        "view_recording",
        "add_recording",
        "change_recording",

        "view_matchsuggestion",
        "change_matchsuggestion",

        "view_attendance",
        "view_demoattendance",
    ],

    "Reviewer": [
        "view_person",
        "view_recording",
        "view_matchsuggestion",
        "change_matchsuggestion",
    ],

    "Report Viewer": [
        "view_attendance",
        "view_demoattendance",
    ],
}


class Command(BaseCommand):

    help = "Create AttendAI roles and assign permissions"

    @transaction.atomic
    def handle(self, *args, **options):

        for role, codenames in ROLE_PERMISSIONS.items():

            permissions = Permission.objects.filter(
                content_type__app_label="attendance",
                codename__in=codenames
            )

            found = set(
                permissions.values_list("codename", flat=True)
            )

            missing = set(codenames) - found

            if missing:
                raise CommandError(
                    f"Missing permissions for {role}: "
                    f"{', '.join(sorted(missing))}"
                )

            group, created = Group.objects.get_or_create(
                name=role
            )

            group.permissions.set(permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"{role}: {permissions.count()} permissions assigned"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "AttendAI roles configured successfully."
            )
        )