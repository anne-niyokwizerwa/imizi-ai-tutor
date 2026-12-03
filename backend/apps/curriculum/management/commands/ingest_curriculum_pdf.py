"""Management command to ingest and process a curriculum PDF file."""
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from apps.curriculum.models import CurriculumDocument
from apps.curriculum.services.extractor import process_curriculum_document


class Command(BaseCommand):
    help = "Ingest and process a curriculum PDF (such as REB Senior 4 Mathematics Student's Book)."

    def add_arguments(self, parser):
        parser.add_argument("pdf_path", type=str, help="Absolute or relative path to the PDF file")
        parser.add_argument(
            "--title",
            type=str,
            default="REB Mathematics Senior 4 Student's Book",
            help="Document display title",
        )
        parser.add_argument(
            "--source-type",
            type=str,
            default=CurriculumDocument.SourceType.REB_TEXTBOOK,
            choices=[c[0] for c in CurriculumDocument.SourceType.choices],
        )
        parser.add_argument(
            "--force-ocr",
            action="store_true",
            help="Force OCR extraction on every page (requires Tesseract installed).",
        )

    def handle(self, *args, **options):
        pdf_path = Path(options["pdf_path"]).expanduser().resolve()
        if not pdf_path.exists() or not pdf_path.is_file():
            raise CommandError(f"PDF file not found: {pdf_path}")

        title = options["title"]
        doc = CurriculumDocument.objects.filter(
            title=title, original_filename=pdf_path.name
        ).first()

        if doc is None:
            with pdf_path.open("rb") as f:
                doc = CurriculumDocument(
                    title=title,
                    subject="Senior 4 Core Mathematics",
                    source_type=options["source_type"],
                    original_filename=pdf_path.name,
                )
                doc.file.save(pdf_path.name, File(f), save=True)
            self.stdout.write(f"Created CurriculumDocument #{doc.pk}: {doc.title}")
        else:
            self.stdout.write(f"Re-processing existing CurriculumDocument #{doc.pk}: {doc.title}")

        summary = process_curriculum_document(doc, force_ocr=options["force_ocr"])
        self.stdout.write(self.style.SUCCESS(f"Done: {summary}"))

