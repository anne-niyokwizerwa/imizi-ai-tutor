from rest_framework import serializers

from .models import SystemActivityLog


class SystemActivityLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True, default="system")
    actor_role = serializers.CharField(source="actor.role", read_only=True, default="system")

    class Meta:
        model = SystemActivityLog
        fields = (
            "id",
            "actor_username",
            "actor_role",
            "action",
            "target_type",
            "target_id",
            "details",
            "created_at",
        )
