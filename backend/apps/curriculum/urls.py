from django.urls import path

from .views import (
    ChapterDetailView,
    ChapterListCreateView,
    ChapterPagesView,
    CurriculumDocumentListCreateView,
    CurriculumDocumentPagesView,
    CurriculumDocumentProcessView,
    CurriculumSearchView,
    TopicDetailView,
    TopicListCreateView,
)

urlpatterns = [
    path("documents/", CurriculumDocumentListCreateView.as_view(), name="curriculum-doc-list"),
    path(
        "documents/<int:pk>/process/",
        CurriculumDocumentProcessView.as_view(),
        name="curriculum-doc-process",
    ),
    path(
        "documents/<int:pk>/pages/",
        CurriculumDocumentPagesView.as_view(),
        name="curriculum-doc-pages",
    ),
    path("chapters/", ChapterListCreateView.as_view(), name="curriculum-chapter-list"),
    path("chapters/<int:pk>/", ChapterDetailView.as_view(), name="curriculum-chapter-detail"),
    path("chapters/<int:pk>/pages/", ChapterPagesView.as_view(), name="curriculum-chapter-pages"),
    path("topics/", TopicListCreateView.as_view(), name="curriculum-topic-list"),
    path("topics/<int:pk>/", TopicDetailView.as_view(), name="curriculum-topic-detail"),
    path("search/", CurriculumSearchView.as_view(), name="curriculum-search"),
]

