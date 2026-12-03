"""Tests for authentication, minimal-PII registration, and role-based access control."""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User


class AccountsRBACTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="keza_s4",
            display_name="Keza",
            password="StrongPassword123!",
            role=User.Role.STUDENT,
            preferred_language=User.Language.KINYARWANDA,
        )
        self.teacher = User.objects.create_user(
            username="mwalimu_g",
            display_name="Teacher G.",
            password="StrongPassword123!",
            role=User.Role.TEACHER,
        )
        self.admin = User.objects.create_user(
            username="director_admin",
            display_name="School Admin",
            password="StrongPassword123!",
            role=User.Role.ADMIN,
        )

    def test_student_registration_minimal_pii_and_forced_student_role(self):
        payload = {
            "username": "mugisha_s4",
            "display_name": "Mugisha",
            "preferred_language": "rw",
            "password": "SafeMathPassword2026!",
            "password_confirm": "SafeMathPassword2026!",
            "role": "admin",  # Attempted privilege escalation must be ignored
        }
        response = self.client.post(reverse("auth-register"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"]["role"], User.Role.STUDENT)
        self.assertEqual(response.data["user"]["preferred_language"], "rw")
        self.assertIn("access", response.data)
        self.assertNotIn("email", response.data["user"])

        created = User.objects.get(username="mugisha_s4")
        self.assertEqual(created.role, User.Role.STUDENT)
        self.assertEqual(created.email, "")

    def test_login_with_portal_role_mismatch_rejected(self):
        response = self.client.post(
            reverse("auth-login"),
            {
                "username": "keza_s4",
                "password": "StrongPassword123!",
                "portal_role": "admin",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_success_and_language_update_persists(self):
        login_resp = self.client.post(
            reverse("auth-login"),
            {
                "username": "keza_s4",
                "password": "StrongPassword123!",
                "portal_role": "student",
            },
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        token = login_resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        patch_resp = self.client.patch(
            reverse("auth-me"),
            {"preferred_language": "en", "role": "admin"},  # role change must be ignored
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["preferred_language"], "en")
        self.assertEqual(patch_resp.data["role"], User.Role.STUDENT)

    def test_classroom_overview_permissions(self):
        url = reverse("classroom-overview")
        # Student denied
        self.client.force_authenticate(user=self.student)
        self.assertEqual(self.client.get(url).status_code, status.HTTP_403_FORBIDDEN)

        # Teacher allowed
        self.client.force_authenticate(user=self.teacher)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_active_students"], 1)

    def test_admin_user_management_rbac_and_self_protection(self):
        list_url = reverse("admin-user-list")
        # Teacher denied admin user management
        self.client.force_authenticate(user=self.teacher)
        self.assertEqual(self.client.get(list_url).status_code, status.HTTP_403_FORBIDDEN)

        # Admin can create teacher and deactivate another user
        self.client.force_authenticate(user=self.admin)
        create_resp = self.client.post(
            list_url,
            {
                "username": "teacher_new",
                "display_name": "New Teacher",
                "role": "teacher",
                "password": "TeacherPassWord99!",
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_resp.data["role"], User.Role.TEACHER)

        # Admin cannot deactivate themselves
        self_detail = reverse("admin-user-detail", args=[self.admin.pk])
        self.assertEqual(
            self.client.delete(self_detail).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.patch(self_detail, {"role": "student"}, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
