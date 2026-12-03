"""API views for student learning pages, topic progress, and teacher progress review."""
from django.db.models import Count, Max, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsTeacherOrAdminRole
from apps.core.models import log_activity
from apps.curriculum.models import Chapter, Topic
from .models import TopicProgress
from .services.content_parser import build_chapter_study_pack


class LearningDashboardView(APIView):
    """Return real student progress, recently studied topics, and continue-learning target."""

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        chapters = list(Chapter.objects.prefetch_related("topics").order_by("number"))
        progress_rows = list(
            TopicProgress.objects.select_related("chapter", "topic")
            .filter(student=request.user)
            .order_by("-last_accessed_at")
        )
        completed_topic_ids = {p.topic_id for p in progress_rows if p.completed}

        total_topics = 0
        chapter_progress = []
        first_incomplete_target = None

        for ch in chapters:
            topics = list(ch.topics.all().order_by("order"))
            ch_total = len(topics)
            total_topics += ch_total
            ch_completed = sum(1 for t in topics if t.id in completed_topic_ids)
            if first_incomplete_target is None:
                for t in topics:
                    if t.id not in completed_topic_ids:
                        first_incomplete_target = {
                            "chapter_id": ch.id,
                            "chapter_title": ch.title,
                            "topic_id": t.id,
                            "topic_code": t.code,
                            "topic_title": t.title,
                        }
                        break

            chapter_progress.append(
                {
                    "chapter_id": ch.id,
                    "number": ch.number,
                    "title": ch.title,
                    "book_page_start": ch.book_page_start,
                    "book_page_end": ch.book_page_end,
                    "total_topics": ch_total,
                    "completed_topics": ch_completed,
                    "percentage": round((ch_completed / ch_total) * 100) if ch_total else 0,
                }
            )

        recently_studied = [
            {
                "chapter_id": p.chapter_id,
                "chapter_number": p.chapter.number,
                "chapter_title": p.chapter.title,
                "topic_id": p.topic_id,
                "topic_code": p.topic.code,
                "topic_title": p.topic.title,
                "completed": p.completed,
                "last_accessed_at": p.last_accessed_at,
            }
            for p in progress_rows[:6]
        ]

        continue_target = None
        if recently_studied:
            latest = recently_studied[0]
            if not latest["completed"]:
                continue_target = {
                    "chapter_id": latest["chapter_id"],
                    "chapter_title": latest["chapter_title"],
                    "topic_id": latest["topic_id"],
                    "topic_code": latest["topic_code"],
                    "topic_title": latest["topic_title"],
                }
        if continue_target is None:
            continue_target = first_incomplete_target

        completed_count = len(completed_topic_ids)
        overall_pct = round((completed_count / total_topics) * 100) if total_topics else 0

        return Response(
            {
                "total_topics": total_topics,
                "completed_topics_count": completed_count,
                "overall_percentage": overall_pct,
                "continue_learning": continue_target,
                "recently_studied": recently_studied,
                "chapters": chapter_progress,
            }
        )


class ChapterStudyPackView(APIView):
    """Return full curriculum study bundle for a chapter (supports online study & offline caching)."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, pk: int):
        chapter = Chapter.objects.select_related("document").prefetch_related("topics").filter(pk=pk).first()
        if chapter is None:
            return Response({"detail": "Chapter not found."}, status=status.HTTP_404_NOT_FOUND)

        touch_topic_id = request.query_params.get("touch_topic")
        target_topic = None
        if touch_topic_id:
            target_topic = chapter.topics.filter(pk=touch_topic_id).first()
        if target_topic is None:
            target_topic = chapter.topics.order_by("order").first()

        if target_topic is not None:
            TopicProgress.objects.update_or_create(
                student=request.user,
                topic=target_topic,
                defaults={"chapter": chapter},
            )

        completed_ids = set(
            TopicProgress.objects.filter(
                student=request.user, chapter=chapter, completed=True
            ).values_list("topic_id", flat=True)
        )
        pack = build_chapter_study_pack(chapter, completed_topic_ids=completed_ids)
        return Response(pack)


class TopicProgressUpdateView(APIView):
    """Mark a curriculum topic as completed or in-progress for the authenticated learner."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, pk: int):
        topic = Topic.objects.select_related("chapter").filter(pk=pk).first()
        if topic is None:
            return Response({"detail": "Topic not found."}, status=status.HTTP_404_NOT_FOUND)

        completed = bool(request.data.get("completed", True))
        progress, _ = TopicProgress.objects.update_or_create(
            student=request.user,
            topic=topic,
            defaults={
                "chapter": topic.chapter,
                "completed": completed,
                "completed_at": timezone.now() if completed else None,
            },
        )
        log_activity(
            actor=request.user,
            action="topic_progress_updated",
            target_type="topic",
            target_id=str(topic.pk),
            details={"completed": completed, "topic_code": topic.code},
        )
        return Response(
            {
                "topic_id": topic.id,
                "chapter_id": topic.chapter_id,
                "completed": progress.completed,
                "completed_at": progress.completed_at,
            }
        )


class TeacherProgressOverviewView(APIView):
    """Teacher & Admin endpoint summarizing S4 student topic completion without PII."""

    permission_classes = (IsTeacherOrAdminRole,)

    def get(self, request):
        total_topics = Topic.objects.count()
        students = (
            User.objects.filter(role=User.Role.STUDENT, is_active=True)
            .annotate(
                completed_topics=Count(
                    "topic_progress", filter=Q(topic_progress__completed=True)
                ),
                studied_topics=Count("topic_progress"),
                last_studied_at=Max("topic_progress__last_accessed_at"),
            )
            .order_by("-last_studied_at", "username")[:50]
        )
        rows = [
            {
                "id": s.id,
                "username": s.username,
                "display_name": s.display_name,
                "preferred_language": s.preferred_language,
                "completed_topics": s.completed_topics,
                "studied_topics": s.studied_topics,
                "total_topics": total_topics,
                "percentage": round((s.completed_topics / total_topics) * 100)
                if total_topics
                else 0,
                "last_studied_at": s.last_studied_at,
            }
            for s in students
        ]
        return Response({"total_topics": total_topics, "students": rows})
