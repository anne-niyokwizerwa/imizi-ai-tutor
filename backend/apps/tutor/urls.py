from django.urls import path

from .views import (
    TutorAskView,
    TutorConfigView,
    TutorFeedbackListCreateView,
    TutorSessionDetailView,
    TutorSessionListCreateView,
)

urlpatterns = [
    path("config/", TutorConfigView.as_view(), name="tutor-config"),
    path("sessions/", TutorSessionListCreateView.as_view(), name="tutor-session-list"),
    path("sessions/<int:pk>/", TutorSessionDetailView.as_view(), name="tutor-session-detail"),
    path("ask/", TutorAskView.as_view(), name="tutor-ask"),
    path("feedback/", TutorFeedbackListCreateView.as_view(), name="tutor-feedback"),
]
