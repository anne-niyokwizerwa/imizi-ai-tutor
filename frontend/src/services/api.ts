import type {
  ActivityLogEntry,
  AuthResponse,
  ClassroomOverview,
  HealthResponse,
  Language,
  UserProfile,
  UserRole,
} from "../types/auth";

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") || "/api";

const ACCESS_KEY = "imizi_access_token";
const REFRESH_KEY = "imizi_refresh_token";

export function getStoredTokens(): { access: string | null; refresh: string | null } {
  return {
    access: localStorage.getItem(ACCESS_KEY),
    refresh: localStorage.getItem(REFRESH_KEY),
  };
}

export function saveTokens(access: string, refresh?: string): void {
  localStorage.setItem(ACCESS_KEY, access);
  if (refresh) {
    localStorage.setItem(REFRESH_KEY, refresh);
  }
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function extractErrorMessage(data: unknown): string {
  if (!data || typeof data !== "object") {
    return "Request failed. Please try again.";
  }
  const obj = data as Record<string, unknown>;
  if (typeof obj.detail === "string") {
    return obj.detail;
  }
  const messages: string[] = [];
  for (const [key, value] of Object.entries(obj)) {
    if (Array.isArray(value)) {
      messages.push(`${key}: ${value.join(" ")}`);
    } else if (typeof value === "string") {
      messages.push(`${key}: ${value}`);
    }
  }
  return messages.length > 0 ? messages.join(" | ") : "Validation error.";
}

async function refreshAccessToken(): Promise<string | null> {
  const { refresh } = getStoredTokens();
  if (!refresh) return null;

  const response = await fetch(`${API_BASE_URL}/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });

  if (!response.ok) {
    clearTokens();
    return null;
  }

  const data = (await response.json()) as { access: string };
  saveTokens(data.access);
  return data.access;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  requiresAuth = true
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  if (requiresAuth) {
    const { access } = getStoredTokens();
    if (access) {
      headers.set("Authorization", `Bearer ${access}`);
    }
  }

  let response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && requiresAuth) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      headers.set("Authorization", `Bearer ${newAccess}`);
      response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers,
      });
    }
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const parsed = text ? (JSON.parse(text) as unknown) : null;

  if (!response.ok) {
    throw new ApiError(extractErrorMessage(parsed), response.status);
  }

  return parsed as T;
}

export const authApi = {
  health: () => apiFetch<HealthResponse>("/health/", { method: "GET" }, false),

  registerStudent: (payload: {
    username: string;
    display_name: string;
    preferred_language: Language;
    password: string;
    password_confirm: string;
  }) =>
    apiFetch<AuthResponse>(
      "/auth/register/",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  login: (payload: { username: string; password: string; portal_role?: UserRole }) =>
    apiFetch<AuthResponse>(
      "/auth/login/",
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  me: () => apiFetch<UserProfile>("/auth/me/", { method: "GET" }),

  updateProfile: (payload: Partial<Pick<UserProfile, "display_name" | "preferred_language">>) =>
    apiFetch<UserProfile>("/auth/me/", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  classroomOverview: () =>
    apiFetch<ClassroomOverview>("/auth/classroom-overview/", { method: "GET" }),

  listUsers: () =>
    apiFetch<{ count: number; results: UserProfile[] }>("/auth/users/", { method: "GET" }),

  createUser: (payload: {
    username: string;
    display_name: string;
    role: UserRole;
    preferred_language: Language;
    password: string;
  }) =>
    apiFetch<UserProfile>("/auth/users/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateUser: (
    userId: number,
    payload: Partial<Pick<UserProfile, "display_name" | "role" | "preferred_language" | "is_active">>
  ) =>
    apiFetch<UserProfile>(`/auth/users/${userId}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deactivateUser: (userId: number) =>
    apiFetch<void>(`/auth/users/${userId}/`, { method: "DELETE" }),

  listActivityLogs: () =>
    apiFetch<{ count: number; results: ActivityLogEntry[] }>("/activity/", { method: "GET" }),
};
