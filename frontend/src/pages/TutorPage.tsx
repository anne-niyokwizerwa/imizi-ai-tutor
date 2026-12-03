import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  CheckCircle2,
  Flag,
  HelpCircle,
  Lightbulb,
  MessageSquarePlus,
  Send,
  ShieldCheck,
  ThumbsUp,
  Trash2,
} from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { curriculumApi } from "../services/curriculumApi";
import { tutorApi, TutorUnconfiguredError } from "../services/tutorApi";
import type { ChapterItem } from "../types/curriculum";
import type {
  TutorCitation,
  TutorConfigStatus,
  TutorMessageItem,
  TutorMode,
  TutorSessionItem,
  TutorStructuredPayload,
} from "../types/tutor";

export function TutorPage() {
  const { switchLanguage } = useAuth();
  const { language } = useLanguage();
  const isOnline = useOnlineStatus();
  const [searchParams] = useSearchParams();

  const [chapters, setChapters] = useState<ChapterItem[]>([]);
  const [sessions, setSessions] = useState<TutorSessionItem[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<TutorMessageItem[]>([]);
  const [configStatus, setConfigStatus] = useState<TutorConfigStatus | null>(null);

  const [selectedChapterId, setSelectedChapterId] = useState<number | "">(() => {
    const ch = searchParams.get("chapter");
    return ch ? Number(ch) : "";
  });
  const [selectedTopicId, setSelectedTopicId] = useState<number | "">("");
  const [mode, setMode] = useState<TutorMode>("hint");
  const [question, setQuestion] = useState("");
  const [studentAttempt, setStudentAttempt] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [unconfiguredCitations, setUnconfiguredCitations] = useState<TutorCitation[]>([]);
  const [feedbackSent, setFeedbackSent] = useState<Record<number, string>>({});

  const selectedChapter = chapters.find((c) => c.id === selectedChapterId) || null;

  const loadInitialData = useCallback(async () => {
    try {
      const [chapRes, sessRes, cfgRes] = await Promise.all([
        curriculumApi.listChapters(),
        tutorApi.listSessions(),
        tutorApi.getConfig(),
      ]);
      setChapters(chapRes.results);
      setSessions(sessRes.results);
      setConfigStatus(cfgRes);
    } catch {
      // Non-fatal UI load warning handled inline
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const openSession = async (sessionId: number) => {
    setError(null);
    setUnconfiguredCitations([]);
    try {
      const detail = await tutorApi.getSession(sessionId);
      setActiveSessionId(detail.id);
      setMessages(detail.messages || []);
      if (detail.chapter) setSelectedChapterId(detail.chapter);
      if (detail.topic) setSelectedTopicId(detail.topic);
    } catch {
      setError("Could not load conversation history.");
    }
  };

  const startNewSession = () => {
    setActiveSessionId(null);
    setMessages([]);
    setError(null);
    setUnconfiguredCitations([]);
  };

  const handleDeleteSession = async (id: number) => {
    try {
      await tutorApi.deleteSession(id);
      setSessions((prev) => prev.filter((s) => s.id !== id));
      if (activeSessionId === id) {
        startNewSession();
      }
    } catch {
      setError("Failed to delete session.");
    }
  };

  const sendQuestion = async (
    qText: string,
    revealAnswer = false,
    attemptOverride?: string
  ) => {
    if (!qText.trim()) return;
    setSending(true);
    setError(null);
    setUnconfiguredCitations([]);

    try {
      const res = await tutorApi.ask({
        session_id: activeSessionId,
        chapter_id: selectedChapterId ? Number(selectedChapterId) : null,
        topic_id: selectedTopicId ? Number(selectedTopicId) : null,
        language,
        mode: revealAnswer ? "explain" : mode,
        question: qText.trim(),
        student_attempt: (attemptOverride ?? studentAttempt).trim(),
        reveal_answer: revealAnswer,
      });
      setActiveSessionId(res.session_id);
      setMessages((prev) => [...prev, res.student_message, res.tutor_message]);
      setQuestion("");
      if (!revealAnswer) setStudentAttempt("");
      const sessRes = await tutorApi.listSessions();
      setSessions(sessRes.results);
    } catch (err) {
      if (err instanceof TutorUnconfiguredError) {
        setError(err.message);
        setUnconfiguredCitations(err.retrievedCitations);
        if (err.sessionId) setActiveSessionId(err.sessionId);
      } else {
        setError(err instanceof Error ? err.message : "Failed to reach AI tutor.");
      }
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendQuestion(question, false);
  };

  const handleFeedback = async (
    msgId: number,
    rating: "helpful" | "needs_review" | "incorrect"
  ) => {
    try {
      await tutorApi.submitFeedback({ message: msgId, rating });
      setFeedbackSent((prev) => ({ ...prev, [msgId]: rating }));
    } catch {
      // Ignore duplicate/transient feedback error
    }
  };

  const modeOptions: { id: TutorMode; en: string; rw: string }[] = [
    { id: "hint", en: "Hint First", rw: "Inyunganizi Mbere" },
    { id: "check_mistake", en: "Check My Mistake", rw: "Suzuma Igisubizo Cyanjye" },
    { id: "explain", en: "Step-by-Step", rw: "Intambwe ku Ntambo" },
    { id: "practice", en: "Practice Question", rw: "Ikibazo cyo Kwimenyereza" },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Sessions & Curriculum Scope Sidebar */}
        <aside className="space-y-4 lg:col-span-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <h1 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                <Bot className="h-5 w-5 text-imizi-600" />
                {language === "rw" ? "Umwarimu wa AI" : "Imizi AI Tutor"}
              </h1>
              <button
                type="button"
                onClick={startNewSession}
                className="inline-flex items-center gap-1 rounded-lg bg-imizi-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-imizi-700"
              >
                <MessageSquarePlus className="h-3.5 w-3.5" />
                {language === "rw" ? "Ikiganiro Gishya" : "New Chat"}
              </button>
            </div>

            {configStatus && (
              <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-slate-700">
                    AI: {configStatus.active_provider} ({configStatus.active_model})
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      configStatus.active_configured
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {configStatus.active_configured ? "Ready" : "Key Needed"}
                  </span>
                </div>
              </div>
            )}

            <div className="mt-4 space-y-3">
              <div>
                <label htmlFor="tutor-chapter" className="block text-xs font-semibold text-slate-700">
                  {language === "rw" ? "Hitamo Igice (Chapter)" : "Select S4 Chapter"}
                </label>
                <select
                  id="tutor-chapter"
                  value={selectedChapterId}
                  onChange={(e) => {
                    setSelectedChapterId(e.target.value ? Number(e.target.value) : "");
                    setSelectedTopicId("");
                  }}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                >
                  <option value="">
                    {language === "rw" ? "Ibice byose bya S4" : "All S4 Chapters (Auto-search)"}
                  </option>
                  {chapters.map((ch) => (
                    <option key={ch.id} value={ch.id}>
                      {ch.number}. {ch.title}
                    </option>
                  ))}
                </select>
              </div>

              {selectedChapter && selectedChapter.topics.length > 0 && (
                <div>
                  <label htmlFor="tutor-topic" className="block text-xs font-semibold text-slate-700">
                    {language === "rw" ? "Isomo (Topic)" : "Topic (Optional)"}
                  </label>
                  <select
                    id="tutor-topic"
                    value={selectedTopicId}
                    onChange={(e) =>
                      setSelectedTopicId(e.target.value ? Number(e.target.value) : "")
                    }
                    className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                  >
                    <option value="">
                      {language === "rw" ? "Amasomo yose muri iki gice" : "All topics in chapter"}
                    </option>
                    {selectedChapter.topics.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.code} {t.title}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <span className="font-medium text-slate-700">
                  {language === "rw" ? "Ururimi rw'ibisobanuro" : "Explanation Language"}
                </span>
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => switchLanguage("en")}
                    className={`rounded px-2 py-0.5 font-semibold ${
                      language === "en" ? "bg-imizi-600 text-white" : "text-slate-600"
                    }`}
                  >
                    EN
                  </button>
                  <button
                    type="button"
                    onClick={() => switchLanguage("rw")}
                    className={`rounded px-2 py-0.5 font-semibold ${
                      language === "rw" ? "bg-imizi-600 text-white" : "text-slate-600"
                    }`}
                  >
                    RW
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Saved Sessions */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              {language === "rw" ? "Ibiganiro Byabanje" : "Recent Study Sessions"}
            </h2>
            {sessions.length === 0 ? (
              <p className="mt-3 text-xs text-slate-500">
                {language === "rw"
                  ? "Nta kiganiro kirabikwa."
                  : "Ask your first Mathematics question to start a session."}
              </p>
            ) : (
              <ul className="mt-3 max-h-64 space-y-2 overflow-y-auto">
                {sessions.map((sess) => (
                  <li
                    key={sess.id}
                    className={`flex items-center justify-between gap-2 rounded-xl border px-3 py-2 text-xs ${
                      activeSessionId === sess.id
                        ? "border-imizi-600 bg-imizi-50/60"
                        : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => openSession(sess.id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <span className="block truncate font-semibold text-slate-800">
                        {sess.title}
                      </span>
                      <span className="text-[11px] text-slate-500">
                        {sess.language.toUpperCase()} • {sess.messages_count} msgs
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteSession(sess.id)}
                      className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      aria-label="Delete session"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </aside>

        {/* Main Chat Area */}
        <section className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-sm lg:col-span-8">
          <div className="border-b border-slate-200 px-5 py-4">
            <div className="flex flex-wrap gap-2">
              {modeOptions.map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setMode(opt.id)}
                  className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                    mode === opt.id
                      ? "bg-imizi-600 text-white shadow-sm"
                      : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {language === "rw" ? opt.rw : opt.en}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 space-y-4 overflow-y-auto p-5" style={{ minHeight: "420px", maxHeight: "62vh" }}>
            {messages.length === 0 && !error && (
              <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
                <Lightbulb className="mx-auto h-8 w-8 text-imizi-600" />
                <h2 className="mt-3 text-base font-bold text-slate-900">
                  {language === "rw"
                    ? "Baza ikibazo cy'Imibare mu Cyongereza cyangwa mu Kinyarwanda"
                    : "Ask any Senior 4 Mathematics question in English or Kinyarwanda"}
                </h2>
                <p className="mt-1 text-xs text-slate-600">
                  {language === "rw"
                    ? "Nzabanza kuguha inyunganizi, ngufashe kubona ikosa, kandi nkwereke ipaji yo mu gitabo cya REB."
                    : "I will give you a small hint first, explain steps clearly, and cite pages from your REB Student's Book."}
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {[
                    "What is a radian and how do I convert 60° to radians?",
                    "Imfuruka mu radian bisobanura iki? Sobanura mu Kinyarwanda.",
                    "How do I find the determinant and inverse of a 2x2 matrix?",
                  ].map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      onClick={() => setQuestion(sample)}
                      className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-700 hover:border-imizi-600"
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg) => {
              if (msg.sender === "student") {
                return (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-imizi-600 px-4 py-3 text-sm text-white shadow-sm">
                      <p>{msg.content}</p>
                      {msg.student_attempt && (
                        <div className="mt-2 rounded-lg bg-imizi-700/80 px-3 py-2 text-xs text-imizi-50">
                          <strong>My attempt:</strong> {msg.student_attempt}
                        </div>
                      )}
                    </div>
                  </div>
                );
              }

              const payload = msg.structured_payload as TutorStructuredPayload;
              const lastStudentMsg = [...messages]
                .reverse()
                .find((m) => m.sender === "student" && m.id < msg.id);

              return (
                <div key={msg.id} className="flex justify-start">
                  <div className="w-full max-w-[95%] space-y-3 rounded-2xl rounded-bl-sm border border-slate-200 bg-slate-50 p-4 text-sm text-slate-800">
                    {(payload.abstained || payload.safety_blocked) && (
                      <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                        <span>{payload.explanation}</span>
                      </div>
                    )}

                    {payload.hint && (
                      <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3">
                        <div className="flex items-center gap-1.5 text-xs font-bold text-amber-900">
                          <Lightbulb className="h-4 w-4" />
                          {language === "rw" ? "Inyunganizi (Hint)" : "Hint"}
                        </div>
                        <p className="mt-1 text-sm text-slate-800">{payload.hint}</p>
                      </div>
                    )}

                    {!payload.abstained && !payload.safety_blocked && payload.explanation && (
                      <div>
                        <p className="leading-relaxed text-slate-800">{payload.explanation}</p>
                      </div>
                    )}

                    {payload.steps && payload.steps.length > 0 && (
                      <div className="rounded-xl border border-slate-200 bg-white p-3">
                        <div className="text-xs font-bold uppercase text-slate-500">
                          {language === "rw" ? "Intambwe ku Ntambo" : "Step-by-Step"}
                        </div>
                        <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-xs leading-relaxed text-slate-800">
                          {payload.steps.map((step, idx) => (
                            <li key={idx}>{step}</li>
                          ))}
                        </ol>
                      </div>
                    )}

                    {payload.final_answer && (
                      <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                        <div>
                          <strong>{language === "rw" ? "Igisubizo:" : "Final Answer:"}</strong>{" "}
                          {payload.final_answer}
                        </div>
                      </div>
                    )}

                    {payload.ask_learner_prompt && (
                      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-sky-200 bg-sky-50 px-3 py-2 text-xs text-sky-900">
                        <span>{payload.ask_learner_prompt}</span>
                        {!payload.final_answer && !payload.safety_blocked && lastStudentMsg && (
                          <button
                            type="button"
                            disabled={sending}
                            onClick={() => sendQuestion(lastStudentMsg.content, true)}
                            className="rounded-lg bg-sky-700 px-2.5 py-1 font-semibold text-white hover:bg-sky-800"
                          >
                            {language === "rw" ? "Erekana ibisubizo byose" : "Show Full Steps"}
                          </button>
                        )}
                      </div>
                    )}

                    {payload.practice_question && (
                      <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-3 text-xs text-indigo-950">
                        <div className="flex items-center gap-1.5 font-bold">
                          <HelpCircle className="h-4 w-4" />
                          {language === "rw" ? "Ikibazo cyo Kwimenyereza" : "Try a Similar Practice Question"}
                        </div>
                        <p className="mt-1">{payload.practice_question}</p>
                        <button
                          type="button"
                          onClick={() => {
                            setQuestion(payload.practice_question);
                            setMode("check_mistake");
                          }}
                          className="mt-2 rounded-lg border border-indigo-300 bg-white px-2.5 py-1 font-semibold text-indigo-800 hover:bg-indigo-100"
                        >
                          {language === "rw" ? "Gerageza iki kibazo" : "Practice This"}
                        </button>
                      </div>
                    )}

                    {payload.citations && payload.citations.length > 0 && (
                      <div className="rounded-xl border border-slate-200 bg-white p-3">
                        <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase text-slate-500">
                          <BookOpen className="h-3.5 w-3.5 text-imizi-600" />
                          {language === "rw" ? "Inkomoko mu Gitabo" : "Curriculum Citations"}
                        </div>
                        <div className="mt-2 space-y-2">
                          {payload.citations.map((cit, i) => (
                            <div key={i} className="rounded-lg bg-slate-50 p-2 text-xs">
                              <div className="font-semibold text-imizi-700">
                                {cit.document_title} • Book p. {cit.book_page}
                                {cit.pdf_page ? ` (PDF p. ${cit.pdf_page})` : ""}
                                {cit.chapter_title ? ` • ${cit.chapter_title}` : ""}
                              </div>
                              <p className="mt-0.5 line-clamp-2 text-[11px] text-slate-600">
                                {cit.excerpt}
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {payload.suggested_followups && payload.suggested_followups.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {payload.suggested_followups.map((follow, i) => (
                          <button
                            key={i}
                            type="button"
                            onClick={() => setQuestion(follow)}
                            className="rounded-full border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-imizi-600"
                          >
                            {follow}
                          </button>
                        ))}
                      </div>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-2 text-[11px] text-slate-500">
                      <span className="flex items-center gap-1">
                        <ShieldCheck className="h-3.5 w-3.5 text-imizi-600" />
                        {payload.teacher_check_notice}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleFeedback(msg.id, "helpful")}
                          className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                            feedbackSent[msg.id] === "helpful"
                              ? "bg-emerald-100 text-emerald-800"
                              : "hover:bg-slate-200"
                          }`}
                        >
                          <ThumbsUp className="h-3 w-3" />
                          Helpful
                        </button>
                        <button
                          type="button"
                          onClick={() => handleFeedback(msg.id, "needs_review")}
                          className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                            feedbackSent[msg.id] === "needs_review"
                              ? "bg-amber-100 text-amber-800"
                              : "hover:bg-slate-200"
                          }`}
                        >
                          <Flag className="h-3 w-3" />
                          Flag for Teacher
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}

            {error && (
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                <p className="font-semibold">{error}</p>
                {unconfiguredCitations.length > 0 && (
                  <div className="mt-3 space-y-2">
                    <p className="font-medium text-slate-800">
                      Retrieved REB Textbook Passages (RAG Search Still Works):
                    </p>
                    {unconfiguredCitations.map((cit, i) => (
                      <div key={i} className="rounded-lg border border-amber-200 bg-white p-2.5">
                        <div className="font-semibold text-imizi-700">
                          {cit.document_title} • Book p. {cit.book_page} • {cit.chapter_title}
                        </div>
                        <p className="mt-1 text-slate-700">{cit.excerpt}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <form onSubmit={handleSubmit} className="border-t border-slate-200 p-4 space-y-3">
            {mode === "check_mistake" && (
              <div>
                <label htmlFor="tutor-attempt" className="block text-xs font-semibold text-slate-700">
                  {language === "rw"
                    ? "Igisubizo cyangwa inzira wgerageje (Student Attempt)"
                    : "Your Attempt / Calculation Steps (so I can spot mistakes)"}
                </label>
                <textarea
                  id="tutor-attempt"
                  rows={2}
                  value={studentAttempt}
                  onChange={(e) => setStudentAttempt(e.target.value)}
                  placeholder="e.g., I multiplied 60 by 180/pi..."
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
                />
              </div>
            )}

            <div className="flex gap-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder={
                  language === "rw"
                    ? "Andika ikibazo cyawe cy'Imibare..."
                    : "Ask your S4 Mathematics question..."
                }
                className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:border-imizi-600 focus:outline-none"
              />
              <button
                type="submit"
                disabled={sending || !question.trim() || !isOnline}
                className="inline-flex items-center gap-1.5 rounded-xl bg-imizi-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-imizi-700 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                {!isOnline
                  ? language === "rw"
                    ? "Bisaba murandasi"
                    : "Offline"
                  : sending
                  ? "..."
                  : language === "rw"
                  ? "Ohereza"
                  : "Ask"}
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
