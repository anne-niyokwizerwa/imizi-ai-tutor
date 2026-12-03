"""API views for AI tutor configuration, sessions, RAG tutoring, and feedback."""
import json
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsTeacherOrAdminRole
from apps.core.models import log_activity
from apps.curriculum.models import Chapter, Topic
from .models import TutorFeedback, TutorMessage, TutorSession
from .providers.base import AIProviderError, AIProviderNotConfiguredError
from .providers.factory import get_providers_status
from .serializers import (
    TutorAskSerializer,
    TutorFeedbackSerializer,
    TutorMessageSerializer,
    TutorSessionDetailSerializer,
    TutorSessionListSerializer,
)
from .services.pedagogy import generate_tutor_reply


class TutorConfigView(APIView):
    """Show active AI provider and readiness without exposing secrets."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(get_providers_status())


class TutorSessionListCreateView(generics.ListCreateAPIView):
    """List current user's tutor sessions or create a new study session."""

    permission_classes = (IsAuthenticated,)
    serializer_class = TutorSessionListSerializer

    def get_queryset(self):
        return TutorSession.objects.select_related("chapter", "topic").filter(
            student=self.request.user
        )

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class TutorSessionDetailView(generics.RetrieveDestroyAPIView):
    """Retrieve or delete a tutor session owned by the authenticated user."""

    permission_classes = (IsAuthenticated,)
    serializer_class = TutorSessionDetailSerializer

    def get_queryset(self):
        return (
            TutorSession.objects.select_related("chapter", "topic")
            .prefetch_related("messages")
            .filter(student=self.request.user)
        )


class TutorAskView(APIView):
    """Submit a Mathematics question to the curriculum-grounded AI tutor."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = TutorAskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        session_id = data.get("session_id")
        chapter_id = data.get("chapter_id")
        topic_id = data.get("topic_id")
        language = data["language"]
        mode = data["mode"]
        question = data["question"].strip()
        student_attempt = data.get("student_attempt", "").strip()
        reveal_answer = data.get("reveal_answer", False)

        chapter = Chapter.objects.filter(pk=chapter_id).first() if chapter_id else None
        topic = Topic.objects.filter(pk=topic_id).first() if topic_id else None

        if session_id:
            session = TutorSession.objects.filter(
                pk=session_id, student=request.user
            ).first()
            if session is None:
                return Response(
                    {"detail": "Tutor session not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if chapter and session.chapter_id != chapter.id:
                session.chapter = chapter
            if topic and session.topic_id != topic.id:
                session.topic = topic
            session.language = language
            session.save()
        else:
            title_prefix = chapter.title if chapter else "S4 Mathematics"
            session = TutorSession.objects.create(
                student=request.user,
                chapter=chapter,
                topic=topic,
                language=language,
                title=f"{title_prefix}: {question[:60]}",
            )

        try:
            reply_payload = generate_tutor_reply(
                question=question,
                language=language,
                mode=mode,
                chapter_id=chapter.id if chapter else (session.chapter_id or None),
                chapter_title=chapter.title if chapter else (session.chapter.title if session.chapter else ""),
                topic_id=topic.id if topic else (session.topic_id or None),
                student_attempt=student_attempt,
                reveal_answer=reveal_answer,
            )
        except AIProviderNotConfiguredError as exc:
            try:
                err_data = json.loads(str(exc))
            except json.JSONDecodeError:
                err_data = {"detail": str(exc)}
            err_data["session_id"] = session.id
            return Response(err_data, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIProviderError as exc:
            return Response(
                {"detail": str(exc), "session_id": session.id},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        student_msg = TutorMessage.objects.create(
            session=session,
            sender=TutorMessage.SenderRole.STUDENT,
            mode=mode,
            content=question,
            student_attempt=student_attempt,
        )

        summary_text = (
            reply_payload.get("hint")
            or reply_payload.get("explanation")
            or "Tutor response"
        )
        tutor_msg = TutorMessage.objects.create(
            session=session,
            sender=TutorMessage.SenderRole.TUTOR,
            mode=mode,
            content=summary_text,
            structured_payload=reply_payload,
        )

        log_activity(
            actor=request.user,
            action="tutor_question_answered",
            target_type="tutor_session",
            target_id=str(session.id),
            details={
                "language": language,
                "mode": mode,
                "abstained": reply_payload.get("abstained", False),
                "safety_blocked": reply_payload.get("safety_blocked", False),
                "provider": reply_payload.get("provider", ""),
            },
        )

        return Response(
            {
                "session_id": session.id,
                "student_message": TutorMessageSerializer(student_msg).data,
                "tutor_message": TutorMessageSerializer(tutor_msg).data,
            },
            status=status.HTTP_200_OK,
        )


class TutorFeedbackListCreateView(generics.ListCreateAPIView):
    """Students submit feedback on tutor messages; Teachers/Admins review all feedback."""

    serializer_class = TutorFeedbackSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsTeacherOrAdminRole()]
        return [IsAuthenticated()]

    def get_queryset(self):
        return TutorFeedback.objects.select_related("user", "message").all()

    def perform_create(self, serializer):
        feedback = serializer.save(user=self.request.user)
        log_activity(
            actor=self.request.user,
            action="tutor_feedback_submitted",
            target_type="tutor_message",
            target_id=str(feedback.message_id),
            details={"rating": feedback.rating},
        )
