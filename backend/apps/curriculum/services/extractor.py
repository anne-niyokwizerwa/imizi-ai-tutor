"""PDF text, table, and OCR extraction pipeline for Rwandan S4 curriculum documents."""
import os
import re
import shutil
from pathlib import Path

import pymupdf
import pdfplumber
from django.db import transaction
from django.utils import timezone
from PIL import Image
import pytesseract

from apps.curriculum.models import (
    Chapter,
    ContentChunk,
    CurriculumDocument,
    DocumentPage,
    Topic,
)
from .syllabus import REB_S4_TARGET_CHAPTERS


def _configure_tesseract() -> str | None:
    """Locate tesseract binary from TESSERACT_CMD env or system PATH."""
    configured = os.getenv("TESSERACT_CMD", "").strip()
    if configured and Path(configured).exists():
        pytesseract.pytesseract.tesseract_cmd = configured
        return configured
    detected = shutil.which("tesseract")
    if detected:
        pytesseract.pytesseract.tesseract_cmd = detected
        return detected
    return None


CALIBRI_GLYPH_MAP: dict[str, str] = {
    "\x03": " ",
    "\x04": "A",
    "\x11": "B",
    "\x12": "C",
    "\x18": "D",
    "\x1c": "E",
    "&": "F",
    "'": "G",
    ",": "H",
    "/": "I",
    ":": "J",
    "<": "K",
    ">": "*",
    "W": "P",
    "Z": "R",
    "^": "S",
    "d": "T",
    "s": "V",
    "t": "W",
    "Ă": "a",
    "ď": "b",
    "Đ": "c",
    "Ě": "d",
    "Ğ": "e",
    "Ĩ": "f",
    "Ő": "g",
    "Ś": "h",
    "ŝ": "i",
    "ũ": "j",
    "Ŭ": "k",
    "ů": "l",
    "ŵ": "m",
    "Ŷ": "n",
    "Ž": "o",
    "Ɖ": "p",
    "Ƌ": "q",
    "ƌ": "r",
    "Ɛ": "s",
    "ƚ": "t",
    "Ƶ": "u",
    "ǀ": "v",
    "ǁ": "w",
    "ǆ": "x",
    "Ǉ": "y",
    "ǌ": "z",
    "Ɵ": "ti",
    "Į": "fi",
    "Ϭ": "0",
    "ϭ": "1",
    "Ϯ": "2",
    "ϯ": "3",
    "ϰ": "4",
    "ϱ": "5",
    "ϲ": "6",
    "ϳ": "7",
    "ϴ": "8",
    "ϵ": "9",
    "͘": ".",
    "͕": ",",
    "͗": ":",
    "͍": "?",
    "͛": "'",
    "͞": '"',
    "͟": '"',
    ";": "(",
    "Ϳ": ")",
    "Σ": "°",
    "с": "=",
    "н": "+",
    "р": "/",
    "ч": "×",
    "ш": "÷",
}


def _decode_pdf_span_text(font_name: str, text: str) -> str:
    """Decode known Publisher/Word shifted glyph encodings in REB PDFs safely."""
    if not text:
        return ""
    if "Optima-Italic" in font_name and not any("a" <= c <= "z" for c in text):
        has_ctrl = any(ord(c) < 32 and c not in "\n\r\t" for c in text)
        looks_shifted_word = len(text.strip()) >= 3 and text.strip().isupper()
        if has_ctrl or looks_shifted_word:
            return "".join(chr(ord(c) + 29) if 3 <= ord(c) <= 97 else c for c in text)
    if "Calibri" in font_name and (
        "\x03" in text or any(0x0100 <= ord(c) <= 0x045F for c in text)
    ):
        return "".join(CALIBRI_GLYPH_MAP.get(c, c) for c in text)
    if "Symbol" in font_name and "\x03" in text:
        return text.replace("\x03", " ")
    return text


