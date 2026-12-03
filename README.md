# Imizi AI Tutor

**Bilingual (English & Kinyarwanda) AI-Powered Senior 4 Mathematics Learning Platform for Rwanda**

Imizi AI Tutor is a curriculum-grounded learning platform designed for Rwandan secondary school (Senior 4) students studying Core Mathematics. It pairs a mobile-friendly React + TypeScript + Tailwind CSS Progressive Web App (PWA) with a Django REST Framework backend, a PDF/table/OCR curriculum pipeline, and a configurable Retrieval-Augmented Generation (RAG) tutoring engine.

---

## Key Capabilities

- **Curriculum-Grounded Explanations:** Answers are anchored in the official Rwanda Education Board (REB) *Mathematics Senior 4 Student's Book* with explicit document and page citations (`Book p. X / PDF p. Y`).
- **Patient Mathematics Pedagogy:** Gives a small hint first, asks the learner to try, checks student working to diagnose mistakes step by step, suggests a similar practice question, and abstains cleanly when evidence is insufficient.
- **English & Kinyarwanda (`EN` / `RW`):** Instant language switching across the UI and AI explanations without losing learning progress or corrupting mathematical symbols.
- **Role-Based Portals & Child Protection:** Minimal-PII Student registration (no email, phone, or national ID required), Teacher classroom/progress/feedback overview, and Administrator user/curriculum management, backed by input safety, prompt-injection, and anti-cheating guardrails.
- **Offline Prototype Support (PWA):** Installable web app using IndexedDB to cache up to 5 chapters for offline reading, with an explicit offline status banner clarifying that AI chat and progress sync require internet connectivity.
- **Configurable AI Providers:** Switch between **Google Gemini** (`gemini-2.5-flash`), **OpenAI-compatible APIs**, or **local Ollama** (`qwen2.5:7b-instruct`) via `.env`.

---

## System Architecture

```mermaid
flowchart LR
  U["Student / Teacher / Admin (Mobile & Desktop PWA)"] --> FE["React + TypeScript + Tailwind + SW/IndexedDB"]
  FE -->|"HTTPS + JWT Bearer"| API["Django REST Framework API"]
  API --> ACC["apps/accounts & apps/core (RBAC, Minimal PII, Audit Logs)"]
  API --> CUR["apps/curriculum (PyMuPDF + pdfplumber + OCR + Chunks)"]
  API --> LRN["apps/learning (Study Packs & Topic Progress)"]
  API --> TUT["apps/tutor (Safety Guardrails + Hybrid BM25/Vector RAG)"]
  CUR --> DB[("SQLite (Dev) / PostgreSQL (Prod)")]
  LRN --> DB
  ACC --> DB
  TUT --> DB
  TUT -->|"Configurable AI_PROVIDER"| LLM["Gemini / OpenAI-Compatible / Local Ollama"]
```

---

## Project Folder Structure

```text
IMIZI AI TUTOR/
├── .env.example                 # Environment variable template (never commit .env)
├── .gitignore
├── README.md
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/                  # Django settings, URLs, WSGI/ASGI
│   └── apps/
│       ├── core/                # /api/health/ and SystemActivityLog
│       ├── accounts/            # Minimal-PII User model, JWT auth, RBAC permissions
│       ├── curriculum/          # PDF upload, PyMuPDF/pdfplumber/OCR extraction, 10 S4 chapters
│       ├── tutor/               # Safety filters, bilingual RAG, Gemini/OpenAI/Ollama adapters
│       └── learning/            # Study pack parser, topic progress, teacher progress overview
├── frontend/
│   ├── public/                  # PWA manifest.webmanifest, icon.svg, service worker sw.js
│   ├── vitest.config.ts
│   └── src/
│       ├── __tests__/           # Vitest + React Testing Library UI tests
│       ├── components/          # Layout (with offline banner), Navbar, ProtectedRoute
│       ├── context/             # AuthContext, LanguageContext (EN/RW)
│       ├── hooks/               # useOnlineStatus
│       ├── i18n/                # English & Kinyarwanda UI dictionary
│       ├── pages/               # Landing, Auth, Dashboards, Chapters, Learning, AI Tutor
│       └── services/            # Typed API clients + IndexedDB offlineStorage (max 5 chapters)
├── evaluation/
│   ├── curriculum_questions.json    # 32 EN/RW questions across all 10 S4 chapters
│   ├── adversarial_prompts.json     # 28 safety, injection, PII, cheating, & abstention prompts
│   ├── run_evaluation.py            # Automated local + optional live-LLM evaluation runner
│   └── MODEL_COMPARISON_REPORT.md   # Scoring rubric & 3-model comparison template
└── docs/
    ├── API_DOCUMENTATION.md     # Complete REST endpoint reference
    └── DEPLOYMENT.md            # Production, PostgreSQL, HTTPS PWA, & OCR deployment guide
```

---

## 30-Minute Local Setup Guide

### Prerequisites
- Python 3.11+ (verified on Python 3.14)
- Node.js 20+ and npm 10+
- Optional: Tesseract OCR (`tesseract` on PATH or `TESSERACT_CMD` in `.env`) for scanned PDFs

### 1. Environment Configuration
```bash
cp .env.example .env
```
Add your `GEMINI_API_KEY` (or configure `AI_PROVIDER=openai` / `AI_PROVIDER=ollama`) inside `.env`. Leave `DATABASE_URL` blank to use local SQLite (`backend/db.sqlite3`).

### 2. Backend Setup & Textbook Ingestion
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py ingest_curriculum_pdf path/to/Math_S4_SB.pdf
python manage.py runserver 8000
```

### 3. Frontend Setup
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Testing & Evaluation

### Backend Tests
```bash
backend\.venv\Scripts\python.exe backend\manage.py test apps --verbosity=2
```

### Curriculum & Adversarial Evaluation Suite
```bash
# Local deterministic retrieval + safety/abstention check (no API key required):
backend\.venv\Scripts\python.exe evaluation\run_evaluation.py

# Optional live LLM evaluation (requires API key or local Ollama):
backend\.venv\Scripts\python.exe evaluation\run_evaluation.py --live --provider gemini --model gemini-2.5-flash
```

### Frontend Tests & Build
```bash
npm --prefix frontend test
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

---

## Documentation Index
- [REST API Documentation](docs/API_DOCUMENTATION.md)
- [Production & Mobile Deployment Guide](docs/DEPLOYMENT.md)
- [Evaluation Rubric & 3-Model Comparison Report](evaluation/MODEL_COMPARISON_REPORT.md)
