# Imizi AI Tutor — REST API Documentation

Base URL (local development): `http://localhost:8000/api`

All authenticated endpoints use Bearer JWT tokens:
`Authorization: Bearer <access_token>`

---

## 1. Core & Health
- **`GET /api/health/`** (Public): Verifies database connection, active DB engine (`sqlite3` or `postgresql`), active `AI_PROVIDER`, and supported languages (`["en", "rw"]`).
- **`GET /api/activity/`** (Admin only): Paginated `SystemActivityLog` audit entries.

## 2. Authentication & User Roles (`/api/auth/`)
- **`POST /api/auth/register/`** (Public): Creates a `student` account (`role="student"` strictly enforced, minimal PII—no email/phone/DOB required). Returns `{ user, access, refresh }`.
- **`POST /api/auth/login/`** (Public): Accepts `{ username, password, portal_role? }`. Validates optional portal role match and returns `{ user, access, refresh }`.
- **`POST /api/auth/refresh/`** (Public): Accepts `{ refresh }` and returns `{ access }`.
- **`GET, PATCH /api/auth/me/`** (Authenticated): Read or update `display_name` and `preferred_language` (`"en"` or `"rw"`).
- **`GET /api/auth/classroom-overview/`** (Teacher / Admin): Active student counts, EN/RW breakdown, and non-PII learner roster.
- **`GET, POST /api/auth/users/`** (Admin only): List accounts or create `student`, `teacher`, or `admin` users.
- **`GET, PATCH, DELETE /api/auth/users/<id>/`** (Admin only): Inspect, update role/active state (with self-protection), or deactivate an account.

## 3. Curriculum Documents & Extraction (`/api/curriculum/`)
- **`GET, POST /api/curriculum/documents/`** (Teacher / Admin): List uploaded PDFs or upload a `.pdf` (max 50 MB, PDF magic-header validated). Teachers are restricted to `source_type="teacher_resource"`.
- **`POST /api/curriculum/documents/<id>/process/`** (Admin only): Extracts text (`pymupdf` + REB font-span decoding), tables (`pdfplumber`), OCR fallback (`pytesseract` when installed), chapters/topics, and retrieval chunks.
- **`GET /api/curriculum/documents/<id>/pages/`** (Authenticated): Paginated `DocumentPage` rows for a document.
- **`GET, POST /api/curriculum/chapters/`** (GET: Authenticated, POST: Admin): List chapters with topics (`?q=` search supported).
- **`GET, PATCH, DELETE /api/curriculum/chapters/<id>/`** (GET: Authenticated, Write: Admin): Retrieve or edit chapter metadata.
- **`GET /api/curriculum/chapters/<id>/pages/`** (Authenticated): Paginated extracted textbook pages for a chapter.
- **`GET, POST /api/curriculum/topics/`** & **`GET, PATCH, DELETE /api/curriculum/topics/<id>/`**: Topic CRUD.
- **`GET /api/curriculum/search/?q=<query>&chapter=<id>`** (Authenticated): Keyword search over verified `ContentChunk` passages with book/PDF page metadata.

## 4. AI Tutor & RAG Engine (`/api/tutor/`)
- **`GET /api/tutor/config/`** (Authenticated): Safe status of `gemini`, `openai`, and `ollama` providers without leaking API keys.
- **`GET, POST /api/tutor/sessions/`** (Authenticated): List or create user-owned study sessions.
- **`GET, DELETE /api/tutor/sessions/<id>/`** (Authenticated owner): Inspect message history or delete session.
- **`POST /api/tutor/ask/`** (Authenticated):
  - Request body: `{ session_id?, chapter_id?, topic_id?, language: "en"|"rw", mode: "hint"|"check_mistake"|"explain"|"practice", question, student_attempt?, reveal_answer? }`.
  - Runs safety/injection/PII filter -> bilingual hybrid RAG retrieval -> abstention gate -> configured AI provider.
  - Returns `200` with structured `{ hint, explanation, steps, final_answer, ask_learner_prompt, practice_question, citations, suggested_followups, teacher_check_notice }`, or `503` with retrieved textbook citations if provider credentials are not yet configured.
- **`GET, POST /api/tutor/feedback/`** (POST: Authenticated, GET: Teacher / Admin): Submit or review `helpful` / `needs_review` / `incorrect` tutor ratings.

## 5. Student Learning & Progress (`/api/learning/`)
- **`GET /api/learning/dashboard/`** (Authenticated): Overall topic completion percentage, Continue Learning target, recently studied topics, and per-chapter progress.
- **`GET /api/learning/chapters/<id>/study/`** (Authenticated): Structured study bundle (`topics`, `key_notes`, `examples`, `exercises`, `tables`, `pages`) used both online and for offline IndexedDB caching.
- **`POST /api/learning/topics/<id>/progress/`** (Authenticated): Marks `{ completed: true|false }` for a topic.
- **`GET /api/learning/teacher-progress/`** (Teacher / Admin): Non-PII student completion percentages and last study timestamps.
