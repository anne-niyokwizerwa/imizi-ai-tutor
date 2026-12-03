# Imizi AI Tutor — Production & Mobile Deployment Guide

## 1. Environment Configuration
Copy `.env.example` to `.env` and configure production values:
- `DJANGO_SECRET_KEY`: long random string (`python -c "import secrets; print(secrets.token_urlsafe(50))"`).
- `DJANGO_DEBUG=False`
- `DJANGO_ALLOWED_HOSTS=yourdomain.rw,api.yourdomain.rw`
- `DATABASE_URL=postgresql://user:password@host:5432/imizi_ai_tutor`
- `CORS_ALLOWED_ORIGINS=https://yourdomain.rw`
- `VITE_API_BASE_URL=https://api.yourdomain.rw/api`

### Choosing an AI Provider (`AI_PROVIDER`)
- **Google Gemini (Recommended)**: Set `AI_PROVIDER=gemini`, `GEMINI_API_KEY=...`, `GEMINI_MODEL=gemini-2.5-flash`.
- **OpenAI-Compatible (OpenAI / Groq / OpenRouter)**: Set `AI_PROVIDER=openai`, `OPENAI_API_KEY=...`, `OPENAI_BASE_URL=...`, `OPENAI_MODEL=...`.
- **Local Open-Source Model (Ollama)**: Install Ollama, run `ollama pull qwen2.5:7b-instruct`, and set `AI_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`.

Optional vector embedding pre-indexing:
```bash
python backend/manage.py index_embeddings
```

---

## 2. Backend Deployment (Django + PostgreSQL + Gunicorn)
1. Install Python dependencies (and `gunicorn` on Linux):
   ```bash
   pip install -r backend/requirements.txt gunicorn
   ```
2. Optional OCR support for scanned PDFs:
   ```bash
   # Ubuntu/Debian:
   sudo apt-get update && sudo apt-get install -y tesseract-ocr
   ```
   (On Windows, install Tesseract OCR and set `TESSERACT_CMD` in `.env`.)
3. Apply migrations, collect static files, create admin, and ingest the REB S4 Math PDF:
   ```bash
   python backend/manage.py migrate
   python backend/manage.py collectstatic --noinput
   python backend/manage.py createsuperuser
   python backend/manage.py ingest_curriculum_pdf /path/to/Math_S4_SB.pdf
   ```
4. Start Gunicorn behind Nginx / Caddy with HTTPS:
   ```bash
   cd backend && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
   ```

---

## 3. Frontend & PWA Deployment (React + Vite)
1. Build static production assets:
   ```bash
   cd frontend
   npm install
   npm run build
   ```
2. Serve `frontend/dist/` over **HTTPS** via Nginx, Cloudflare Pages, Netlify, or Vercel with SPA fallback (`try_files $uri /index.html;`).
3. **PWA Note:** Service workers (`/sw.js`) and Android/iOS "Add to Home Screen" installation require HTTPS (or `http://localhost` during local testing).
4. **Offline Prototype Scope:** Students can cache up to 5 chapters offline via IndexedDB (`MAX_OFFLINE_CHAPTERS = 5`). AI Tutor chat and progress synchronization remain online-only and display clear offline notices when disconnected.
