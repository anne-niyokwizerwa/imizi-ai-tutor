import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi, clearTokens, getStoredTokens, saveTokens } from "../services/api";
import type { Language, UserProfile, UserRole } from "../types/auth";
import { useLanguage } from "./LanguageContext";

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (username: string, password: string, portalRole?: UserRole) => Promise<UserProfile>;
  registerStudent: (payload: {
    username: string;
    display_name: string;
    preferred_language: Language;
    password: string;
    password_confirm: string;
  }) => Promise<UserProfile>;
  logout: () => void;
  switchLanguage: (lang: Language) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const { setLanguage } = useLanguage();

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      const { access, refresh } = getStoredTokens();
      if (!access && !refresh) {
        if (active) setLoading(false);
        return;
      }
      try {
        const profile = await authApi.me();
        if (active) {
          setUser(profile);
          setLanguage(profile.preferred_language);
        }
      } catch {
        clearTokens();
        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    }
    restoreSession();
    return () => {
      active = false;
    };
  }, [setLanguage]);

  const login = useCallback(
    async (username: string, password: string, portalRole?: UserRole) => {
      const res = await authApi.login({ username, password, portal_role: portalRole });
      saveTokens(res.access, res.refresh);
      setUser(res.user);
      setLanguage(res.user.preferred_language);
      return res.user;
    },
    [setLanguage]
  );

  const registerStudent = useCallback(
    async (payload: {
      username: string;
      display_name: string;
      preferred_language: Language;
      password: string;
      password_confirm: string;
    }) => {
      const res = await authApi.registerStudent(payload);
      saveTokens(res.access, res.refresh);
      setUser(res.user);
      setLanguage(res.user.preferred_language);
      return res.user;
    },
    [setLanguage]
  );

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
  }, []);

  const switchLanguage = useCallback(
    async (lang: Language) => {
      setLanguage(lang);
      if (user) {
        try {
          const updated = await authApi.updateProfile({ preferred_language: lang });
          setUser(updated);
        } catch {
          // Keep UI language state responsive even if network is briefly unavailable.
        }
      }
    },
    [setLanguage, user]
  );

  return (
    <AuthContext.Provider
      value={{ user, loading, login, registerStudent, logout, switchLanguage }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
