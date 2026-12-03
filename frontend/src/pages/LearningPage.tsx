import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  BookOpen,
  Bot,
  CheckCircle2,
  Circle,
  Download,
  FileText,
  HelpCircle,
  Lightbulb,
  Table2,
  Trash2,
} from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { learningApi } from "../services/learningApi";
import {
  getOfflineChapter,
  listOfflineChapters,
  MAX_OFFLINE_CHAPTERS,
  removeOfflineChapter,
  saveOfflineChapter,
} from "../services/offlineStorage";
import type { ChapterStudyPack } from "../types/learning";

type StudyTab = "notes" | "examples" | "exercises" | "tables" | "pages";

export function LearningPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const [searchParams] = useSearchParams();
  const touchTopic = searchParams.get("topic");
  const { language } = useLanguage();
  const isOnline = useOnlineStatus();

  const numericId = Number(chapterId);
  const [pack, setPack] = useState<ChapterStudyPack | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadedFromOffline, setLoadedFromOffline] = useState(false);
  const [isSavedOffline, setIsSavedOffline] = useState(false);
  const [offlineCount, setOfflineCount] = useState(0);
  const [activeTab, setActiveTab] = useState<StudyTab>("notes");
  const [error, setError] = useState<string | null>(null);
  const [savingMsg, setSavingMsg] = useState<string | null>(null);

  const refreshOfflineState = useCallback(async () => {
    try {
      const saved = await listOfflineChapters();
      setOfflineCount(saved.length);
      setIsSavedOffline(saved.some((item) => item.chapter.id === numericId));
    } catch {
      // IndexedDB unavailable
    }
  }, [numericId]);

  const loadStudyPack = useCallback(async () => {
    if (!numericId) return;
    setLoading(true);
    setError(null);
    setLoadedFromOffline(false);

    try {
      if (isOnline) {
        const data = await learningApi.getChapterStudyPack(
          numericId,
          touchTopic ? Number(touchTopic) : undefined
        );
        setPack(data);
        setLoadedFromOffline(false);
      } else {
        const cached = await getOfflineChapter(numericId);
        if (cached) {
          setPack(cached);
          setLoadedFromOffline(true);
        } else {
          setError(
            language === "rw"
              ? "Uri hanze y'umurongo kandi iki gice ntikirabikwa ku gikoresho cyawe."
              : "You are offline and this chapter has not been downloaded for offline study yet."
          );
        }
      }
    } catch {
      const cached = await getOfflineChapter(numericId);
      if (cached) {
        setPack(cached);
        setLoadedFromOffline(true);
      } else {
        setError("Failed to load chapter study materials.");
      }
    } finally {
      setLoading(false);
    }
  }, [isOnline, language, numericId, touchTopic]);

  useEffect(() => {
    loadStudyPack();
    refreshOfflineState();
  }, [loadStudyPack, refreshOfflineState]);

  const handleToggleTopicComplete = async (topicId: number, nextCompleted: boolean) => {
    if (!isOnline) {
      setSavingMsg(
        language === "rw"
          ? "Kubika aho ugeze bisaba murandasi."
          : "Internet connection is required to sync topic completion."
      );
      return;
    }
    try {
      await learningApi.updateTopicProgress(topicId, nextCompleted);
      setPack((prev) => {
        if (!prev) return prev;
        const topics = prev.topics.map((t) =>
          t.id === topicId ? { ...t, completed: nextCompleted } : t
        );
        const completedCount = topics.filter((t) => t.completed).length;
        return {
          ...prev,
          topics,
          chapter: { ...prev.chapter, completed_topics: completedCount },
        };
      });
    } catch {
      setError("Failed to update topic progress.");
    }
  };

  const handleToggleOfflineSave = async () => {
    if (!pack) return;
    setSavingMsg(null);
    setError(null);
    try {
      if (isSavedOffline) {
        await removeOfflineChapter(pack.chapter.id);
        setSavingMsg(
          language === "rw"
            ? "Igice cyakuwe mu bubiko bwo hanze y'umurongo."
            : "Removed chapter from offline storage."
        );
      } else {
        await saveOfflineChapter(pack);
        setSavingMsg(
          language === "rw"
            ? "Igice cyabitswe ngo ukisome nta murandasi."
            : "Saved chapter for offline study!"
        );
      }
      await refreshOfflineState();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Offline storage update failed.");
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 text-center text-sm text-slate-500">
        {language === "rw" ? "Gutegura amasomo..." : "Loading chapter learning materials..."}
      </div>
    );
  }

  if (error && !pack) {
    return (
      <div className="mx-auto max-w-4xl space-y-4 px-4 py-10">
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
          {error}
        </div>
        <Link
          to="/student-dashboard"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-imizi-700"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Dashboard
        </Link>
      </div>
    );
  }

  if (!pack) return null;

  const tabs: { id: StudyTab; label: string; count: number; icon: typeof Lightbulb }[] = [
    { id: "notes", label: language === "rw" ? "Ibisobanuro" : "Definitions & Notes", count: pack.key_notes.length, icon: Lightbulb },
    { id: "examples", label: language === "rw" ? "Ingero" : "Examples", count: pack.examples.length, icon: BookOpen },
    { id: "exercises", label: language === "rw" ? "Imyitozo" : "Practice Questions", count: pack.exercises.length, icon: HelpCircle },
    { id: "tables", label: language === "rw" ? "Imbonerahamwe" : "Tables", count: pack.tables.length, icon: Table2 },
    { id: "pages", label: language === "rw" ? "Amapaji yose" : "Full Book Pages", count: pack.pages.length, icon: FileText },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/chapters"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-imizi-700"
        >
          <ArrowLeft className="h-4 w-4" />
          {language === "rw" ? "Subira ku bice" : "Back to Chapters"}
        </Link>

        <div className="flex flex-wrap items-center gap-2">
          {loadedFromOffline && (
            <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
              Loaded from Offline Cache
            </span>
          )}
          <button
            type="button"
            onClick={handleToggleOfflineSave}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
              isSavedOffline
                ? "border border-slate-300 bg-white text-slate-700 hover:bg-red-50 hover:text-red-700"
                : "bg-sky-600 text-white hover:bg-sky-700"
            }`}
          >
            {isSavedOffline ? <Trash2 className="h-3.5 w-3.5" /> : <Download className="h-3.5 w-3.5" />}
            {isSavedOffline
              ? `Saved Offline (${offlineCount}/${MAX_OFFLINE_CHAPTERS})`
              : `Save Offline (${offlineCount}/${MAX_OFFLINE_CHAPTERS})`}
          </button>

          {isOnline ? (
            <Link
              to={`/tutor?chapter=${pack.chapter.id}`}
              className="inline-flex items-center gap-1.5 rounded-xl bg-imizi-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-imizi-700"
            >
              <Bot className="h-3.5 w-3.5" />
              {language === "rw" ? "Baza AI Tutor" : "Ask AI Tutor"}
            </Link>
          ) : (
            <span className="rounded-xl border border-slate-200 bg-slate-100 px-3 py-2 text-xs text-slate-500">
              AI Tutor requires internet
            </span>
          )}
        </div>
      </div>

      {savingMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          {savingMsg}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-800">
          {error}
        </div>
      )}

      {/* Chapter Header + Topic Completion */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <span className="inline-block rounded-md bg-imizi-50 px-2.5 py-0.5 text-xs font-semibold text-imizi-700">
              Chapter {pack.chapter.number}
              {pack.chapter.reb_unit_number ? ` • REB Unit ${pack.chapter.reb_unit_number}` : ""}
            </span>
            <h1 className="mt-2 text-2xl font-bold text-slate-900">{pack.chapter.title}</h1>
            <p className="mt-1 text-xs text-slate-500">
              Source: {pack.chapter.document_title || "REB Senior 4 Mathematics Student's Book"} •
              Book pp. {pack.chapter.book_page_start}–{pack.chapter.book_page_end} (PDF pp.{" "}
              {pack.chapter.pdf_page_start}–{pack.chapter.pdf_page_end})
            </p>
          </div>
          <div className="text-right text-xs font-semibold text-imizi-700">
            {pack.chapter.completed_topics} / {pack.chapter.total_topics} Topics Completed
          </div>
        </div>

        <div className="mt-5 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {pack.topics.map((topic) => (
            <button
              key={topic.id}
              type="button"
              onClick={() => handleToggleTopicComplete(topic.id, !topic.completed)}
              className={`flex items-center justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-left text-xs transition ${
                topic.completed
                  ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                  : "border-slate-200 bg-slate-50 text-slate-800 hover:border-imizi-600"
              }`}
            >
              <div className="flex items-center gap-2">
                {topic.completed ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                ) : (
                  <Circle className="h-4 w-4 shrink-0 text-slate-400" />
                )}
                <span>
                  <strong>{topic.code}</strong> {topic.title}
                </span>
              </div>
              {topic.book_page_start && (
                <span className="shrink-0 text-[11px] text-slate-500">p.{topic.book_page_start}</span>
              )}
            </button>
          ))}
        </div>
      </section>

      {/* Study Sections */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-4">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  activeTab === tab.id
                    ? "bg-imizi-600 text-white shadow-sm"
                    : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {tab.label} ({tab.count})
              </button>
            );
          })}
        </div>

        <div className="mt-5 space-y-4">
          {activeTab === "notes" &&
            (pack.key_notes.length === 0 ? (
              <p className="text-sm text-slate-500">
                No labeled Definition/Theorem blocks were detected; inspect Full Book Pages tab for verbatim textbook content.
              </p>
            ) : (
              pack.key_notes.map((item, idx) => (
                <article key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex flex-wrap justify-between gap-2 text-xs font-semibold text-imizi-700">
                    <span>{item.heading}</span>
                    <span>
                      {item.document_title} • Book p. {item.book_page} (PDF p. {item.pdf_page})
                    </span>
                  </div>
                  <pre className="mt-2 whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                    {item.content}
                  </pre>
                </article>
              ))
            ))}

          {activeTab === "examples" &&
            (pack.examples.length === 0 ? (
              <p className="text-sm text-slate-500">
                No numbered Example headings detected; see Full Book Pages tab for all worked content.
              </p>
            ) : (
              pack.examples.map((item, idx) => (
                <article key={idx} className="rounded-xl border border-sky-200 bg-sky-50/50 p-4">
                  <div className="flex flex-wrap justify-between gap-2 text-xs font-semibold text-sky-900">
                    <span>{item.heading}</span>
                    <span>
                      Book p. {item.book_page} (PDF p. {item.pdf_page})
                    </span>
                  </div>
                  <pre className="mt-2 whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                    {item.content}
                  </pre>
                </article>
              ))
            ))}

          {activeTab === "exercises" &&
            (pack.exercises.length === 0 ? (
              <p className="text-sm text-slate-500">
                No numbered Exercise blocks detected; inspect Full Book Pages for unit exercises.
              </p>
            ) : (
              pack.exercises.map((item, idx) => (
                <article
                  key={idx}
                  className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4"
                >
                  <div className="flex flex-wrap justify-between gap-2 text-xs font-semibold text-indigo-900">
                    <span>{item.heading}</span>
                    <span>
                      Book p. {item.book_page} (PDF p. {item.pdf_page})
                    </span>
                  </div>
                  <pre className="mt-2 whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                    {item.content}
                  </pre>
                </article>
              ))
            ))}

          {activeTab === "tables" &&
            (pack.tables.length === 0 ? (
              <p className="text-sm text-slate-500">No structured tables extracted in this chapter.</p>
            ) : (
              pack.tables.map((item, idx) => (
                <article key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-semibold text-imizi-700">
                    Book p. {item.book_page} (PDF p. {item.pdf_page}) • {item.topic_code}{" "}
                    {item.topic_title}
                  </div>
                  <pre className="mt-2 overflow-x-auto rounded-lg bg-white p-3 font-mono text-xs text-slate-800">
                    {item.markdown}
                  </pre>
                </article>
              ))
            ))}

          {activeTab === "pages" &&
            pack.pages.map((p, idx) => (
              <article key={idx} className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex flex-wrap justify-between gap-2 text-xs font-semibold text-imizi-700">
                  <span>
                    Book p. {p.book_page} (PDF p. {p.pdf_page})
                    {p.topic_title ? ` • ${p.topic_code} ${p.topic_title}` : ""}
                  </span>
                  <span className="text-slate-500">{p.extraction_method}</span>
                </div>
                <pre className="mt-2 whitespace-pre-wrap font-sans text-xs leading-relaxed text-slate-800">
                  {p.cleaned_text}
                </pre>
                {p.tables_markdown && (
                  <pre className="mt-2 overflow-x-auto rounded-lg bg-white p-3 font-mono text-xs text-slate-800">
                    {p.tables_markdown}
                  </pre>
                )}
              </article>
            ))}
        </div>
      </section>
    </div>
  );
}
