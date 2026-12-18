"""Checks for the employee directory, upload choices and read-only proposals."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import DemoAttendance, MatchSuggestion, Person, Recording, ReferencePhoto
from .premium.views import RecordingForm


class ReviewLimitsTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser(username="tester")
        self.client.force_login(user, backend="django.contrib.auth.backends.ModelBackend")

    def roster(self, size=2, photos=2):
        people = []
        for i in range(size):
            p = Person.objects.create(employee_id=f"E{i}", name=f"Alias {i}", volunteer_opt_in=True)
            for j in range(photos):
                ReferencePhoto.objects.create(person=p, image=f"fake/{i}-{j}.jpg")
            people.append(p)
        return people

    def upload(self, mode, consent=False):
        data = {"processing":mode, "start_time":"2026-12-18T09:00"}
        if consent:
            data["volunteer_matching"] = "on"
        return RecordingForm(data, {"video":SimpleUploadedFile("clip.mp4", b"0000ftypisom")})

    def test_directory_allows_extra_staff_but_blocks_sixth_opt_in(self):
        self.roster(5)
        url = reverse("employee_add")
        data = {"name":"Extra", "employee_id":"E5"}
        resp = self.client.post(url, {**data, "volunteer_opt_in":"on"})
        self.assertContains(resp, "All five volunteer places")
        self.assertEqual(Person.objects.count(), 5)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(Person.objects.count(), 6)
        self.assertEqual(Person.objects.filter(volunteer_opt_in=True).count(), 5)

    def test_fourth_photo_blocked_in_form_and_model(self):
        import io
        from PIL import Image
        p = self.roster(2,3)[0]
        buf = io.BytesIO()
        Image.new("RGB", (40,40)).save(buf, "PNG")
        resp = self.client.post(reverse("reference_add", args=[p.pk]),
                                {"image":SimpleUploadedFile("four.png",buf.getvalue())})
        self.assertContains(resp, "already has three reference photos")
        self.assertEqual(p.reference_photos.count(), 3)
        with self.assertRaises(ValidationError):
            ReferencePhoto(person=p, image="fake/four.jpg").clean()
        p.reference_photos.first().clean()

    def test_new_upload_requires_explicit_choice_and_consent(self):
        self.roster()
        self.assertFalse(self.upload("").is_valid())
        self.assertFalse(self.upload("sface").is_valid())
        self.assertFalse(self.upload("real",True).is_valid())
        self.assertFalse(self.upload("simulation",True).is_valid())
        for mode, demo, matching in [("sface",True,True), ("real",False,False), ("simulation",True,False)]:
            form = self.upload(mode,matching)
            self.assertTrue(form.is_valid(),form.errors)
            r = form.save(commit=False)
            self.assertEqual((r.demo_mode,r.volunteer_matching),(demo,matching))

    def test_incomplete_roster_blocks_before_processing(self):
        self.assertFalse(self.upload("sface",True).is_valid())
        self.roster(2,1)
        self.assertFalse(self.upload("sface",True).is_valid())
        rec = Recording.objects.create(video="fake.mp4",demo_mode=True,volunteer_matching=True)
        self.client.post(reverse("recording_queue",args=[rec.pk]))
        rec.refresh_from_db()
        self.assertEqual(rec.status,"uploaded")

    def test_filters_and_accept_without_sending_employee_id(self):
        person = self.roster()[0]
        for demo,matching in [(True,False),(False,False),(True,True)]:
            rec = Recording.objects.create(video="fake.mp4",status="complete",
                                           demo_mode=demo,volunteer_matching=matching)
            item = MatchSuggestion.objects.create(recording=rec,person=person,
                        first_seen_offset=1,similarity_score=.85,crop="fake/a.jpg")
        response = self.client.get(reverse("review"))
        self.assertContains(response,'class="review-card"',count=1)
        self.assertContains(response,"First reference")
        self.assertNotContains(response,'name="person_id"')
        response = self.client.get(reverse("review"), {"mode":"real"})
        self.assertContains(response,'select name="person_id"')
        response = self.client.get(reverse("review"), {"mode":"simulation"})
        self.assertNotContains(response,'name="person_id"')
        response = self.client.post(reverse("review_decision",args=[item.pk]),
                        {"decision":"confirmed","mode":"matches","recording":str(rec.pk)})
        self.assertEqual(response.status_code,302)
        self.assertIn("recording="+str(rec.pk),response.url)
        self.assertEqual(DemoAttendance.objects.get().person,person)
