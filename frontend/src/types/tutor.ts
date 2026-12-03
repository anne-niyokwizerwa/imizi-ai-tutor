export interface TutorProviderMeta {
  model: string;
  configured: boolean;
  type: string;
}

export interface TutorConfigStatus {
  active_provider: string;
  active_model: string;
  active_configured: boolean;
  providers: Record<string, TutorProviderMeta>;
}

export interface TutorCitation {
  document_title: string;
  book_page: string;
  pdf_page: number | null;
  chapter_number: number | null;
  chapter_title: string;
  topic_code: string;
  topic_title: string;
  score: number;
  excerpt: string;
}

export interface TutorStructuredPayload {
  abstained: boolean;
  safety_blocked: boolean;
  pedagogical_stage: "hint" | "guided_step" | "full_explanation" | "abstention" | "safety_redirect";
  hint: string;
  explanation: string;
  steps: string[];
  final_answer: string;
  ask_learner_prompt: string;
  practice_question: string;
  citations: TutorCitation[];
  suggested_followups: string[];
  teacher_check_notice: string;
  provider?: string;
  model?: string;
  latency_ms?: number;
}

export type TutorMode = "hint" | "check_mistake" | "explain" | "practice";

export interface TutorMessageItem {
  id: number;
  session: number;
  sender: "student" | "tutor";
  mode: TutorMode;
  content: string;
  student_attempt: string;
  structured_payload: TutorStructuredPayload | Record<string, never>;
  created_at: string;
}

export interface TutorSessionItem {
  id: number;
  title: string;
  chapter: number | null;
  chapter_title: string;
  topic: number | null;
  topic_title: string;
  language: "en" | "rw";
  messages_count: number;
  created_at: string;
  updated_at: string;
  messages?: TutorMessageItem[];
}

export interface TutorFeedbackItem {
  id: number;
  message: number;
  message_excerpt: string;
  username: string;
  rating: "helpful" | "needs_review" | "incorrect";
  comment: string;
  created_at: string;
}
