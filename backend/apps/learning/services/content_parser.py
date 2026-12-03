"""Extract verbatim definitions, examples, exercises, and tables from verified DocumentPage text."""
import re
from typing import Any

from apps.curriculum.models import Chapter, DocumentPage


EXAMPLE_RE = re.compile(r"^(Example\s+\d+(?:\.\d+)?)\b", re.IGNORECASE)
EXERCISE_RE = re.compile(
    r"^(Exercise\s+\d+(?:\.\d+)?|Application\s+activity\s+\d+(?:\.\d+)?|Activity\s+\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)
NOTE_RE = re.compile(
    r"^(Definition|Theorem|Property|Note|Notice|Key\s+unit\s+competence)\b",
    re.IGNORECASE,
)


def _split_blocks(text: str) -> list[str]:
    if not text:
        return []
    blocks: list[str] = []
    current: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if current:
                blocks.append("\n".join(current))
                current = []
            continue
        if EXAMPLE_RE.match(line) or EXERCISE_RE.match(line) or NOTE_RE.match(line):
            if current:
                blocks.append("\n".join(current))
                current = []
        current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def build_chapter_study_pack(chapter: Chapter, completed_topic_ids: set[int]) -> dict[str, Any]:
    """Assemble grounded explanations, formulas/notes, tables, examples, and practice exercises."""
    pages = list(
        DocumentPage.objects.select_related("document", "topic")
        .filter(chapter=chapter)
        .order_by("pdf_page_number")
    )
    topics = list(chapter.topics.all().order_by("order"))

    examples: list[dict[str, Any]] = []
    exercises: list[dict[str, Any]] = []
    key_notes: list[dict[str, Any]] = []
    tables: list[dict[str, Any]] = []
    serialized_pages: list[dict[str, Any]] = []

    for page in pages:
        doc_title = page.document.title if page.document else ""
        citation = {
            "document_title": doc_title,
            "book_page": page.book_page_label or str(page.pdf_page_number),
            "pdf_page": page.pdf_page_number,
            "topic_id": page.topic_id,
            "topic_code": page.topic.code if page.topic else "",
            "topic_title": page.topic.title if page.topic else "",
        }
        serialized_pages.append(
            {
                "id": page.id,
                **citation,
                "cleaned_text": page.cleaned_text,
                "tables_markdown": page.tables_markdown,
                "extraction_method": page.extraction_method,
            }
        )

        if page.tables_markdown:
            tables.append({**citation, "markdown": page.tables_markdown})

        for block in _split_blocks(page.cleaned_text):
            if len(block) < 25:
                continue
            first_line = block.splitlines()[0].strip()
            if EXAMPLE_RE.match(first_line):
                examples.append({**citation, "heading": first_line, "content": block})
            elif EXERCISE_RE.match(first_line):
                exercises.append({**citation, "heading": first_line, "content": block})
            elif NOTE_RE.match(first_line):
                key_notes.append({**citation, "heading": first_line, "content": block})

    topic_items = [
        {
            "id": t.id,
            "code": t.code,
            "title": t.title,
            "order": t.order,
            "book_page_start": t.book_page_start,
            "book_page_end": t.book_page_end,
            "completed": t.id in completed_topic_ids,
        }
        for t in topics
    ]

    completed_count = sum(1 for item in topic_items if item["completed"])
    return {
        "chapter": {
            "id": chapter.id,
            "number": chapter.number,
            "reb_unit_number": chapter.reb_unit_number,
            "title": chapter.title,
            "slug": chapter.slug,
            "document_title": chapter.document.title if chapter.document else "",
            "book_page_start": chapter.book_page_start,
            "book_page_end": chapter.book_page_end,
            "pdf_page_start": chapter.pdf_page_start,
            "pdf_page_end": chapter.pdf_page_end,
            "total_topics": len(topic_items),
            "completed_topics": completed_count,
        },
        "topics": topic_items,
        "key_notes": key_notes[:30],
        "examples": examples[:25],
        "exercises": exercises[:30],
        "tables": tables[:20],
        "pages": serialized_pages,
    }
