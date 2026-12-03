"""Tests for chapter study packs, parsed textbook examples/exercises, and progress tracking."""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.curriculum.models import Chapter, CurriculumDocument, DocumentPage, Topic


class LearningProgressTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="learner_s4",
            password="StrongPassword123!",
            role=User.Role.STUDENT,
        )
        self.teacher = User.objects.create_user(
            username="teacher_l",
            password="StrongPassword123!",
            role=User.Role.TEACHER,
        )
        self.doc = CurriculumDocument.objects.create(
            title="REB Mathematics Senior 4 Student's Book",
            original_filename="Math_S4_SB.pdf",
            file=SimpleUploadedFile("Math_S4_SB.pdf", b"%PDF-1.4 test"),
            status=CurriculumDocument.Status.PROCESSED,
        )
        self.ch1 = Chapter.objects.create(
            number=1,
            reb_unit_number=1,
            title="Fundamentals of Trigonometry",
            slug="fundamentals-of-trigonometry",
            document=self.doc,
            book_page_start=1,
            book_page_end=27,
        )
        self.topic1 = Topic.objects.create(
            chapter=self.ch1,
            code="1.1",
            title="Angles and Their Measurements",
            order=1,
            book_page_start=1,
            book_page_end=6,
        )
        self.topic2 = Topic.objects.create(
            chapter=self.ch1,
            code="1.2",
            title="Trigonometric Ratios",
            order=2,
            book_page_start=6,
            book_page_end=13,
        )
        DocumentPage.objects.create(
            document=self.doc,
            pdf_page_number=11,
            book_page_label="3",
            chapter=self.ch1,
            topic=self.topic1,
            cleaned_text=(
                "Definition: One radian is the angle subtended by an arc equal to the radius.\n\n"
                "Example 1.1\nConvert 60 degrees into radians using 180 degrees = pi radians.\n\n"
                "Exercise 1.1\n1. Convert 45 degrees and 90 degrees into radians."
            ),
            tables_markdown="| Degrees | Radians |\n| --- | --- |\n| 180 | pi |",
            char_count=200,
        )

    def test_study_pack_extracts_verified_sections_and_tracks_progress(self):
        self.client.force_authenticate(user=self.student)

        study_resp = self.client.get(
            reverse("learning-chapter-study", args=[self.ch1.id])
        )
        self.assertEqual(study_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(study_resp.data["examples"]), 1)
        self.assertEqual(len(study_resp.data["exercises"]), 1)
        self.assertEqual(len(study_resp.data["key_notes"]), 1)
        self.assertEqual(len(study_resp.data["tables"]), 1)
        self.assertEqual(study_resp.data["examples"][0]["book_page"], "3")

        # Mark topic 1 completed
        prog_resp = self.client.post(
            reverse("learning-topic-progress", args=[self.topic1.id]),
            {"completed": True},
            format="json",
        )
        self.assertEqual(prog_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(prog_resp.data["completed"])

        # Dashboard reflects 50% completion (1 of 2 topics) and continues to topic 2
        dash_resp = self.client.get(reverse("learning-dashboard"))
        self.assertEqual(dash_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_resp.data["completed_topics_count"], 1)
        self.assertEqual(dash_resp.data["overall_percentage"], 50)
        self.assertEqual(dash_resp.data["continue_learning"]["topic_id"], self.topic2.id)

        # Teacher can view progress; student cannot
        self.assertEqual(
            self.client.get(reverse("learning-teacher-progress")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.client.force_authenticate(user=self.teacher)
        t_resp = self.client.get(reverse("learning-teacher-progress"))
        self.assertEqual(t_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(t_resp.data["students"][0]["completed_topics"], 1)
