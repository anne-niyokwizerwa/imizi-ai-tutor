import { apiFetch } from "./api";
import type {
  ChapterItem,
  ChunkSearchResult,
  CurriculumDocumentItem,
  DocumentPageItem,
} from "../types/curriculum";

interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export const curriculumApi = {
  listChapters: (query = "") => {
    const qs = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
    return apiFetch<Paginated<ChapterItem>>(`/curriculum/chapters/${qs}`, { method: "GET" });
  },

  getChapter: (id: number) =>
    apiFetch<ChapterItem>(`/curriculum/chapters/${id}/`, { method: "GET" }),

  getChapterPages: (chapterId: number, page = 1) =>
    apiFetch<Paginated<DocumentPageItem>>(
      `/curriculum/chapters/${chapterId}/pages/?page=${page}`,
      { method: "GET" }
    ),

  searchChunks: (query: string, chapterId?: number) => {
    const params = new URLSearchParams({ q: query });
    if (chapterId) params.set("chapter", String(chapterId));
    return apiFetch<Paginated<ChunkSearchResult>>(
      `/curriculum/search/?${params.toString()}`,
      { method: "GET" }
    );
  },

  listDocuments: () =>
    apiFetch<Paginated<CurriculumDocumentItem>>("/curriculum/documents/", {
      method: "GET",
    }),

  uploadDocument: (formData: FormData) =>
    apiFetch<CurriculumDocumentItem>("/curriculum/documents/", {
      method: "POST",
      body: formData,
    }),

  processDocument: (docId: number, forceOcr = false) =>
    apiFetch<{ document: CurriculumDocumentItem; summary: Record<string, unknown> }>(
      `/curriculum/documents/${docId}/process/`,
      {
        method: "POST",
        body: JSON.stringify({ force_ocr: forceOcr }),
      }
    ),
};

