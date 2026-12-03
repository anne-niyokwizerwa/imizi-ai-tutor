"""Serializers for tutor sessions, messages, ask requests, and feedback."""
from rest_framework import serializers

from apps.curriculum.models import Chapter, Topic
from .models import TutorFeedback, TutorMessage, TutorSession


class TutorMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = TutorMessage
        fields = (
            "id",
            "session",
            "sender",
            "mode",
            "content",
            "student_attempt",
            "structured_payload",
            "created_at",
        )
        read_only_fields = fields


class TutorSessionListSerializer(serializers.ModelSerializer):
    chapter_title = serializers.CharField(source="chapter.title", read_only=True, default="")
    topic_title = serializers.CharField(source="topic.title", read_only=True, default="")
    messages_count = serializers.SerializerMethodField()

    class Meta:
        model = TutorSession
        fields = (
            "id",
            "title",
            "chapter",
            "chapter_title",
            "topic",
            "topic_title",
            "language",
            "messages_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_messages_count(self, obj: TutorSession) -> int:
        return obj.messages.count()


class TutorSessionDetailSerializer(TutorSessionListSerializer):
    messages = TutorMessageSerializer(many=True, read_only=True)

    class Meta(TutorSessionListSerializer.Meta):
        fields = TutorSessionListSerializer.Meta.fields + ("messages",)


class TutorAskSerializer(serializers.Serializer):
    session_id = serializers.IntegerField(required=False, allow_null=True)
    chapter_id = serializers.IntegerField(required=False, allow_null=True)
    topic_id = serializers.IntegerField(required=False, allow_null=True)
    language = serializers.ChoiceField(choices=["en", "rw"], default="en")
    mode = serializers.ChoiceField(
        choices=["hint", "check_mistake", "explain", "practice"],
        default="hint",
    )
    question = serializers.CharField(max_length=2500)
    student_attempt = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=2500
    )
    reveal_answer = serializers.BooleanField(default=False)

    def validate_chapter_id(self, value):
        if value is not None and not Chapter.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Selected chapter does not exist.")
        return value

    def validate_topic_id(self, value):
        if value is not None and not Topic.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Selected topic does not exist.")
        return value


class TutorFeedbackSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    message_excerpt = serializers.CharField(source="message.content", read_only=True)

    class Meta:
        model = TutorFeedback
        fields = (
            "id",
            "message",
            "message_excerpt",
            "username",
            "rating",
            "comment",
            "created_at",
        )
        read_only_fields = ("id", "username", "message_excerpt", "created_at")
