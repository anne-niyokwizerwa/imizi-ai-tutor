import { useEffect, useState } from "react";
import {
  ArrowRight,
  BookOpen,
  Bot,
  CheckCircle2,
  Clock,
  Download,
  Globe,
  HardDrive,
  Play,
} from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { learningApi } from "../services/learningApi";
import { listOfflineChapters, MAX_OFFLINE_CHAPTERS } from "../services/offlineStorage";
import type { ChapterStudyPack, LearningDashboardData } from "../types/learning";

export function StudentDashboard() {
  const { user, switchLanguage } = useAuth();
  const { language, t } = useLanguage();
  const isOnline = useOnlineStatus();

  const [dashboard, setDashboard] = useState<LearningDashboardData | null>(null);
  const [offlineChapters, setOfflineChapters] = useState<ChapterStudyPack[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      const [offlineList] = await Promise.all([
        listOfflineChapters().catch(() => [] as ChapterStudyPack[]),
      ]);
      if (active) setOfflineChapters(offlineList);

      try {
        const dash = await learningApi.getDashboard();
        if (active) setDashboard(dash);
      } catch {
        if (active) setDashboard(null);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const continueTarget = dashboard?.continue_learning;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      {/* Welcome & Quick Actions */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {t("studentWelcome")}, {user?.display_name}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {t("studentSubtitle")} • {user?.grade_level || "S4"}
            </p>
          </div>
          <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700">
            <Globe className="h-4 w-4 text-imizi-600" />
            <span>{t("preferredLangLabel")}:</span>
            <button
              type="button"
              onClick={() => switchLanguage(language === "en" ? "rw" : "en")}
              className="rounded-lg bg-imizi-600 px-2.5 py-1 font-semibold text-white hover:bg-imizi-700"
            >
              {language === "en" ? "English → RW" : "Ikinyarwanda → EN"}
            </button>
          </div>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {/* Progress Card */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-600">
              <span>{language === "rw" ? "Aho ugeze wiga" : "Learning Progress"}</span>
              <span className="text-imizi-700">
                {dashboard ? `${dashboard.overall_percentage}%` : "—"}
              </span>
            </div>
            <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-imizi-600 transition-all"
                style={{ width: `${dashboard?.overall_percentage ?? 0}%` }}
              />
            </div>
            <p className="mt-2 text-xs text-slate-500">
              {dashboard
                ? `${dashboard.completed_topics_count} / ${dashboard.total_topics} topics completed`
                : loading
                ? "Loading progress..."
                : "Offline mode — connect to sync progress"}
            </p>
          </div>

          {/* Continue Learning CTA */}
          <div className="flex flex-col justify-between rounded-xl border border-emerald-200 bg-imizi-50/70 p-4">
            <div>
              <span className="text-xs font-semibold text-imizi-700">
                {language === "rw" ? "Komeza Kwiga" : "Continue Learning"}
              </span>
              <p className="mt-1 text-sm font-bold text-slate-900">
                {continueTarget
                  ? `${continueTarget.topic_code} ${continueTarget.topic_title}`
                  : language === "rw"
                  ? "Fungura ibice by'Imibare"
                  : "Explore S4 Mathematics Chapters"}
              </p>
            </div>
            <Link
              to={
                continueTarget
                  ? `/learn/${continueTarget.chapter_id}?topic=${continueTarget.topic_id}`
                  : "/chapters"
              }
              className="mt-3 inline-flex w-fit items-center gap-1.5 rounded-lg bg-imizi-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-imizi-700"
            >
              <Play className="h-3.5 w-3.5" />
              {language === "rw" ? "Komeza" : "Continue Learning"}
            </Link>
          </div>

          {/* Ask AI Tutor CTA */}
          <div className="flex flex-col justify-between rounded-xl border border-sky-200 bg-sky-50/70 p-4">
            <div>
              <span className="text-xs font-semibold text-sky-800">
                {language === "rw" ? "Umwarimu wa AI" : "Bilingual AI Tutor"}
              </span>
              <p className="mt-1 text-xs text-slate-700">
                {isOnline
                  ? language === "rw"
                    ? "Baza ikibazo mu Cyongereza cyangwa mu Kinyarwanda."
                    : "Get step-by-step hints grounded in your REB textbook."
                  : language === "rw"
                  ? "Umwarimu wa AI akenera murandasi."
                  : "AI Tutor requires an internet connection."}
              </p>
            </div>
            <Link
              to="/tutor"
              className={`mt-3 inline-flex w-fit items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold ${
                isOnline
                  ? "bg-sky-700 text-white hover:bg-sky-800"
                  : "border border-slate-300 bg-white text-slate-500"
              }`}
            >
              <Bot className="h-3.5 w-3.5" />
              {language === "rw" ? "Baza AI Tutor" : "Ask AI Tutor"}
            </Link>
          </div>
        </div>
      </section>

      {/* Offline Downloaded Chapters */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <HardDrive className="h-5 w-5 text-sky-600" />
            <h2 className="text-lg font-bold text-slate-900">
              {language === "rw" ? "Ibice byabitswe (Nta murandasi)" : "Downloaded Offline Chapters"}
            </h2>
          </div>
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
            {offlineChapters.length} / {MAX_OFFLINE_CHAPTERS} saved offline
          </span>
        </div>

        {offlineChapters.length === 0 ? (
          <p className="mt-2 text-xs text-slate-500">
            {language === "rw"
              ? "Nta gice urabika kuri telefoni cyangwa mudasobwa yawe. Fungura igice ukande 'Save Offline'."
              : "No chapters downloaded yet. Open any chapter and click 'Save Offline' to read it without internet."}
          </p>
        ) : (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {offlineChapters.map((item) => (
              <Link
                key={item.chapter.id}
                to={`/learn/${item.chapter.id}`}
                className="flex items-center justify-between rounded-xl border border-sky-200 bg-sky-50/50 px-4 py-3 text-xs transition hover:border-sky-500"
              >
                <div>
                  <span className="block font-bold text-slate-900">
                    {item.chapter.number}. {item.chapter.title}
                  </span>
                  <span className="text-slate-600">
                    {item.pages.length} pages cached offline
                  </span>
                </div>
                <Download className="h-4 w-4 text-sky-700" />
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Recently Studied Topics */}
      {dashboard && dashboard.recently_studied.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <Clock className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">
              {language === "rw" ? "Amasomo wize vuba" : "Recently Studied Topics"}
            </h2>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {dashboard.recently_studied.map((item) => (
              <Link
                key={item.topic_id}
                to={`/learn/${item.chapter_id}?topic=${item.topic_id}`}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs hover:border-imizi-600"
              >
                <div>
                  <span className="block font-semibold text-slate-900">
                    {item.topic_code} {item.topic_title}
                  </span>
                  <span className="text-slate-500">{item.chapter_title}</span>
                </div>
                {item.completed ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                ) : (
                  <ArrowRight className="h-4 w-4 text-slate-400" />
                )}
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* All Chapters Progress */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">{t("chaptersPreviewTitle")}</h2>
          </div>
          <Link
            to="/chapters"
            className="inline-flex items-center gap-1 text-xs font-semibold text-imizi-700 hover:underline"
          >
            {language === "rw" ? "Reba ibice byose" : "Browse All & Search"}
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {dashboard?.chapters.map((ch) => (
            <Link
              key={ch.chapter_id}
              to={`/learn/${ch.chapter_id}`}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 transition hover:border-imizi-600 hover:bg-imizi-50/30"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-bold text-slate-900">
                  {ch.number}. {ch.title}
                </span>
                <span className="text-xs font-semibold text-imizi-700">{ch.percentage}%</span>
              </div>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-imizi-600"
                  style={{ width: `${ch.percentage}%` }}
                />
              </div>
              <p className="mt-1.5 text-[11px] text-slate-500">
                {ch.completed_topics} / {ch.total_topics} topics
                {ch.book_page_start && ch.book_page_end
                  ? ` • Book pp. ${ch.book_page_start}–${ch.book_page_end}`
                  : ""}
              </p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
