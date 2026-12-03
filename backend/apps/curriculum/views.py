"""API views for curriculum document upload, processing, chapters, topics, and search."""
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsTeacherOrAdminRole
from apps.core.models import log_activity
from .models import Chapter, ContentChunk, CurriculumDocument, DocumentPage, Topic
from .serializers import (
    ChapterListSerializer,
    ContentChunkSearchSerializer,
    CurriculumDocumentSerializer,
    CurriculumDocumentUploadSerializer,
    DocumentPageSerializer,
    TopicSerializer,
)
from .services.extractor import process_curriculum_document


class CurriculumDocumentListCreateView(generics.ListCreateAPIView):
    """List uploaded documents (teacher/admin) or upload a new curriculum PDF (admin/teacher)."""

    parser_classes = (MultiPartParser, FormParser, JSONParser)
    queryset = CurriculumDocument.objects.select_related("uploaded_by").all()

    def get_permissions(self):
        return [IsTeacherOrAdminRole()]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CurriculumDocumentUploadSerializer
        return CurriculumDocumentSerializer

    def create(self, request, *args, **kwargs):
        requested_type = request.data.get(
            "source_type", CurriculumDocument.SourceType.REB_TEXTBOOK
        )
        if not request.user.is_admin_role and requested_type != CurriculumDocument.SourceType.TEACHER_RESOURCE:
            return Response(
                {"detail": "Teachers may only upload teacher_resource documents."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        doc = serializer.save()
        log_activity(
            actor=request.user,
            action="curriculum_document_uploaded",
            target_type="curriculum_document",
            target_id=str(doc.pk),
            details={"title": doc.title, "filename": doc.original_filename},
        )
        return Response(
            CurriculumDocumentSerializer(doc).data,
            status=status.HTTP_201_CREATED,
        )


class CurriculumDocumentProcessView(APIView):
    """Run text, table, and OCR extraction on an uploaded CurriculumDocument."""

    permission_classes = (IsAdminRole,)

    def post(self, request, pk: int):
        try:
            doc = CurriculumDocument.objects.get(pk=pk)
        except CurriculumDocument.DoesNotExist:
            return Response({"detail": "Document not found."}, status=status.HTTP_404_NOT_FOUND)

        force_ocr = bool(request.data.get("force_ocr", False))
        summary = process_curriculum_document(doc, force_ocr=force_ocr)
        log_activity(
            actor=request.user,
            action="curriculum_document_processed",
            target_type="curriculum_document",
            target_id=str(doc.pk),
            details=summary,
        )
        doc.refresh_from_db()
        return Response(
            {
                "document": CurriculumDocumentSerializer(doc).data,
                "summary": summary,
            }
        )


class CurriculumDocumentPagesView(generics.ListAPIView):
    """Retrieve extracted pages with book page labels and tables for a document or chapter."""

    permission_classes = (IsAuthenticated,)
    serializer_class = DocumentPageSerializer

    def get_queryset(self):
        qs = DocumentPage.objects.select_related("document", "chapter", "topic").filter(
            document_id=self.kwargs["pk"]
        )
        chapter_id = self.request.query_params.get("chapter")
        if chapter_id:
            qs = qs.filter(chapter_id=chapter_id)
        return qs


class ChapterListCreateView(generics.ListCreateAPIView):
    """List chapters with topics (all authenticated users) or create a chapter (admin)."""

    serializer_class = ChapterListSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = Chapter.objects.select_related("document").prefetch_related("topics").all()
        query = self.request.query_params.get("q", "").strip()
        if query:
            qs = qs.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(topics__title__icontains=query)
            ).distinct()
        return qs


class ChapterDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Inspect a chapter (authenticated) or update/delete it (admin)."""

    serializer_class = ChapterListSerializer
    queryset = Chapter.objects.select_related("document").prefetch_related("topics").all()

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class ChapterPagesView(generics.ListAPIView):
    """List verified extracted pages belonging to a specific chapter."""

    permission_classes = (IsAuthenticated,)
    serializer_class = DocumentPageSerializer

    def get_queryset(self):
        return (
            DocumentPage.objects.select_related("document", "chapter", "topic")
            .filter(chapter_id=self.kwargs["pk"])
            .order_by("pdf_page_number")
        )


class TopicListCreateView(generics.ListCreateAPIView):
    """List topics or add a topic to a chapter (admin)."""

    serializer_class = TopicSerializer
    queryset = Topic.objects.select_related("chapter").all()

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [IsAuthenticated()]


class TopicDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a curriculum topic."""

    serializer_class = TopicSerializer
    queryset = Topic.objects.select_related("chapter").all()

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class CurriculumSearchView(generics.ListAPIView):
    """Keyword search across verified curriculum chunks with page & chapter citations."""

    permission_classes = (IsAuthenticated,)
    serializer_class = ContentChunkSearchSerializer

    def get_queryset(self):
        query = self.request.query_params.get("q", "").strip()
        chapter_id = self.request.query_params.get("chapter")
        if not query:
            return ContentChunk.objects.none()

        qs = ContentChunk.objects.filter(content__icontains=query)
        if chapter_id:
            qs = qs.filter(chapter_id=chapter_id)
        return qs.order_by("page__pdf_page_number", "chunk_index")[:25]

