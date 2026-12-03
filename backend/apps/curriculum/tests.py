"""Tests for curriculum PDF upload, extraction, OCR fallback, chapters, and search."""
import shutil
import tempfile
from unittest.mock import patch

import pymupdf
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.curriculum.models import CurriculumDocument, DocumentPage


def _build_test_pdf(pages_text: list[str]) -> bytes:
    """Create a real multi-page PDF byte payload in memory using PyMuPDF."""
    pdf = pymupdf.open()
    for text in pages_text:
        page = pdf.new_page()
        if text:
            page.insert_text((72, 72), text, fontsize=11)
    data = pdf.tobytes()
    pdf.close()
    return data


class CurriculumPipelineTests(APITestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.temp_media)
        self.media_override.enable()

        self.student = User.objects.create_user(
            username="student_c",
            password="StrongPassword123!",
            role=User.Role.STUDENT,
        )
        self.teacher = User.objects.create_user(
            username="teacher_c",
            password="StrongPassword123!",
            role=User.Role.TEACHER,
        )
        self.admin = User.objects.create_user(
            username="admin_c",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

    def tearDown(self):
        self.media_override.disable()
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_reject_non_pdf_upload_and_student_forbidden(self):
        url = reverse("curriculum-doc-list")
        bad_file = SimpleUploadedFile("notes.txt", b"not a pdf", content_type="text/plain")

        self.client.force_authenticate(user=self.student)
        self.assertEqual(
            self.client.post(url, {"title": "Bad", "file": bad_file}, format="multipart").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.client.force_authenticate(user=self.admin)
        bad_file2 = SimpleUploadedFile("fake.pdf", b"not-pdf-header", content_type="application/pdf")
        resp = self.client.post(
            url,
            {"title": "Fake PDF", "source_type": "reb_textbook", "file": bad_file2},
            format="multipart",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_and_process_reb_pdf_with_ocr_fallback_handling(self):
        # Create a 10-page PDF where page 9 corresponds to Unit 1 (book p. 1)
        # and page 10 is blank (simulating a scanned page needing OCR).
        pages = [
            f"Front matter introduction page {i} for Senior 4 Core Mathematics Rwanda."
            for i in range(1, 9)
        ]
        pages.append(
            "Unit 1 Fundamentals of trigonometry.\n"
            "1.1 Angles and Their Measurements.\n"
            "One radian is the measure of a central angle subtending an arc equal to the radius."
        )
        pages.append("")  # Empty page triggers OCR fallback path

        pdf_bytes = _build_test_pdf(pages)
        uploaded = SimpleUploadedFile(
            "Math_S4_SB_test.pdf", pdf_bytes, content_type="application/pdf"
        )

        self.client.force_authenticate(user=self.admin)
        upload_resp = self.client.post(
            reverse("curriculum-doc-list"),
            {
                "title": "REB Senior 4 Mathematics Student's Book",
                "subject": "Senior 4 Core Mathematics",
                "source_type": "reb_textbook",
                "file": uploaded,
            },
            format="multipart",
        )
        self.assertEqual(upload_resp.status_code, status.HTTP_201_CREATED)
        doc_id = upload_resp.data["id"]

        # Simulate tesseract missing cleanly: empty page should mark needs_ocr without crashing
        with patch("apps.curriculum.services.extractor._configure_tesseract", return_value=None):
            proc_resp = self.client.post(
                reverse("curriculum-doc-process", args=[doc_id]),
                {},
                format="json",
            )
        self.assertEqual(proc_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(proc_resp.data["summary"]["page_count"], 10)
        self.assertEqual(proc_resp.data["summary"]["needs_ocr_pages_count"], 1)

        doc = CurriculumDocument.objects.get(pk=doc_id)
        self.assertEqual(doc.status, CurriculumDocument.Status.PROCESSED)

        page_9 = DocumentPage.objects.get(document=doc, pdf_page_number=9)
        self.assertEqual(page_9.book_page_label, "1")
        self.assertIsNotNone(page_9.chapter)
        self.assertEqual(page_9.chapter.number, 1)

        page_10 = DocumentPage.objects.get(document=doc, pdf_page_number=10)
        self.assertEqual(page_10.extraction_method, DocumentPage.ExtractionMethod.NEEDS_OCR)

        # Student can read chapters and search extracted content
        self.client.force_authenticate(user=self.student)
        chapters_resp = self.client.get(reverse("curriculum-chapter-list"))
        self.assertEqual(chapters_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(chapters_resp.data["count"], 10)

        search_resp = self.client.get(reverse("curriculum-search") + "?q=radian")
        self.assertEqual(search_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(search_resp.data["count"], 1)
        self.assertEqual(search_resp.data["results"][0]["metadata"]["book_page"], "1")

