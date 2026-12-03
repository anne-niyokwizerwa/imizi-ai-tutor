export interface ChapterProgressSummary {
  chapter_id: number;
  number: number;
  title: string;
  book_page_start: number | null;
  book_page_end: number | null;
  total_topics: number;
  completed_topics: number;
  percentage: number;
}

export interface RecentTopicItem {
  chapter_id: number;
  chapter_number: number;
  chapter_title: string;
  topic_id: number;
  topic_code: string;
  topic_title: string;
  completed: boolean;
  last_accessed_at: string;
}

export interface ContinueLearningTarget {
  chapter_id: number;
  chapter_title: string;
  topic_id: number;
  topic_code: string;
  topic_title: string;
}

export interface LearningDashboardData {
  total_topics: number;
  completed_topics_count: number;
  overall_percentage: number;
  continue_learning: ContinueLearningTarget | null;
  recently_studied: RecentTopicItem[];
  chapters: ChapterProgressSummary[];
}

export interface StudyTopicItem {
  id: number;
  code: string;
  title: string;
  order: number;
  book_page_start: number | null;
  book_page_end: number | null;
  completed: boolean;
}

export interface StudyExtractedSection {
  document_title: string;
  book_page: string;
  pdf_page: number;
  topic_id: number | null;
  topic_code: string;
  topic_title: string;
  heading?: string;
  content?: string;
  markdown?: string;
  cleaned_text?: string;
  tables_markdown?: string;
  extraction_method?: string;
  id?: number;
}

export interface ChapterStudyPack {
  chapter: {
    id: number;
    number: number;
    reb_unit_number: number | null;
    title: string;
    slug: string;
    document_title: string;
    book_page_start: number | null;
    book_page_end: number | null;
    pdf_page_start: number | null;
    pdf_page_end: number | null;
    total_topics: number;
    completed_topics: number;
  };
  topics: StudyTopicItem[];
  key_notes: StudyExtractedSection[];
  examples: StudyExtractedSection[];
  exercises: StudyExtractedSection[];
  tables: StudyExtractedSection[];
  pages: StudyExtractedSection[];
  saved_offline_at?: string;
}

export interface TeacherStudentProgressRow {
  id: number;
  username: string;
  display_name: string;
  preferred_language: "en" | "rw";
  completed_topics: number;
  studied_topics: number;
  total_topics: number;
  percentage: number;
  last_studied_at: string | null;
}
