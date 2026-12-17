"""Opt-in, local volunteer-demo matching. No embeddings are persisted."""
from pathlib import Path

import cv2
import numpy as np
from django.conf import settings

from .models import Person

# Conservative illustrative starting values, not calibrated operating points.
DEFAULT_THRESHOLD = 0.50
DEFAULT_MARGIN = 0.08


def choose_candidate(feature, references, threshold=DEFAULT_THRESHOLD,
                     margin=DEFAULT_MARGIN):
    """Return (person ID, cosine score), or (None, None) if ambiguous."""
    vector = np.asarray(feature, dtype=np.float32).reshape(-1).copy()
    norm = np.linalg.norm(vector)
    if not np.isfinite(vector).all() or not np.isfinite(norm) or norm <= 0:
        return None, None
    vector /= norm
    ranked = []
    for person_id, features in references.items():
        scores = [float(np.dot(vector, ref)) for ref in features]
        if scores:
            ranked.append((max(scores), person_id))
    ranked.sort(reverse=True)
    if not ranked:
        return None, None
    score, person_id = ranked[0]
    if score < threshold:
        return None, None
    if len(ranked) > 1 and score - ranked[1][0] < margin:
        return None, None
    return person_id, max(-1.0, min(1.0, score))


class VolunteerMatcher:
    def __init__(self, detector):
        self.detector = detector
        self.recognizer = cv2.FaceRecognizerSF.create(
            str(Path(settings.BASE_DIR) / "model_weights" /
                "face_recognition_sface_2021dec.onnx"), ""
        )
        self.threshold = float(getattr(settings, "VOLUNTEER_MATCH_THRESHOLD",
                                       DEFAULT_THRESHOLD))
        self.margin = float(getattr(settings, "VOLUNTEER_MATCH_MARGIN",
                                    DEFAULT_MARGIN))
        if not 0 < self.threshold <= 1 or not 0 < self.margin <= 2:
            raise ValueError("Invalid volunteer matching settings.")
        self.references = {}
        people = list(Person.objects.filter(volunteer_opt_in=True)
                      .prefetch_related("reference_photos").order_by("pk")[:6])
        if not 2 <= len(people) <= 5:
            raise ValueError("The local demo requires 2–5 opted-in volunteers.")
        for person in people:
            photos = list(person.reference_photos.all()[:4])
            if not 2 <= len(photos) <= 3:
                raise ValueError("Each opted-in volunteer needs 2–3 reference photos.")
            features = []
            for photo in photos:
                with photo.image.open("rb") as handle:
                    raw = handle.read(10 * 1024 * 1024 + 1)
                if len(raw) > 10 * 1024 * 1024:
                    raise ValueError("Reference photo is too large.")
                image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8),
                                     cv2.IMREAD_COLOR)
                if image is None or image.size == 0:
                    raise ValueError("Unreadable reference photo.")
                h, w = image.shape[:2]
                self.detector.setInputSize((w, h))
                _, faces = self.detector.detect(image)
                if faces is None or len(faces) != 1:
                    raise ValueError("Each reference photo must have exactly one detected face.")
                features.append(self.feature(image, faces[0]))
            self.references[person.pk] = features

    def feature(self, image, face):
        aligned = self.recognizer.alignCrop(image, face)
        feature = np.asarray(self.recognizer.feature(aligned),
                             dtype=np.float32).reshape(-1).copy()
        norm = np.linalg.norm(feature)
        if not np.isfinite(feature).all() or not np.isfinite(norm) or norm <= 0:
            raise ValueError("Invalid face embedding.")
        return feature / norm

    def match(self, image, face):
        return choose_candidate(self.feature(image, face), self.references,
                                self.threshold, self.margin)