def extract_fitz_page_text(fitz_page) -> str:
    """Extract text from a PyMuPDF page while decoding shifted font spans."""
    page_dict = fitz_page.get_text("dict")
    blocks_out: list[str] = []
    for block in page_dict.get("blocks", []):
        if "lines" not in block:
            continue
        lines_out: list[str] = []
        for line in block["lines"]:
            spans_text = "".join(
                _decode_pdf_span_text(span.get("font", ""), span.get("text", ""))
                for span in line.get("spans", [])
            )
            if spans_text:
                lines_out.append(spans_text)
        if lines_out:
            blocks_out.append("\n".join(lines_out))
    return "\n".join(blocks_out)


def clean_extracted_text(raw: str) -> str:
    """Normalize whitespace and line breaks while preserving math notation."""
    if not raw:
        return ""
    text = raw.replace("\x00", "")
    # Normalize CRLF and collapse excessive blank lines
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Rejoin hyphenated line breaks across words (e.g., "trigono-\nmetry")
    text = re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: list[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def tables_to_markdown(tables: list[list[list[str | None]]]) -> str:
    """Format pdfplumber extracted tables as clean Markdown tables."""
    md_blocks: list[str] = []
    for table in tables or []:
        rows: list[list[str]] = []
        for raw_row in table:
            cells = [re.sub(r"\s+", " ", (cell or "")).strip().replace("|", "\\|") for cell in raw_row]
            if any(cells):
                rows.append(cells)
        if len(rows) < 2:
            continue
        col_count = max(len(r) for r in rows)
        if col_count < 2:
            continue
        normalized = [r + [""] * (col_count - len(r)) for r in rows]
        header = "| " + " | ".join(normalized[0]) + " |"
        divider = "| " + " | ".join(["---"] * col_count) + " |"
        body = ["| " + " | ".join(row) + " |" for row in normalized[1:]]
        md_blocks.append("\n".join([header, divider, *body]))
    return "\n\n".join(md_blocks)


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 180) -> list[str]:
    """Split text into overlapping chunks along paragraph/line boundaries."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(para) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(para):
                end = min(start + max_chars, len(para))
                chunks.append(para[start:end].strip())
                if end >= len(para):
                    break
                start = max(end - overlap, start + 1)
            continue

        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= max_chars:
            current = candidate
        else:
            chunks.append(current.strip())
            tail = current[-overlap:].strip() if overlap > 0 and len(current) > overlap else ""
            current = f"{tail}\n\n{para}".strip() if tail else para

    if current:
        chunks.append(current.strip())

    return chunks


def ensure_reb_s4_chapters(doc: CurriculumDocument) -> dict[int, Chapter]:
    """Create or link the 10 target Senior 4 chapters and topics to the REB textbook."""
    chapters_by_number: dict[int, Chapter] = {}
    for spec in REB_S4_TARGET_CHAPTERS:
        chapter, _ = Chapter.objects.update_or_create(
            slug=spec.slug,
            defaults={
                "number": spec.number,
                "reb_unit_number": spec.reb_unit_number,
                "title": spec.title,
                "document": doc,
                "book_page_start": spec.book_page_start,
                "book_page_end": spec.book_page_end,
                "pdf_page_start": spec.pdf_page_start,
                "pdf_page_end": spec.pdf_page_end,
                "is_target_s4": True,
            },
        )
        for topic_spec in spec.topics:
            Topic.objects.update_or_create(
                chapter=chapter,
                order=topic_spec.order,
                defaults={
                    "code": topic_spec.code,
                    "title": topic_spec.title,
                    "book_page_start": topic_spec.book_page_start,
                    "book_page_end": topic_spec.book_page_end,
                },
            )
        chapters_by_number[spec.number] = chapter
    return chapters_by_number


def _is_reb_s4_math_book(doc: CurriculumDocument, first_pages_text: str) -> bool:
    """Detect whether the uploaded PDF matches the REB Senior 4 Mathematics Student's Book."""
    haystack = f"{doc.title} {doc.original_filename} {first_pages_text}".lower()
    if doc.source_type == CurriculumDocument.SourceType.REB_TEXTBOOK:
        return ("senior 4" in haystack or "s4" in haystack) and "math" in haystack
    return False


