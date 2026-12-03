"""Models tracking student topic progress and study activity."""
from django.conf import settings
from django.db import models

from apps.curriculum.models import Chapter, Topic


class TopicProgress(models.Model):
    """Records when a student studies or completes a curriculum topic."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="topic_progress",
    )
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name="student_progress",
    )
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="student_progress",
    )
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_accessed_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        unique_together = ("student", "topic")
        ordering = ["-last_accessed_at"]

    def __str__(self) -> str:
        state = "completed" if self.completed else "in_progress"
        return f"{self.student.username} - {self.topic.code} ({state})"
