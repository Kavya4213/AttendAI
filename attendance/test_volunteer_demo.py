from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import numpy as np
from django.contrib.auth import get_user_model
from django.core.files.storage import FileSystemStorage
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Attendance, DemoAttendance, MatchSuggestion, Person, Recording
from .volunteer_matching import choose_candidate
from .services import run_recording


class CandidateTests(SimpleTestCase):
    def test_clear_candidate(self):
        self.assertEqual(
            choose_candidate([1, 0], {1: [np.array([1, 0])],
                                      2: [np.array([0, 1])]}),
            (1, 1.0),
        )

    def test_below_threshold_or_ambiguous_is_unknown(self):
        self.assertEqual(choose_candidate([1, 0], {1: [np.array([0, 1])]}),
                         (None, None))
        self.assertEqual(choose_candidate([1, 0], {1: [np.array([1, 0])],
                                                   2: [np.array([1, 0])]}),
                         (None, None))

    def test_empty_and_invalid_features_are_unknown(self):
        self.assertEqual(choose_candidate([0, 0], {}), (None, None))
        self.assertEqual(choose_candidate([float("nan"), 0], {}), (None, None))


class VolunteerWorkflowTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser(username="demo-reviewer",
                                                          password="TestingOnly123!")
        self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")
        self.person = Person.objects.create(employee_id="V1", name="Test volunteer",
                                            volunteer_opt_in=True)
        self.other = Person.objects.create(employee_id="V2", name="Other volunteer",
                                           volunteer_opt_in=True)

    def recording(self, **kwargs):
        defaults = dict(video="recordings/unit-test.mp4",
                        status=Recording.Status.COMPLETE,
                        demo_mode=True, volunteer_matching=True)
        defaults.update(kwargs)
        return Recording.objects.create(**defaults)

    def confirm(self, suggestion, person):
        return self.client.post(reverse("review_decision", args=[suggestion.pk]),
                                {"decision": "confirmed", "person_id": person.pk})

    def test_unknown_cannot_be_confirmed(self):
        suggestion = MatchSuggestion.objects.create(recording=self.recording(),
                                                     first_seen_offset=0)
        self.assertEqual(self.confirm(suggestion, self.person).status_code, 400)
        self.assertFalse(DemoAttendance.objects.exists())

    def test_known_is_demo_only_and_cannot_be_reassigned(self):
        suggestion = MatchSuggestion.objects.create(recording=self.recording(),
                                                     person=self.person,
                                                     similarity_score=.8,
                                                     first_seen_offset=1)
        self.assertEqual(self.confirm(suggestion, self.other).status_code, 400)
        self.assertEqual(self.confirm(suggestion, self.person).status_code, 302)
        self.assertEqual(DemoAttendance.objects.count(), 1)
        self.assertFalse(Attendance.objects.exists())

    def test_revoked_volunteer_cannot_be_confirmed(self):
        suggestion = MatchSuggestion.objects.create(recording=self.recording(),
                                                     person=self.person,
                                                     first_seen_offset=0)
        self.person.volunteer_opt_in = False
        self.person.save()
        self.assertEqual(self.confirm(suggestion, self.person).status_code, 400)

    def test_volunteer_demo_groups_known_sightings_and_saves_unknown(self):
        recording = self.recording(status=Recording.Status.PENDING)
        image = np.zeros((40, 40, 3), dtype=np.uint8)
        face = np.array([[0, 0, 20, 20]], dtype=np.float32)
        capture = MagicMock()
        capture.isOpened.return_value = True
        capture.get.return_value = 1
        capture.read.side_effect = [(True, image)] * 3 + [(False, None)]
        detector = MagicMock()
        detector.detect.return_value = (1, face)
        matcher = MagicMock()
        matcher.match.side_effect = [(self.person.pk, .85), (self.person.pk, .82),
                                     (None, None)]
        with TemporaryDirectory() as directory:
            storage = FileSystemStorage(location=directory)
            with patch.object(MatchSuggestion._meta.get_field("crop"), "storage", storage), \
                 patch("attendance.services.cv2.VideoCapture", return_value=capture), \
                 patch("attendance.services.cv2.FaceDetectorYN.create", return_value=detector), \
                 patch("attendance.services.VolunteerMatcher", return_value=matcher):
                self.assertTrue(run_recording(recording.pk))
                self.assertFalse(run_recording(recording.pk))
                known = recording.suggestions.get(person=self.person)
                self.assertEqual(known.first_seen_offset, 0)
                self.assertEqual(known.similarity_score, .85)
                self.assertTrue(storage.exists(known.crop.name))
                self.assertEqual(recording.suggestions.filter(person=None).count(), 1)
                self.assertFalse(DemoAttendance.objects.exists())
                self.assertFalse(Attendance.objects.exists())

    def test_real_recording_cannot_enable_volunteer_matching(self):
        from django.core.exceptions import ValidationError
        recording = Recording(demo_mode=False, volunteer_matching=True)
        with self.assertRaises(ValidationError):
            recording.clean()

    def test_review_template_renders_known_and_unknown(self):
        recording = self.recording()
        MatchSuggestion.objects.create(recording=recording,
                                       person=self.person,
                                       similarity_score=.85,
                                       first_seen_offset=0)
        MatchSuggestion.objects.create(recording=recording,
                                       first_seen_offset=2)
        response = self.client.get(reverse("review"))
        self.assertContains(response, "Volunteer demo")
        self.assertContains(response, "Unknown or consent withdrawn")
        self.assertContains(response, 'name="decision" value="confirmed"', count=1)
