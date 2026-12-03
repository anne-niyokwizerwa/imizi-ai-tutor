from django.contrib import admin

from .models import Chapter, ContentChunk, CurriculumDocument, DocumentPage, Topic


@admin.register(CurriculumDocument)
class CurriculumDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "subject", "source_type", "status", "page_count", "created_at")
    list_filter = ("status", "source_type")


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ("number", "reb_unit_number", "title", "book_page_start", "book_page_end")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("chapter", "code", "title", "order", "book_page_start", "book_page_end")
    list_filter = ("chapter",)


@admin.register(DocumentPage)
class DocumentPageAdmin(admin.ModelAdmin):
    list_display = ("document", "pdf_page_number", "book_page_label", "chapter", "extraction_method", "char_count")
    list_filter = ("extraction_method", "chapter")


@admin.register(ContentChunk)
class ContentChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "page", "chapter", "chunk_index")
    list_filter = ("chapter",)

