import { apiFetch, getStoredTokens } from "./api";
import type { Language } from "../types/auth";
import type {
  TutorCitation,
  TutorConfigStatus,
  TutorFeedbackItem,
  TutorMessageItem,
  TutorMode,
  TutorSessionItem,
} from "../types/tutor";

interface Paginated<T> {
  count: number;
  results: T[];
}

export interface TutorAskResponse {
  session_id: number;
  student_message: TutorMessageItem;
  tutor_message: TutorMessageItem;
}

export class TutorUnconfiguredError extends Error {
  provider: string;
  model: string;
  retrievedCitations: TutorCitation[];
  sessionId?: number;

  constructor(
    message: string,
    provider: string,
    model: string,
    retrievedCitations: TutorCitation[],
    sessionId?: number
  ) {
    super(message);
    this.provider = provider;
    this.model = model;
    this.retrievedCitations = retrievedCitations;
    this.sessionId = sessionId;
  }
}

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") || "/api";

export const tutorApi = {
  getConfig: () => apiFetch<TutorConfigStatus>("/tutor/config/", { method: "GET" }),

  listSessions: () =>
    apiFetch<Paginated<TutorSessionItem>>("/tutor/sessions/", { method: "GET" }),

  getSession: (id: number) =>
    apiFetch<TutorSessionItem>(`/tutor/sessions/${id}/`, { method: "GET" }),

  deleteSession: (id: number) =>
    apiFetch<void>(`/tutor/sessions/${id}/`, { method: "DELETE" }),

  async ask(payload: {
    session_id?: number | null;
    chapter_id?: number | null;
    topic_id?: number | null;
    language: Language;
    mode: TutorMode;
    question: string;
    student_attempt?: string;
    reveal_answer?: boolean;
  }): Promise<TutorAskResponse> {
    const { access } = getStoredTokens();
    const res = await fetch(`${API_BASE_URL}/tutor/ask/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
      },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (res.status === 503) {
      throw new TutorUnconfiguredError(
        data.detail || "AI provider is not configured.",
        data.provider || "gemini",
        data.model || "",
        data.retrieved_citations || [],
        data.session_id
      );
    }
    if (!res.ok) {
      throw new Error(data.detail || "Tutor request failed.");
    }
    return data as TutorAskResponse;
  },

  submitFeedback: (payload: {
    message: number;
    rating: "helpful" | "needs_review" | "incorrect";
    comment?: string;
  }) =>
    apiFetch<TutorFeedbackItem>("/tutor/feedback/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listFeedback: () =>
    apiFetch<Paginated<TutorFeedbackItem>>("/tutor/feedback/", { method: "GET" }),
};
