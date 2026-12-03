import { useEffect, useState } from "react";
import { ArrowRight, BookCheck, Globe2, Lightbulb, Smartphone } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { authApi } from "../services/api";
import type { HealthResponse } from "../types/auth";
import { roleHomePath } from "../components/Navbar";

export function LandingPage() {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState(false);

  useEffect(() => {
    let active = true;
    authApi
      .health()
      .then((res) => {
        if (active) {
          setHealth(res);
          setHealthError(false);
        }
      })
      .catch(() => {
        if (active) setHealthError(true);
      });
    return () => {
      active = false;
    };
  }, []);

  const features = [
    {
      icon: Lightbulb,
      title: t("featureHintsTitle"),
      desc: t("featureHintsDesc"),
    },
    {
      icon: Globe2,
      title: t("featureBilingualTitle"),
      desc: t("featureBilingualDesc"),
    },
    {
      icon: BookCheck,
      title: t("featureGroundedTitle"),
      desc: t("featureGroundedDesc"),
    },
    {
      icon: Smartphone,
      title: t("featureMobileTitle"),
      desc: t("featureMobileDesc"),
    },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-16">
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-12">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center rounded-full bg-imizi-100 px-3.5 py-1 text-xs font-semibold text-imizi-700">
            {t("heroBadge")}
          </span>

          <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700">
            <span
              className={`h-2 w-2 rounded-full ${
                health?.status === "ok"
                  ? "bg-emerald-500"
                  : healthError
                  ? "bg-amber-500"
                  : "bg-slate-400"
              }`}
            />
            {health?.status === "ok"
              ? `${t("apiStatusOnline")} (${health.database.engine} • ${health.ai_provider})`
              : t("apiStatusOffline")}
          </div>
        </div>

        <div className="mt-6 max-w-3xl">
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl sm:leading-tight">
            {t("heroTitle")}
          </h1>
          <p className="mt-4 text-base leading-relaxed text-slate-600 sm:text-lg">
            {t("heroSubtitle")}
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link
              to={user ? roleHomePath(user.role) : "/auth"}
              className="inline-flex items-center gap-2 rounded-xl bg-imizi-600 px-6 py-3 text-base font-semibold text-white shadow-sm transition hover:bg-imizi-700"
            >
              {user ? t("goToDashboard") : t("getStarted")}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>

      <section className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {features.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-imizi-50 text-imizi-600">
                <Icon className="h-5 w-5" />
              </div>
              <h2 className="mt-4 text-base font-bold text-slate-900">{item.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          );
        })}
      </section>
    </div>
  );
}
