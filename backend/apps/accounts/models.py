"""User and role models with minimal personal data collection for minors."""
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class CustomUserManager(UserManager):
    """Manager ensuring superusers receive the admin role automatically."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        return super().create_superuser(username, email=email, password=password, **extra_fields)


class User(AbstractUser):
    """Platform user supporting student, teacher, and administrator roles."""

    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"
        ADMIN = "admin", "Administrator"

    class Language(models.TextChoices):
        ENGLISH = "en", "English"
        KINYARWANDA = "rw", "Kinyarwanda"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        db_index=True,
    )
    display_name = models.CharField(
        max_length=80,
        blank=True,
        help_text="Preferred display name or nickname (avoids requiring full legal details).",
    )
    preferred_language = models.CharField(
        max_length=5,
        choices=Language.choices,
        default=Language.ENGLISH,
    )
    grade_level = models.CharField(
        max_length=20,
        default="S4",
        blank=True,
    )

    # Keep email optional to minimize personal data collected from secondary school students.
    email = models.EmailField(blank=True, default="")

    objects = CustomUserManager()

    REQUIRED_FIELDS = []

    def save(self, *args, **kwargs):
        if not self.display_name:
            self.display_name = self.username
        super().save(*args, **kwargs)

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_teacher_or_admin(self) -> bool:
        return self.role in (self.Role.TEACHER, self.Role.ADMIN) or self.is_superuser

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"