def _find_reb_chapter_and_topic(
    pdf_page_number: int,
    chapters: list[Chapter],
) -> tuple[Chapter | None, Topic | None, str]:
    """Map PDF page number to REB S4 book page label, Chapter, and Topic."""
    # Pages 1-8 in PDF are cover & front matter (i-v); numbered pages 1-323 start at PDF page 9.
    if pdf_page_number >= 9:
        book_page = pdf_page_number - 8
        book_label = str(book_page)
    else:
        book_page = None
        book_label = f"front-{pdf_page_number}"

    matched_chapter: Chapter | None = None
    matched_topic: Topic | None = None
    for ch in chapters:
        if (
            ch.pdf_page_start is not None
            and ch.pdf_page_end is not None
            and ch.pdf_page_start <= pdf_page_number <= ch.pdf_page_end
        ):
            matched_chapter = ch
            if book_page is not None:
                for topic in ch.topics.all():
                    if (
                        topic.book_page_start is not None
                        and topic.book_page_end is not None
                        and topic.book_page_start <= book_page <= topic.book_page_end
                    ):
                        matched_topic = topic
                        break
            break
    return matched_chapter, matched_topic, book_label


def _ocr_fitz_page(fitz_page) -> str:
    """Render a PDF page to an image and run Tesseract OCR."""
    pixmap = fitz_page.get_pixmap(dpi=220)
    mode = "RGBA" if pixmap.alpha else "RGB"
    img = Image.frombytes(mode, (pixmap.width, pixmap.height), pixmap.samples)
    if mode == "RGBA":
        img = img.convert("RGB")
    return pytesseract.image_to_string(img, lang="eng")


