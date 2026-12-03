import React, { useCallback, useEffect, useState } from "react";
import { Activity, BookOpen, FileUp, Play, ShieldAlert, UserPlus, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { ApiError, authApi } from "../services/api";
import { curriculumApi } from "../services/curriculumApi";
import type { ActivityLogEntry, Language, UserProfile, UserRole } from "../types/auth";
import type { CurriculumDocumentItem } from "../types/curriculum";

export function AdminDashboard() {
  const { user: currentUser } = useAuth();
  const { t } = useLanguage();

  const [users, setUsers] = useState<UserProfile[]>([]);
  const [logs, setLogs] = useState<ActivityLogEntry[]>([]);
  const [documents, setDocuments] = useState<CurriculumDocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // User creation form
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState<UserRole>("teacher");
  const [preferredLanguage, setPreferredLanguage] = useState<Language>("en");
  const [password, setPassword] = useState("");
  const [creating, setCreating] = useState(false);

  // Curriculum PDF upload form
  const [docTitle, setDocTitle] = useState("");
  const [docSourceType, setDocSourceType] =
    useState<CurriculumDocumentItem["source_type"]>("reb_textbook");
  const [docFile, setDocFile] = useState<File | null>(null);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [processingDocId, setProcessingDocId] = useState<number | null>(null);

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [usersRes, logsRes, docsRes] = await Promise.all([
        authApi.listUsers(),
        authApi.listActivityLogs(),
        curriculumApi.listDocuments(),
      ]);
      setUsers(usersRes.results);
      setLogs(logsRes.results);
      setDocuments(docsRes.results);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load admin data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAdminData();
  }, [loadAdminData]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await authApi.createUser({
        username: username.trim(),
        display_name: displayName.trim(),
        role,
        preferred_language: preferredLanguage,
        password,
      });
      setSuccessMsg(`Created ${created.role} account: ${created.username}`);
      setUsername("");
      setDisplayName("");
      setPassword("");
      await loadAdminData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create account.");
    } finally {
      setCreating(false);
    }
  };

  const handleToggleActive = async (target: UserProfile) => {
    setError(null);
    setSuccessMsg(null);
    try {
      await authApi.updateUser(target.id, { is_active: !target.is_active });
      await loadAdminData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to update user status.");
    }
  };

  const handleUploadDocument = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docFile) {
      setError("Please select a PDF file to upload.");
      return;
    }
    setUploadingDoc(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const formData = new FormData();
      formData.append("title", docTitle.trim());
      formData.append("subject", "Senior 4 Core Mathematics");
      formData.append("source_type", docSourceType);
      formData.append("file", docFile);
      const uploaded = await curriculumApi.uploadDocument(formData);
      setSuccessMsg(`Uploaded "${uploaded.title}". Click Process PDF to extract pages & chunks.`);
      setDocTitle("");
      setDocFile(null);
      await loadAdminData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to upload curriculum PDF.");
    } finally {
      setUploadingDoc(false);
    }
  };

  const handleProcessDocument = async (doc: CurriculumDocumentItem) => {
    setProcessingDocId(doc.id);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await curriculumApi.processDocument(doc.id);
      setSuccessMsg(res.document.processing_notes || `Processed ${doc.title}`);
      await loadAdminData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Document processing failed.");
    } finally {
      setProcessingDocId(null);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-imizi-50 text-imizi-600">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{t("adminTitle")}</h1>
            <p className="text-sm text-slate-600">{t("adminSubtitle")}</p>
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
            {error}
          </div>
        )}
        {successMsg && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            {successMsg}
          </div>
        )}
      </section>

      {/* Curriculum PDF Upload & Processing */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <FileUp className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">Upload Curriculum PDF</h2>
          </div>

          <form onSubmit={handleUploadDocument} className="mt-4 space-y-3.5">
            <div>
              <label htmlFor="doc-title" className="block text-xs font-semibold text-slate-700">
                Document Title
              </label>
              <input
                id="doc-title"
                type="text"
                required
                value={docTitle}
                onChange={(e) => setDocTitle(e.target.value)}
                placeholder="e.g., REB S4 Math Student's Book"
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label htmlFor="doc-source" className="block text-xs font-semibold text-slate-700">
                Document Type
              </label>
              <select
                id="doc-source"
                value={docSourceType}
                onChange={(e) =>
                  setDocSourceType(e.target.value as CurriculumDocumentItem["source_type"])
                }
                className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="reb_textbook">REB Student&apos;s Book</option>
                <option value="syllabus">REB Syllabus</option>
                <option value="teacher_resource">Teacher Resource</option>
              </select>
            </div>

            <div>
              <label htmlFor="doc-file" className="block text-xs font-semibold text-slate-700">
                PDF File (max 50 MB)
              </label>
              <input
                id="doc-file"
                type="file"
                accept="application/pdf,.pdf"
                required
                onChange={(e) => setDocFile(e.target.files?.[0] ?? null)}
                className="mt-1 block w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-imizi-50 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-imizi-700 hover:file:bg-imizi-100"
              />
            </div>

            <button
              type="submit"
              disabled={uploadingDoc}
              className="w-full rounded-xl bg-imizi-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-imizi-700 disabled:opacity-60"
            >
              {uploadingDoc ? t("loadingText") : "Upload PDF"}
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <div className="flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">Curriculum Documents</h2>
          </div>

          {loading ? (
            <p className="mt-4 text-sm text-slate-500">{t("loadingText")}</p>
          ) : documents.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">
              No curriculum PDFs uploaded yet. Upload the REB Senior 4 Mathematics Student&apos;s
              Book on the left or run the CLI ingestion command.
            </p>
          ) : (
            <div className="mt-4 space-y-3">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{doc.title}</h3>
                      <p className="text-xs text-slate-500">
                        {doc.original_filename} • {doc.page_count} pages • {doc.chunks_count}{" "}
                        chunks
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          doc.status === "processed"
                            ? "bg-emerald-100 text-emerald-800"
                            : doc.status === "failed"
                            ? "bg-red-100 text-red-800"
                            : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {doc.status}
                      </span>
                      <button
                        type="button"
                        disabled={processingDocId === doc.id}
                        onClick={() => handleProcessDocument(doc)}
                        className="inline-flex items-center gap-1 rounded-lg bg-imizi-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-imizi-700 disabled:opacity-60"
                      >
                        <Play className="h-3 w-3" />
                        {processingDocId === doc.id
                          ? "Processing..."
                          : doc.status === "processed"
                          ? "Re-process"
                          : "Process PDF"}
                      </button>
                    </div>
                  </div>
                  {doc.processing_notes && (
                    <p className="mt-2 text-xs text-slate-600">{doc.processing_notes}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* User Management */}
      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <UserPlus className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">{t("createUserTitle")}</h2>
          </div>

          <form onSubmit={handleCreateUser} className="mt-4 space-y-3.5">
            <div>
              <label htmlFor="admin-new-username" className="block text-xs font-semibold text-slate-700">
                {t("usernameLabel")}
              </label>
              <input
                id="admin-new-username"
                type="text"
                required
                minLength={3}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label htmlFor="admin-new-display" className="block text-xs font-semibold text-slate-700">
                {t("displayNameLabel")}
              </label>
              <input
                id="admin-new-display"
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="admin-new-role" className="block text-xs font-semibold text-slate-700">
                  {t("roleLabel")}
                </label>
                <select
                  id="admin-new-role"
                  value={role}
                  onChange={(e) => setRole(e.target.value as UserRole)}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="student">Student</option>
                  <option value="teacher">Teacher</option>
                  <option value="admin">Administrator</option>
                </select>
              </div>
              <div>
                <label htmlFor="admin-new-lang" className="block text-xs font-semibold text-slate-700">
                  {t("langLabel")}
                </label>
                <select
                  id="admin-new-lang"
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value as Language)}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="en">EN</option>
                  <option value="rw">RW</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="admin-new-password" className="block text-xs font-semibold text-slate-700">
                {t("passwordLabel")}
              </label>
              <input
                id="admin-new-password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={creating}
              className="w-full rounded-xl bg-imizi-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-imizi-700 disabled:opacity-60"
            >
              {creating ? t("loadingText") : t("createUserBtn")}
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-imizi-600" />
            <h2 className="text-lg font-bold text-slate-900">{t("usersTableTitle")}</h2>
          </div>

          {loading ? (
            <p className="mt-4 text-sm text-slate-500">{t("loadingText")}</p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <th className="pb-3 pr-3">User</th>
                    <th className="pb-3 pr-3">Role</th>
                    <th className="pb-3 pr-3">Lang</th>
                    <th className="pb-3 pr-3">Status</th>
                    <th className="pb-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {users.map((u) => {
                    const isSelf = u.id === currentUser?.id;
                    return (
                      <tr key={u.id}>
                        <td className="py-3 pr-3">
                          <div className="font-medium text-slate-900">{u.display_name}</div>
                          <div className="text-xs text-slate-500">@{u.username}</div>
                        </td>
                        <td className="py-3 pr-3 capitalize text-slate-700">{u.role}</td>
                        <td className="py-3 pr-3 uppercase text-slate-600">
                          {u.preferred_language}
                        </td>
                        <td className="py-3 pr-3">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              u.is_active
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-slate-200 text-slate-600"
                            }`}
                          >
                            {u.is_active ? t("statusActive") : t("statusInactive")}
                          </span>
                        </td>
                        <td className="py-3 text-right">
                          {!isSelf && (
                            <button
                              type="button"
                              onClick={() => handleToggleActive(u)}
                              className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                            >
                              {u.is_active ? t("deactivateBtn") : t("activateBtn")}
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2">
          <Activity className="h-5 w-5 text-imizi-600" />
          <h2 className="text-lg font-bold text-slate-900">{t("activityTitle")}</h2>
        </div>
        <div className="mt-4 space-y-2">
          {logs.slice(0, 12).map((entry) => (
            <div
              key={entry.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 px-4 py-2.5 text-xs"
            >
              <div>
                <span className="font-semibold text-slate-800">{entry.actor_username}</span>{" "}
                <span className="text-slate-500">({entry.actor_role})</span>{" "}
                <span className="rounded bg-white px-1.5 py-0.5 font-mono text-imizi-700">
                  {entry.action}
                </span>
              </div>
              <span className="text-slate-500">
                {new Date(entry.created_at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
