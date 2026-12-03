export type UserRole = "student" | "teacher" | "admin";
export type Language = "en" | "rw";

export interface UserProfile {
  id: number;
  username: string;
  display_name: string;
  role: UserRole;
  preferred_language: Language;
  grade_level: string;
  is_active: boolean;
  date_joined: string;
}

export interface AuthResponse {
  user: UserProfile;
  access: string;
  refresh: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  database: {
    connected: boolean;
    engine: string;
  };
  ai_provider: string;
  supported_languages: Language[];
}

export interface ActivityLogEntry {
  id: number;
  actor_username: string;
  actor_role: string;
  action: string;
  target_type: string;
  target_id: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ClassroomOverview {
  total_active_students: number;
  language_breakdown: {
    en: number;
    rw: number;
  };
  students: UserProfile[];
}
