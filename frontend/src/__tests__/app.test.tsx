import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import { LanguageProvider } from "../context/LanguageContext";
import { translations } from "../i18n/translations";
import { AuthPage } from "../pages/AuthPage";
import { LandingPage } from "../pages/LandingPage";
import { MAX_OFFLINE_CHAPTERS } from "../services/offlineStorage";

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <LanguageProvider>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </LanguageProvider>
  );
}

describe("Imizi AI Tutor Frontend Suite", () => {
  it("provides matching English and Kinyarwanda translation keys", () => {
    const enKeys = Object.keys(translations.en).sort();
    const rwKeys = Object.keys(translations.rw).sort();
    expect(rwKeys).toEqual(enKeys);
  });

  it("caps offline chapter prototype storage below 10 chapters", () => {
    expect(MAX_OFFLINE_CHAPTERS).toBeLessThan(10);
    expect(MAX_OFFLINE_CHAPTERS).toBeGreaterThanOrEqual(1);
  });

  it("renders LandingPage with branding and Get Started CTA", () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "ok",
          service: "Imizi AI Tutor API",
          database: { connected: true, engine: "sqlite3" },
          ai_provider: "gemini",
          supported_languages: ["en", "rw"],
        }),
        { status: 200 }
      )
    );

    renderWithProviders(<LandingPage />);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      /patient Mathematics tutor|Umwarimu wa AI/i
    );
    expect(screen.getByRole("link", { name: /Get Started|Tangira Kwiga/i })).toBeInTheDocument();
  });

  it("renders AuthPage portals and minimal-PII student privacy notice on register tab", () => {
    localStorage.clear();
    renderWithProviders(<AuthPage />);

    expect(screen.getByRole("button", { name: /Student Login|Kwinjira \(Umunyeshuri\)/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Teacher Login|Kwinjira \(Umwarimu\)/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Administrator Login|Kwinjira \(Umuyobozi\)/i })).toBeInTheDocument();

    const registerTab = screen.getByRole("button", { name: /Student Register|Kwiyandikisha/i });
    fireEvent.click(registerTab);

    expect(screen.getByText(/No email, phone number, or home address is required/i)).toBeInTheDocument();
  });
});
