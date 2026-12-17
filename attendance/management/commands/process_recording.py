from django.core.management.base import (
    BaseCommand, CommandError
)

from attendance.services import run_recording


class Command(BaseCommand):

    help = "Process a pending recording"

    def add_arguments(self, parser):

        parser.add_argument(
            "recording_id",
            type=int
        )

    def handle(self, *args, **options):

        recording_id = options["recording_id"]

        try:
            processed = run_recording(recording_id)

        except Exception as error:
            raise CommandError(str(error))

        if not processed:
            raise CommandError(
                "Recording is not pending"
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Processing complete"
            )
        )