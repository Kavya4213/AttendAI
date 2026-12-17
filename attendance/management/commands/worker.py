
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from attendance.models import Recording
from attendance.services import run_recording


class Command(BaseCommand):

    help = "Process queued recordings automatically"

    def handle(self, *args, **options):

        self.stdout.write("Worker started")

        try:

            while True:

                close_old_connections()

                recording = Recording.objects.filter(
                    status=Recording.Status.PENDING
                ).order_by("id").first()

                if recording is None:

                    time.sleep(2)
                    continue

                try:

                    self.stdout.write(
                        f"Processing recording {recording.id}"
                    )

                    run_recording(recording.id)

                except Exception as error:

                    self.stderr.write(str(error))

        except KeyboardInterrupt:

            self.stdout.write("Worker stopped")
