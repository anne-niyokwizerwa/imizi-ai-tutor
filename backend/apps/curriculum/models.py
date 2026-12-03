"""Models for curriculum documents, chapters, topics, extracted pages, and RAG chunks."""
from django.conf import settings
from django.db import models


class CurriculumDocument(models.Model):
    """Uploaded official REB textbook or supplementary curriculum PDF."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending Processing"
        PROCESSING = "processing", "Processing"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"

    class SourceType(models.TextChoices):
        REB_TEXTBOOK = "reb_textbook", "REB Student's Book"
        SYLLABUS = "syllabus", "REB Syllabus"
        TEACHER_RESOURCE = "teacher_resource", "Teacher Resource"

    title = models.CharField(max_length=200)
    subject = models.CharField(max_length=120, default="Senior 4 Core Mathematics")
    source_type = models.CharField(
        max_length=32, choices=SourceType.choices, default=SourceType.REB_TEXTBOOK
    )
    file = models.FileField(upload_to="curriculum_pdfs/")
    original_filename = models.CharField(max_length=255)
    page_count = models.PositiveIntegerField(default=0)
    ocr_pages_count = models.PositiveIntegerField(default=0)
    needs_ocr_pages_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    processing_notes = models.TextField(blank=True, default="")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_documents",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.status})"


class Chapter(models.Model):
    """Mathematics chapter mapped to verified REB Student's Book units and pages."""

    number = models.PositiveIntegerField(help_text="Curriculum order 1..10 for target S4 chapters")
    reb_unit_number = models.PositiveIntegerField(
        null=True, blank=True, help_text="Unit number inside REB S4 Student's Book"
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.TextField(blank=True, default="")
    document = models.ForeignKey(
        CurriculumDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="chapters",
    )
    book_page_start = models.PositiveIntegerField(null=True, blank=True)
    book_page_end = models.PositiveIntegerField(null=True, blank=True)
    pdf_page_start = models.PositiveIntegerField(null=True, blank=True)
    pdf_page_end = models.PositiveIntegerField(null=True, blank=True)
    is_target_s4 = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["number"]

    def __str__(self) -> str:
        return f"Chapter {self.number}: {self.title}"


class Topic(models.Model):
    """Specific topic / subsection within a Mathematics chapter."""

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="topics")
    code = models.CharField(max_length=32, blank=True, default="")
    title = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=1)
    book_page_start = models.PositiveIntegerField(null=True, blank=True)
    book_page_end = models.PositiveIntegerField(null=True, blank=True)
    extracted_summary = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["chapter__number", "order"]
        unique_together = ("chapter", "order")

    def __str__(self) -> str:
        prefix = f"{self.code} " if self.code else ""
        return f"{prefix}{self.title}"


class DocumentPage(models.Model):
    """Extracted text, tables, and citation metadata for a single PDF page."""

    class ExtractionMethod(models.TextChoices):
        TEXT = "text", "Direct PDF Text"
        TEXT_AND_TABLES = "text_tables", "PDF Text + Tables"
        OCR = "ocr", "OCR Image Extraction"
        NEEDS_OCR = "needs_ocr", "Scanned Page (OCR Binary Unavailable)"

    document = models.ForeignKey(
        CurriculumDocument, on_delete=models.CASCADE, related_name="pages"
    )
    pdf_page_number = models.PositiveIntegerField()
    book_page_label = models.CharField(max_length=32, blank=True, default="")
    chapter = models.ForeignKey(
        Chapter, on_delete=models.SET_NULL, null=True, blank=True, related_name="pages"
    )
    topic = models.ForeignKey(
        Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="pages"
    )
    raw_text = models.TextField(blank=True, default="")
    cleaned_text = models.TextField(blank=True, default="")
    tables_markdown = models.TextField(blank=True, default="")
    extraction_method = models.CharField(
        max_length=20, choices=ExtractionMethod.choices, default=ExtractionMethod.TEXT
    )
    char_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["document", "pdf_page_number"]
        unique_together = ("document", "pdf_page_number")

    def __str__(self) -> str:
        return f"{self.document.title} - PDF p.{self.pdf_page_number} (Book p.{self.book_page_label or '?'})"


class ContentChunk(models.Model):
    """Chunked curriculum passage with page/chapter metadata for retrieval & RAG."""

    document = models.ForeignKey(
        CurriculumDocument, on_delete=models.CASCADE, related_name="chunks"
    )
    page = models.ForeignKey(
        DocumentPage, on_delete=models.CASCADE, related_name="chunks"
    )
    chapter = models.ForeignKey(
        Chapter, on_delete=models.SET_NULL, null=True, blank=True, related_name="chunks"
    )
    topic = models.ForeignKey(
        Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name="chunks"
    )
    chunk_index = models.PositiveIntegerField(default=0)
    content = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    embedding = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document", "page__pdf_page_number", "chunk_index"]

    def __str__(self) -> str:
        return f"Chunk {self.chunk_index} ({self.document.title} p.{self.page.pdf_page_number})"

