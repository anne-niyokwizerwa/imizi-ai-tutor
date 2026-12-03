import { useCallback, useEffect, useState } from "react";
import { BookOpen, Bot, ChevronLeft, ChevronRight, FileText, Search } from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";
import { ApiError } from "../services/api";
import { curriculumApi } from "../services/curriculumApi";
import type { ChapterItem, DocumentPageItem } from "../types/curriculum";

export function ChaptersPage() {
  const { language } = useLanguage();
  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedChapter, setSelectedChapter] = useState<ChapterItem | null>(null);
  const [pages, setPages] = useState<DocumentPageItem[]>([]);
  const [pagesLoading, setPagesLoading] = useState(false);
  const [pageIndex, setPageIndex] = useState(1);
  const [totalPagesCount, setTotalPagesCount] = useState(0);

  const loadChapters = useCallback(async (q = "") => {
    setLoading(true);
    setError(null);
    try {
      const res = await curriculumApi.listChapters(q);
      setChapters(res.results);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load chapters.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadChapters();
  }, [loadChapters]);

  const openChapter = async (chapter: ChapterItem, pageNum = 1) => {
    setSelectedChapter(chapter);
    setPagesLoading(true);
    setPageIndex(pageNum);
    try {
      const res = await curriculumApi.getChapterPages(chapter.id, pageNum);
      setPages(res.results);
      setTotalPagesCount(res.count);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load chapter pages.");
    } finally {
      setPagesLoading(false);
    }
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadChapters(searchQuery);
  };

  const hasNext = pageIndex * 20 < totalPagesCount;
  const hasPrev = pageIndex > 1;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {language === "rw"
                ? "Ibice by'Imibare mu Mwaka wa 4 (S4)"
                : "Senior 4 Core Mathematics Chapters"}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {language === "rw"
                ? "Ibice n'amasomo byavuye mu gitabo cyemewe cya REB cy'umunyeshuri wa S4."
                : "Chapters, topics, and verified page extracts from the uploaded REB Student's Book."}
            </p>
          </div>

          <form onSubmit={handleSearchSubmit} className="flex w-full gap-2 sm:w-auto">
            <div className="relative flex-1 sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={
                  language === "rw" ? "Shakisha igice cyangwa isomo..." : "Search chapter or topic..."
                }
                className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm"
              />
            </div>
            <button
              type="submit"
              className="rounded-xl bg-imizi-600 px-4 py-2 text-sm font-semibold text-white hover:bg-imizi-700"
            >
              {language === "rw" ? "Shakisha" : "Search"}
            </button>
          </form>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}
      </section>

      {loading ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          {language === "rw" ? "Gutegura ibice..." : "Loading curriculum chapters..."}
        </div>
      ) : chapters.length === 0 ? (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
          {language === "rw"
            ? "Nta gice kiraboneka. Umuyobozi agomba kubanza gushyiramo no gutunganya igitabo cya PDF."
            : "No processed curriculum chapters yet. Ask an Administrator to upload and process the REB S4 Mathematics PDF."}
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            {chapters.map((chapter) => {
              const isSelected = selectedChapter?.id === chapter.id;
              return (
                <div
                  key={chapter.id}
                  className={`rounded-2xl border bg-white p-5 shadow-sm transition ${
                    isSelected ? "border-imizi-600 ring-2 ring-imizi-100" : "border-slate-200"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="inline-block rounded-md bg-imizi-50 px-2 py-0.5 text-xs font-semibold text-imizi-700">
                        Chapter {chapter.number}
                        {chapter.reb_unit_number ? ` • REB Unit ${chapter.reb_unit_number}` : ""}
                      </span>
                      <h2 className="mt-1.5 text-base font-bold text-slate-900">
                        {chapter.title}
                      </h2>
                    </div>
                    {chapter.book_page_start && chapter.book_page_end && (
                      <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                        pp. {chapter.book_page_start}–{chapter.book_page_end}
                      </span>
                    )}
                  </div>

                  {chapter.topics.length > 0 && (
                    <ul className="mt-3 space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-600">
                      {chapter.topics.map((topic) => (
                        <li key={topic.id} className="flex justify-between gap-2">
                          <span>
                            <strong className="text-slate-800">{topic.code}</strong> {topic.title}
                          </span>
                          {topic.book_page_start && (
                            <span className="shrink-0 text-slate-400">p.{topic.book_page_start}</span>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs text-slate-500">
                      {chapter.extracted_pages_count} extracted pages
                    </span>
                    <div className="flex items-center gap-2">
                      <Link
                        to={`/learn/${chapter.id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-sky-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-700"
                      >
                        {language === "rw" ? "Iga Igice" : "Study"}
                      </Link>
                      <Link
                        to={`/tutor?chapter=${chapter.id}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-imizi-600 px-2.5 py-1.5 text-xs font-semibold text-imizi-700 hover:bg-imizi-50"
                      >
                        <Bot className="h-3.5 w-3.5" />
                        {language === "rw" ? "Baza AI" : "Ask AI"}
                      </Link>
                      <button
                        type="button"
                        onClick={() => openChapter(chapter, 1)}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-imizi-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-imizi-700"
                      >
                        <BookOpen className="h-3.5 w-3.5" />
                        {language === "rw" ? "Fungura amapaji" : "Inspect Pages"}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="lg:col-span-7">
            <div className="sticky top-20 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              {!selectedChapter ? (
                <div className="py-12 text-center text-sm text-slate-500">
                  <FileText className="mx-auto mb-3 h-8 w-8 text-slate-300" />
                  {language === "rw"
                    ? "Hitamo igice ibumoso kugira ngo urebe inyandiko zakuwe mu gitabo."
                    : "Select a chapter on the left to inspect extracted curriculum text, tables, and page citations."}
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-4">
                    <div>
                      <h2 className="text-lg font-bold text-slate-900">
                        {selectedChapter.title}
                      </h2>
                      <p className="text-xs text-slate-500">
                        {selectedChapter.document_title || "Curriculum Document"} •{" "}
                        {totalPagesCount} pages indexed
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={!hasPrev || pagesLoading}
                        onClick={() => openChapter(selectedChapter, pageIndex - 1)}
                        className="rounded-lg border border-slate-300 p-1.5 text-slate-700 disabled:opacity-40"
                        aria-label="Previous pages"
                      >
                        <ChevronLeft className="h-4 w-4" />
                      </button>
                      <span className="text-xs font-medium text-slate-600">
                        Page {pageIndex}
                      </span>
                      <button
                        type="button"
                        disabled={!hasNext || pagesLoading}
                        onClick={() => openChapter(selectedChapter, pageIndex + 1)}
                        className="rounded-lg border border-slate-300 p-1.5 text-slate-700 disabled:opacity-40"
                        aria-label="Next pages"
                      >
                        <ChevronRight className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  {pagesLoading ? (
                    <p className="py-8 text-center text-sm text-slate-500">Loading pages...</p>
                  ) : pages.length === 0 ? (
                    <p className="py-8 text-center text-sm text-slate-500">
                      No extracted pages found for this chapter yet.
                    </p>
                  ) : (
                    <div className="mt-4 max-h-[65vh] space-y-4 overflow-y-auto pr-1">
                      {pages.map((p) => (
                        <article
                          key={p.id}
                          className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <span className="font-semibold text-imizi-700">
                              Book p. {p.book_page_label} (PDF p. {p.pdf_page_number})
                              {p.topic_title ? ` • ${p.topic_code} ${p.topic_title}` : ""}
                            </span>
                            <span className="rounded bg-white px-2 py-0.5 text-[11px] font-medium text-slate-600">
                              {p.extraction_method}
                            </span>
                          </div>
                          <pre className="mt-2 whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                            {p.cleaned_text || "[Low embedded text — OCR required]"}
                          </pre>
                          {p.tables_markdown && (
                            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3">
                              <p className="text-[11px] font-semibold uppercase text-slate-500">
                                Extracted Table
                              </p>
                              <pre className="mt-1 overflow-x-auto font-mono text-xs text-slate-800">
                                {p.tables_markdown}
                              </pre>
                            </div>
                          )}
                        </article>
                      ))}
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

