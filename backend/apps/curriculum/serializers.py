"""Serializers for curriculum documents, chapters, topics, pages, and search results."""
from rest_framework import serializers

from .models import Chapter, ContentChunk, CurriculumDocument, DocumentPage, Topic

MAX_PDF_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB


class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = (
            "id",
            "chapter",
            "code",
            "title",
            "order",
            "book_page_start",
            "book_page_end",
            "extracted_summary",
        )


class ChapterListSerializer(serializers.ModelSerializer):
    topics = TopicSerializer(many=True, read_only=True)
    document_title = serializers.CharField(
        source="document.title", read_only=True, default=""
    )
    extracted_pages_count = serializers.SerializerMethodField()

    class Meta:
        model = Chapter
        fields = (
            "id",
            "number",
            "reb_unit_number",
            "title",
            "slug",
            "description",
            "document",
            "document_title",
            "book_page_start",
            "book_page_end",
            "pdf_page_start",
            "pdf_page_end",
            "is_target_s4",
            "extracted_pages_count",
            "topics",
        )

    def get_extracted_pages_count(self, obj: Chapter) -> int:
        return obj.pages.count()


class DocumentPageSerializer(serializers.ModelSerializer):
    chapter_title = serializers.CharField(source="chapter.title", read_only=True, default="")
    topic_title = serializers.CharField(source="topic.title", read_only=True, default="")
    topic_code = serializers.CharField(source="topic.code", read_only=True, default="")
    document_title = serializers.CharField(source="document.title", read_only=True)

    class Meta:
        model = DocumentPage
        fields = (
            "id",
            "document",
            "document_title",
            "pdf_page_number",
            "book_page_label",
            "chapter",
            "chapter_title",
            "topic",
            "topic_code",
            "topic_title",
            "cleaned_text",
            "tables_markdown",
            "extraction_method",
            "char_count",
        )


class CurriculumDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.CharField(
        source="uploaded_by.username", read_only=True, default=""
    )
    chunks_count = serializers.SerializerMethodField()

    class Meta:
        model = CurriculumDocument
        fields = (
            "id",
            "title",
            "subject",
            "source_type",
            "original_filename",
            "page_count",
            "ocr_pages_count",
            "needs_ocr_pages_count",
            "status",
            "processing_notes",
            "uploaded_by_username",
            "chunks_count",
            "created_at",
            "processed_at",
        )
        read_only_fields = fields

    def get_chunks_count(self, obj: CurriculumDocument) -> int:
        return obj.chunks.count()


class CurriculumDocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurriculumDocument
        fields = ("title", "subject", "source_type", "file")

    def validate_file(self, uploaded_file):
        name = (uploaded_file.name or "").lower()
        if not name.endswith(".pdf"):
            raise serializers.ValidationError("Only PDF (.pdf) curriculum documents are supported.")
        if uploaded_file.size > MAX_PDF_UPLOAD_BYTES:
            raise serializers.ValidationError("PDF file must not exceed 50 MB.")
        header = uploaded_file.read(5)
        uploaded_file.seek(0)
        if header != b"%PDF-":
            raise serializers.ValidationError("Uploaded file is not a valid PDF document.")
        return uploaded_file

    def create(self, validated_data):
        uploaded_file = validated_data["file"]
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else None
        return CurriculumDocument.objects.create(
            title=validated_data["title"].strip(),
            subject=validated_data.get("subject", "Senior 4 Core Mathematics").strip(),
            source_type=validated_data.get(
                "source_type", CurriculumDocument.SourceType.REB_TEXTBOOK
            ),
            file=uploaded_file,
            original_filename=uploaded_file.name,
            uploaded_by=user,
            status=CurriculumDocument.Status.PENDING,
        )


class ContentChunkSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentChunk
        fields = ("id", "document", "page", "chapter", "topic", "chunk_index", "content", "metadata")