def process_curriculum_document(doc: CurriculumDocument, force_ocr: bool = False) -> dict:
    """Extract text, tables, OCR fallback, and metadata chunks for a CurriculumDocument."""
    tesseract_path = _configure_tesseract()
    file_path = doc.file.path

    doc.status = CurriculumDocument.Status.PROCESSING
    doc.processing_notes = ""
    doc.save(update_fields=["status", "processing_notes"])

    try:
        fitz_doc = pymupdf.open(file_path)
        plumber_doc = pdfplumber.open(file_path)
    except Exception as exc:
        doc.status = CurriculumDocument.Status.FAILED
        doc.processing_notes = f"Unable to open PDF: {exc}"
        doc.save(update_fields=["status", "processing_notes"])
        raise

    ocr_pages_count = 0
    needs_ocr_pages_count = 0
    chunks_created = 0

    try:
        page_count = len(fitz_doc)
        sample_text = "\n".join(
            fitz_doc[i].get_text("text") or "" for i in range(min(10, page_count))
        )
        is_reb_s4 = _is_reb_s4_math_book(doc, sample_text)

        with transaction.atomic():
            DocumentPage.objects.filter(document=doc).delete()
            ContentChunk.objects.filter(document=doc).delete()

            chapters_list: list[Chapter] = []
            if is_reb_s4:
                chapters_map = ensure_reb_s4_chapters(doc)
                chapters_list = list(
                    Chapter.objects.filter(id__in=[c.id for c in chapters_map.values()])
                    .prefetch_related("topics")
                    .order_by("number")
                )

            pages_to_create: list[DocumentPage] = []
            pending_chunks: list[tuple[int, Chapter | None, Topic | None, str, str, str]] = []

            for idx in range(page_count):
                pdf_page_num = idx + 1
                fitz_page = fitz_doc[idx]
                raw_text = extract_fitz_page_text(fitz_page)
                cleaned = clean_extracted_text(raw_text)

                tables_md = ""
                try:
                    plumber_tables = plumber_doc.pages[idx].extract_tables()
                    tables_md = tables_to_markdown(plumber_tables)
                except Exception:
                    tables_md = ""

                extraction_method = (
                    DocumentPage.ExtractionMethod.TEXT_AND_TABLES
                    if tables_md
                    else DocumentPage.ExtractionMethod.TEXT
                )

                # OCR fallback when page has almost no extractable text or force_ocr is set
                if force_ocr or len(cleaned.strip()) < 40:
                    if tesseract_path:
                        try:
                            ocr_raw = _ocr_fitz_page(fitz_page)
                            ocr_clean = clean_extracted_text(ocr_raw)
                            if len(ocr_clean) > len(cleaned):
                                raw_text = ocr_raw
                                cleaned = ocr_clean
                            extraction_method = DocumentPage.ExtractionMethod.OCR
                            ocr_pages_count += 1
                        except Exception:
                            if len(cleaned.strip()) < 40:
                                extraction_method = DocumentPage.ExtractionMethod.NEEDS_OCR
                                needs_ocr_pages_count += 1
                    elif len(cleaned.strip()) < 40:
                        extraction_method = DocumentPage.ExtractionMethod.NEEDS_OCR
                        needs_ocr_pages_count += 1

                if is_reb_s4:
                    chapter, topic, book_label = _find_reb_chapter_and_topic(
                        pdf_page_num, chapters_list
                    )
                else:
                    chapter, topic, book_label = None, None, str(pdf_page_num)

                pages_to_create.append(
                    DocumentPage(
                        document=doc,
                        pdf_page_number=pdf_page_num,
                        book_page_label=book_label,
                        chapter=chapter,
                        topic=topic,
                        raw_text=raw_text,
                        cleaned_text=cleaned,
                        tables_markdown=tables_md,
                        extraction_method=extraction_method,
                        char_count=len(cleaned),
                    )
                )

                combined_for_chunks = cleaned
                if tables_md:
                    combined_for_chunks = (
                        f"{cleaned}\n\n[Extracted Tables]\n{tables_md}".strip()
                    )
                pending_chunks.append(
                    (
                        pdf_page_num,
                        chapter,
                        topic,
                        book_label,
                        combined_for_chunks,
                        extraction_method,
                    )
                )

            created_pages = DocumentPage.objects.bulk_create(pages_to_create, batch_size=100)
            page_by_num = {p.pdf_page_number: p for p in created_pages}

            chunk_objects: list[ContentChunk] = []
            for pdf_page_num, chapter, topic, book_label, combined_text, method in pending_chunks:
                page_obj = page_by_num[pdf_page_num]
                for chunk_idx, chunk_str in enumerate(chunk_text(combined_text)):
                    chunk_objects.append(
                        ContentChunk(
                            document=doc,
                            page=page_obj,
                            chapter=chapter,
                            topic=topic,
                            chunk_index=chunk_idx,
                            content=chunk_str,
                            metadata={
                                "document_id": doc.pk,
                                "document_title": doc.title,
                                "original_filename": doc.original_filename,
                                "pdf_page": pdf_page_num,
                                "book_page": book_label,
                                "chapter_number": chapter.number if chapter else None,
                                "chapter_title": chapter.title if chapter else None,
                                "reb_unit": chapter.reb_unit_number if chapter else None,
                                "topic_code": topic.code if topic else None,
                                "topic_title": topic.title if topic else None,
                                "extraction_method": method,
                            },
                        )
                    )

            if chunk_objects:
                ContentChunk.objects.bulk_create(chunk_objects, batch_size=200)
                chunks_created = len(chunk_objects)

            notes: list[str] = [
                f"Extracted {page_count} PDF pages and {chunks_created} retrieval chunks.",
            ]
            if is_reb_s4:
                notes.append(
                    "Mapped 10 target Senior 4 Core Mathematics chapters from REB S4 Student's Book."
                )
            if ocr_pages_count:
                notes.append(f"Applied Tesseract OCR on {ocr_pages_count} low-text pages.")
            if needs_ocr_pages_count:
                notes.append(
                    f"{needs_ocr_pages_count} page(s) have minimal embedded text and need Tesseract OCR "
                    "(tesseract binary not found on server PATH)."
                )

            doc.page_count = page_count
            doc.ocr_pages_count = ocr_pages_count
            doc.needs_ocr_pages_count = needs_ocr_pages_count
            doc.status = CurriculumDocument.Status.PROCESSED
            doc.processing_notes = " ".join(notes)
            doc.processed_at = timezone.now()
            doc.save()

    finally:
        fitz_doc.close()
        plumber_doc.close()

    return {
        "document_id": doc.pk,
        "page_count": doc.page_count,
        "chunks_created": chunks_created,
        "ocr_pages_count": ocr_pages_count,
        "needs_ocr_pages_count": needs_ocr_pages_count,
        "notes": doc.processing_notes,
    }

