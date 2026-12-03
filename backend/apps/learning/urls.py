from django.urls import path

from .views import (
    ChapterStudyPackView,
    LearningDashboardView,
    TeacherProgressOverviewView,
    TopicProgressUpdateView,
)

urlpatterns = [
    path("dashboard/", LearningDashboardView.as_view(), name="learning-dashboard"),
    path("chapters/<int:pk>/study/", ChapterStudyPackView.as_view(), name="learning-chapter-study"),
    path("topics/<int:pk>/progress/", TopicProgressUpdateView.as_view(), name="learning-topic-progress"),
    path("teacher-progress/", TeacherProgressOverviewView.as_view(), name="learning-teacher-progress"),
]
