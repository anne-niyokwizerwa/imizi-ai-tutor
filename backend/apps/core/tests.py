"""Tests for core health check and admin activity log endpoints."""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.core.models import log_activity


class CoreAPITests(APITestCase):
    def test_health_check_is_public(self):
        response = self.client.get(reverse("api-health"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ok")
        self.assertTrue(response.data["database"]["connected"])
        self.assertIn("en", response.data["supported_languages"])
        self.assertIn("rw", response.data["supported_languages"])

    def test_activity_log_requires_admin(self):
        student = User.objects.create_user(
            username="student_a",
            password="StrongPassword123!",
            role=User.Role.STUDENT,
        )
        teacher = User.objects.create_user(
            username="teacher_a",
            password="StrongPassword123!",
            role=User.Role.TEACHER,
        )
        admin = User.objects.create_user(
            username="admin_a",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )
        log_activity(actor=student, action="test_event")

        # Unauthenticated -> 401
        self.assertEqual(
            self.client.get(reverse("api-activity-list")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        # Student -> 403
        self.client.force_authenticate(user=student)
        self.assertEqual(
            self.client.get(reverse("api-activity-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Teacher -> 403
        self.client.force_authenticate(user=teacher)
        self.assertEqual(
            self.client.get(reverse("api-activity-list")).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Admin -> 200
        self.client.force_authenticate(user=admin)
        resp = self.client.get(reverse("api-activity-list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(resp.data["count"], 1)
