import React, { useState } from "react";
import { Lock, Shield, UserPlus } from "lucide-react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { ApiError } from "../services/api";
import type { Language, UserRole } from "../types/auth";
import { roleHomePath } from "../components/Navbar";

type AuthTab = "student_login" | "student_register" | "teacher_login" | "admin_login";

export function AuthPage() {
  const { user, login, registerStudent } = useAuth();
  const { language, t } = useLanguage();
  const navigate = useNavigate();

  const [tab, setTab] = useState<AuthTab>("student_login");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<Language>(language);
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) {
    return <Navigate to={roleHomePath(user.role)} replace />;
  }

  const tabs: { id: AuthTab; label: string }[] = [
    { id: "student_login", label: t("tabStudentLogin") },
    { id: "student_register", label: t("tabStudentRegister") },
    { id: "teacher_login", label: t("tabTeacherLogin") },
    { id: "admin_login", label: t("tabAdminLogin") },
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      if (tab === "student_register") {
        const loggedUser = await registerStudent({
          username: username.trim(),
          display_name: displayName.trim(),
          preferred_language: preferredLanguage,
          password,
          password_confirm: passwordConfirm,
        });
        navigate(roleHomePath(loggedUser.role), { replace: true });
      } else {
        const portalRoleMap: Record<Exclude<AuthTab, "student_register">, UserRole> = {
          student_login: "student",
          teacher_login: "teacher",
          admin_login: "admin",
        };
        const loggedUser = await login(username.trim(), password, portalRoleMap[tab]);
        navigate(roleHomePath(loggedUser.role), { replace: true });
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Network error. Make sure the Django backend server is running.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-10 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-slate-900">{t("authTitle")}</h1>
        <p className="mt-1 text-sm text-slate-600">{t("authSubtitle")}</p>

        <div className="mt-6 grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1.5 sm:grid-cols-4">
          {tabs.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setTab(item.id);
                setError(null);
              }}
              className={`rounded-lg px-2.5 py-2 text-xs font-semibold transition ${
                tab === item.id
                  ? "bg-white text-imizi-700 shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {error && (
          <div
            role="alert"
            className="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label htmlFor="auth-username" className="block text-sm font-medium text-slate-700">
              {t("usernameLabel")}
            </label>
            <input
              id="auth-username"
              type="text"
              required
              minLength={3}
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={t("usernamePlaceholder")}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm shadow-sm focus:border-imizi-600 focus:outline-none"
            />
          </div>

          {tab === "student_register" && (
            <>
              <div>
                <label
                  htmlFor="auth-display-name"
                  className="block text-sm font-medium text-slate-700"
                >
                  {t("displayNameLabel")}
                </label>
                <input
                  id="auth-display-name"
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder={t("displayNamePlaceholder")}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm shadow-sm focus:border-imizi-600 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="auth-lang" className="block text-sm font-medium text-slate-700">
                  {t("preferredLangLabel")}
                </label>
                <select
                  id="auth-lang"
                  value={preferredLanguage}
                  onChange={(e) => setPreferredLanguage(e.target.value as Language)}
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm shadow-sm focus:border-imizi-600 focus:outline-none"
                >
                  <option value="en">English</option>
                  <option value="rw">Ikinyarwanda (Kinyarwanda)</option>
                </select>
              </div>
            </>
          )}

          <div>
            <label htmlFor="auth-password" className="block text-sm font-medium text-slate-700">
              {t("passwordLabel")}
            </label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={8}
              autoComplete={tab === "student_register" ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm shadow-sm focus:border-imizi-600 focus:outline-none"
            />
          </div>

          {tab === "student_register" && (
            <div>
              <label
                htmlFor="auth-password-confirm"
                className="block text-sm font-medium text-slate-700"
              >
                {t("passwordConfirmLabel")}
              </label>
              <input
                id="auth-password-confirm"
                type="password"
                required
                minLength={8}
                autoComplete="new-password"
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm shadow-sm focus:border-imizi-600 focus:outline-none"
              />
            </div>
          )}

          {tab === "student_register" && (
            <div className="flex items-start gap-2 rounded-xl bg-imizi-50 p-3 text-xs text-imizi-700">
              <Shield className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{t("privacyNote")}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-imizi-600 px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-imizi-700 disabled:opacity-60"
          >
            {tab === "student_register" ? (
              <UserPlus className="h-4 w-4" />
            ) : (
              <Lock className="h-4 w-4" />
            )}
            {submitting
              ? t("loadingText")
              : tab === "student_register"
              ? t("registerBtn")
              : t("signInBtn")}
          </button>
        </form>
      </div>
    </div>
  );
}
