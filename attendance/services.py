
import logging
import math
from pathlib import Path
from uuid import uuid4

import cv2

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from .models import Recording, Person, MatchSuggestion
from .volunteer_matching import VolunteerMatcher


logger = logging.getLogger(__name__)


def run_recording(recording_id):

    claimed = Recording.objects.filter(
        pk=recording_id,
        status=Recording.Status.PENDING
    ).update(
        status=Recording.Status.PROCESSING,
        error_message=""
    )

    if claimed == 0:
        return False

    recording = Recording.objects.get(
        pk=recording_id
    )

    results = []
    saved_files = []
    capture = None
    matcher = None
    matched_ids = set()
    detect = not recording.demo_mode or recording.volunteer_matching

    try:

        capture = cv2.VideoCapture(
            recording.video.path
        )

        if not capture.isOpened():
            raise RuntimeError("Cannot open video")

        fps = capture.get(cv2.CAP_PROP_FPS)

        if not math.isfinite(fps) or fps <= 0:
            raise RuntimeError("Invalid FPS")

        if recording.volunteer_matching and not recording.demo_mode:
            raise ValueError("Volunteer matching requires demo mode.")

        if detect:

            model = (
                Path(settings.BASE_DIR)
                / "model_weights"
                / "face_detection_yunet_2023mar.onnx"
            )

            detector = cv2.FaceDetectorYN.create(
                str(model), "", (320, 320)
            )
            if recording.volunteer_matching:
                matcher = VolunteerMatcher(detector)

        index = 0

        while True:

            success, frame = capture.read()

            if not success:
                break

            if recording.volunteer_matching and index / fps >= 120:
                raise ValueError("Volunteer demo clips must be at most two minutes.")

            if (
                detect
                and index % max(1, round(fps)) == 0
            ):

                height, width = frame.shape[:2]

                detector.setInputSize(
                    (width, height)
                )

                _, faces = detector.detect(frame)

                if faces is not None:

                    for face in faces:

                        x, y, w, h = map(
                            int, face[:4]
                        )

                        x1, y1 = max(0, x), max(0, y)

                        x2 = min(width, x + w)
                        y2 = min(height, y + h)

                        if x2 <= x1 or y2 <= y1:
                            continue

                        person_id, score = (None, None)
                        if matcher:
                            person_id, score = matcher.match(frame, face)
                            if person_id is not None and person_id in matched_ids:
                                continue

                        crop = frame[y1:y2, x1:x2]

                        ok, encoded = cv2.imencode(
                            ".jpg", crop
                        )

                        if not ok:
                            continue

                        suggestion = MatchSuggestion(
                            recording=recording,
                            person_id=person_id,
                            similarity_score=score,
                            first_seen_offset=index / fps,
                            crop_offset=index / fps
                        )

                        suggestion.crop.save(
                            f"{uuid4().hex}.jpg",
                            ContentFile(encoded.tobytes()),
                            save=False
                        )

                        saved_files.append((
                            suggestion.crop.storage,
                            suggestion.crop.name
                        ))

                        results.append(suggestion)
                        if person_id is not None:
                            matched_ids.add(person_id)

            index += 1

        if index == 0:
            raise RuntimeError("No frames decoded")

        if recording.demo_mode and not recording.volunteer_matching:

            for person in Person.objects.order_by("pk")[:3]:

                results.append(
                    MatchSuggestion(
                        recording=recording,
                        person=person,
                        first_seen_offset=0.0
                    )
                )

            results.append(
                MatchSuggestion(
                    recording=recording,
                    person=None,
                    first_seen_offset=0.0
                )
            )

        with transaction.atomic():

            MatchSuggestion.objects.bulk_create(
                results
            )

            recording.status = Recording.Status.COMPLETE

            recording.save(
                update_fields=["status"]
            )

        logger.info(
            "Recording %s completed",
            recording_id
        )

        return True

    except Exception as error:

        logger.exception("Recording failed")

        for storage, name in saved_files:
            try:
                storage.delete(name)
            except OSError:
                logger.exception("Crop cleanup failed")

        Recording.objects.filter(
            pk=recording_id
        ).update(
            status=Recording.Status.FAILED,
            error_message=str(error)
        )

        raise

    finally:

        if capture is not None:
            capture.release()
