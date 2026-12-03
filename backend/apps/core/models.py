"""Core models including audit/activity logging for administrators."""
from django.conf import settings
from django.db import models


class SystemActivityLog(models.Model):
    """Records high-level system events without storing sensitive student content."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=80, blank=True, default="")
    target_id = models.CharField(max_length=80, blank=True, default="")
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        actor_name = self.actor.username if self.actor else "system"
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {actor_name}: {self.action}"


def log_activity(
    actor,
    action: str,
    target_type: str = "",
    target_id: str = "",
    details: dict | None = None,
) -> SystemActivityLog:
    """Create a system activity log entry safely."""
    return SystemActivityLog.objects.create(
        actor=actor if (actor and getattr(actor, "is_authenticated", False)) else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        details=details or {},
    )
