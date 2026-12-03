import { useEffect, useState } from "react";
import { BookOpen, GraduationCap, Languages, MessageSquareWarning, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { useLanguage } from "../context/LanguageContext";
import { ApiError, authApi } from "../services/api";
import { curriculumApi } from "../services/curriculumApi";
import { learningApi } from "../services/learningApi";
import { tutorApi } from "../services/tutorApi";
import type { ClassroomOverview } from "../types/auth";
import type { CurriculumDocumentItem } from "../types/curriculum";
import type { TeacherStudentProgressRow } from "../types/learning";
import type { TutorFeedbackItem } from "../types/tutor";

export function TeacherDashboard() {
  const { t } = useLanguage();
  const [overview, setOverview] = useState<ClassroomOverview | null>(null);
  const [documents, setDocuments] = useState<CurriculumDocumentItem[]>([]);
  const [feedback, setFeedback] = useState<TutorFeedbackItem[]>([]);
  const [studentProgress, setStudentProgress] = useState<TeacherStudentProgressRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    Promise.all([
      authApi.classroomOverview(),
      curriculumApi.listDocuments(),
      tutorApi.listFeedback(),
      learningApi.getTeacherProgress(),
    ])
      .then(([overviewRes, docsRes, fbRes, progRes]) => {
        if (active) {
          setOverview(overviewRes);
          setDocuments(docsRes.results);
          setFeedback(fbRes.results);
          setStudentProgress(progRes.students);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Failed to load classroom overview.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-imizi-50 text-imizi-600">
              <GraduationCap className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">{t("teacherTitle")}</h1>
              <p className="text-sm text-slate-600">{t("teacherSubtitle")}</p>
            </div>
          </div>
          <Link
            to="/chapters"
            className="inline-flex items-center gap-1.5 rounded-xl bg-imizi-600 px-4 py-2 text-xs font-semibold text-white hover:bg-imizi-700"
          >
            <BookOpen className="h-4 w-4" />
            Inspect Curriculum Chapters
          </Link>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}

        <div className="mt-6 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
              <Users className="h-4 w-4 text-imizi-600" />
              {t("activeStudentsLabel")}
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {loading ? "—" : overview?.total_active_students ?? 0}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
              <Languages className="h-4 w-4 text-sky-600" />
              {t("englishPrefLabel")}
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {loading ? "—" : overview?.language_breakdown.en ?? 0}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
              <Languages className="h-4 w-4 text-emerald-600" />
              {t("kinyarwandaPrefLabel")}
            </div>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {loading ? "—" : overview?.language_breakdown.rw ?? 0}
            </p>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2">
          <MessageSquareWarning className="h-5 w-5 text-imizi-600" />
          <h2 className="text-lg font-bold text-slate-900">Student Tutor Feedback</h2>
        </div>
        {feedback.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No student feedback submitted yet.</p>
        ) : (
          <div className="mt-3 space-y-2">
            {feedback.map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs"
              >
                <div>
                  <span className="font-semibold text-slate-900">@{item.username}</span>{" "}
                  <span
                    className={`ml-1 rounded-full px-2 py-0.5 font-semibold ${
                      item.rating === "helpful"
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {item.rating}
                  </span>
                  <p className="mt-1 text-slate-600">{item.message_excerpt}</p>
                </div>
                <span className="text-slate-400">
                  {new Date(item.created_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Approved Curriculum Materials</h2>
        {documents.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No curriculum PDFs uploaded yet.</p>
        ) : (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {documents.map((doc) => (
              <div
                key={doc.id}
                className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm"
              >
                <div className="font-semibold text-slate-900">{doc.title}</div>
                <div className="mt-1 text-xs text-slate-600">
                  {doc.page_count} pages • {doc.chunks_count} chunks • Status: {doc.status}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">{t("rosterTitle")}</h2>
        {loading ? (
          <p className="mt-4 text-sm text-slate-500">{t("loadingText")}</p>
        ) : !overview || overview.students.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">{t("noStudentsYet")}</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="pb-3 pr-4">Display Name</th>
                  <th className="pb-3 pr-4">Username</th>
                  <th className="pb-3 pr-4">Progress</th>
                  <th className="pb-3">Language</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {overview.students.map((student) => {
                  const prog = studentProgress.find((p) => p.id === student.id);
                  return (
                    <tr key={student.id}>
                      <td className="py-3 pr-4 font-medium text-slate-900">
                        {student.display_name}
                      </td>
                      <td className="py-3 pr-4 text-slate-600">@{student.username}</td>
                      <td className="py-3 pr-4 text-slate-700">
                        {prog
                          ? `${prog.completed_topics}/${prog.total_topics} topics (${prog.percentage}%)`
                          : "0%"}
                      </td>
                      <td className="py-3 uppercase text-slate-700">{student.preferred_language}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
