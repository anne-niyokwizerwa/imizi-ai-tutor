import { useState } from "react";
import { BookOpen, Globe, LogOut, Menu, X } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import type { UserRole } from "../types/auth";

export function roleHomePath(role: UserRole): string {
  if (role === "admin") return "/admin-dashboard";
  if (role === "teacher") return "/teacher-dashboard";
  return "/student-dashboard";
}

export function Navbar() {
  const { user, logout, switchLanguage } = useAuth();
  const { language, t } = useLanguage();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMobileOpen(false);
    navigate("/");
  };

  const dashboardPath = user ? roleHomePath(user.role) : "/auth";

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
        <Link
          to="/"
          className="flex items-center gap-2.5 rounded-lg focus-visible:outline-none"
          onClick={() => setMobileOpen(false)}
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-imizi-600 text-white shadow-sm">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-bold tracking-tight text-slate-900 sm:text-lg">
              {t("brandName")}
            </span>
            <span className="hidden text-xs text-slate-500 sm:block">{t("brandTagline")}</span>
          </div>
        </Link>

        {/* Desktop navigation */}
        <nav className="hidden items-center gap-3 md:flex">
          <Link
            to="/"
            className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            {t("navHome")}
          </Link>

          {user && (
            <>
              <Link
                to={dashboardPath}
                className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                {t("navDashboard")}
              </Link>
              <Link
                to="/chapters"
                className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                {language === "rw" ? "Ibice" : "Chapters"}
              </Link>
              <Link
                to="/tutor"
                className="rounded-lg bg-imizi-50 px-3 py-2 text-sm font-semibold text-imizi-700 hover:bg-imizi-100"
              >
                {language === "rw" ? "Umwarimu AI" : "AI Tutor"}
              </Link>
            </>
          )}

          {/* Visible EN / RW switcher */}
          <div
            className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5"
            role="group"
            aria-label={t("langLabel")}
          >
            <Globe className="mx-1.5 h-4 w-4 text-slate-500" aria-hidden="true" />
            <button
              type="button"
              onClick={() => switchLanguage("en")}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                language === "en"
                  ? "bg-imizi-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => switchLanguage("rw")}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition ${
                language === "rw"
                  ? "bg-imizi-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              RW
            </button>
          </div>

          {user ? (
            <div className="flex items-center gap-2 border-l border-slate-200 pl-3">
              <span className="rounded-full bg-imizi-50 px-2.5 py-1 text-xs font-semibold text-imizi-700">
                {user.display_name} ({user.role})
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                <LogOut className="h-4 w-4" />
                {t("navSignOut")}
              </button>
            </div>
          ) : (
            <Link
              to="/auth"
              className="rounded-lg bg-imizi-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-imizi-700"
            >
              {t("navSignIn")}
            </Link>
          )}
        </nav>

        {/* Mobile controls */}
        <div className="flex items-center gap-2 md:hidden">
          <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            <button
              type="button"
              onClick={() => switchLanguage("en")}
              className={`rounded px-2 py-1 text-xs font-semibold ${
                language === "en" ? "bg-imizi-600 text-white" : "text-slate-600"
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => switchLanguage("rw")}
              className={`rounded px-2 py-1 text-xs font-semibold ${
                language === "rw" ? "bg-imizi-600 text-white" : "text-slate-600"
              }`}
            >
              RW
            </button>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="rounded-lg border border-slate-200 p-2 text-slate-700"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex flex-col gap-2">
            <Link
              to="/"
              onClick={() => setMobileOpen(false)}
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              {t("navHome")}
            </Link>
            {user ? (
              <>
                <Link
                  to={dashboardPath}
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                >
                  {t("navDashboard")} ({user.display_name})
                </Link>
                <Link
                  to="/chapters"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                >
                  {language === "rw" ? "Ibice by'Imibare" : "Chapters"}
                </Link>
                <Link
                  to="/tutor"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg bg-imizi-50 px-3 py-2 text-sm font-semibold text-imizi-700 hover:bg-imizi-100"
                >
                  {language === "rw" ? "Umwarimu wa AI" : "Ask AI Tutor"}
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-left text-sm font-medium text-red-700 hover:bg-red-50"
                >
                  <LogOut className="h-4 w-4" />
                  {t("navSignOut")}
                </button>
              </>
            ) : (
              <Link
                to="/auth"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg bg-imizi-600 px-3 py-2 text-center text-sm font-semibold text-white"
              >
                {t("navSignIn")}
              </Link>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
