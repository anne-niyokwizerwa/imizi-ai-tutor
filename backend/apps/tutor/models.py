"""Models for AI tutor conversations, structured pedagogical responses, and student feedback."""
from django.conf import settings
from django.db import models

from apps.curriculum.models import Chapter, Topic


class TutorSession(models.Model):
    """Represents a bilingual study conversation for a learner."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tutor_sessions",
    )
    chapter = models.ForeignKey(
        Chapter, on_delete=models.SET_NULL, null=True, blank=True, related_name="tutor_sessions"
    )
    topic = models.ForeignKey(
        Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="tutor_sessions"
    )
    language = models.CharField(max_length=5, default="en")
    title = models.CharField(max_length=200, default="S4 Mathematics Session")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.student.username}: {self.title} ({self.language})"


class TutorMessage(models.Model):
    """Stores student questions/attempts and structured curriculum-grounded tutor replies."""

    class SenderRole(models.TextChoices):
        STUDENT = "student", "Student"
        TUTOR = "tutor", "AI Tutor"

    class Mode(models.TextChoices):
        HINT = "hint", "Hint First"
        CHECK_MISTAKE = "check_mistake", "Check My Attempt"
        EXPLAIN = "explain", "Step-by-Step Explanation"
        PRACTICE = "practice", "Practice Question"

    session = models.ForeignKey(
        TutorSession, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.CharField(max_length=16, choices=SenderRole.choices)
    mode = models.CharField(max_length=20, choices=Mode.choices, default=Mode.HINT)
    content = models.TextField()
    student_attempt = models.TextField(blank=True, default="")
    structured_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self) -> str:
        return f"[{self.sender}] {self.content[:60]}"


class TutorFeedback(models.Model):
    """Allows students to flag unclear/incorrect answers for teachers to review."""

    class Rating(models.TextChoices):
        HELPFUL = "helpful", "Helpful"
        NEEDS_REVIEW = "needs_review", "Needs Teacher Review"
        INCORRECT = "incorrect", "Possible Error"

    message = models.ForeignKey(
        TutorMessage, on_delete=models.CASCADE, related_name="feedback_entries"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tutor_feedback"
    )
    rating = models.CharField(max_length=20, choices=Rating.choices)
    comment = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.rating} by {self.user.username} on msg #{self.message_id}"
