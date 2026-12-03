import React from "react";
import { ShieldCheck, WifiOff } from "lucide-react";
import { useLanguage } from "../context/LanguageContext";
import { useOnlineStatus } from "../hooks/useOnlineStatus";
import { Navbar } from "./Navbar";

export function Layout({ children }: { children: React.ReactNode }) {
  const { language, t } = useLanguage();
  const isOnline = useOnlineStatus();

  return (
    <div className="flex min-h-screen flex-col bg-slate-50">
      <Navbar />
      {!isOnline && (
        <div
          role="status"
          className="border-b border-amber-300 bg-amber-50 px-4 py-2.5 text-center text-xs font-medium text-amber-950"
        >
          <span className="inline-flex items-center gap-2">
            <WifiOff className="h-4 w-4 shrink-0 text-amber-700" />
            {language === "rw"
              ? "Nta murandasi ufite. Ibice wabikije byonyine birafungurwa. Umwarimu wa AI no kubika aho ugeze bisaba murandasi."
              : "You are offline. Downloaded chapters remain available for reading. AI Tutor chat and progress sync require an internet connection."}
          </span>
        </div>
      )}
      <main className="flex-1">{children}</main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-5 text-xs text-slate-600 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex items-start gap-2">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-imizi-600" />
            <p>{t("safetyNotice")}</p>
          </div>
          <p className="shrink-0 font-medium text-slate-500">
            Imizi AI Tutor • S4 Math (REB)
          </p>
        </div>
      </footer>
    </div>
  );
}
