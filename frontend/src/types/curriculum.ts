export interface TopicItem {
  id: number;
  chapter: number;
  code: string;
  title: string;
  order: number;
  book_page_start: number | null;
  book_page_end: number | null;
  extracted_summary: string;
}

export interface ChapterItem {
  id: number;
  number: number;
  reb_unit_number: number | null;
  title: string;
  slug: string;
  description: string;
  document: number | null;
  document_title: string;
  book_page_start: number | null;
  book_page_end: number | null;
  pdf_page_start: number | null;
  pdf_page_end: number | null;
  is_target_s4: boolean;
  extracted_pages_count: number;
  topics: TopicItem[];
}

export interface CurriculumDocumentItem {
  id: number;
  title: string;
  subject: string;
  source_type: "reb_textbook" | "syllabus" | "teacher_resource";
  original_filename: string;
  page_count: number;
  ocr_pages_count: number;
  needs_ocr_pages_count: number;
  status: "pending" | "processing" | "processed" | "failed";
  processing_notes: string;
  uploaded_by_username: string;
  chunks_count: number;
  created_at: string;
  processed_at: string | null;
}

export interface DocumentPageItem {
  id: number;
  document: number;
  document_title: string;
  pdf_page_number: number;
  book_page_label: string;
  chapter: number | null;
  chapter_title: string;
  topic: number | null;
  topic_code: string;
  topic_title: string;
  cleaned_text: string;
  tables_markdown: string;
  extraction_method: "text" | "text_tables" | "ocr" | "needs_ocr";
  char_count: number;
}

export interface ChunkSearchResult {
  id: number;
  document: number;
  page: number;
  chapter: number | null;
  topic: number | null;
  chunk_index: number;
  content: string;
  metadata: {
    document_title?: string;
    original_filename?: string;
    pdf_page?: number;
    book_page?: string;
    chapter_number?: number | null;
    chapter_title?: string | null;
    topic_code?: string | null;
    topic_title?: string | null;
    extraction_method?: string;
  };
}

