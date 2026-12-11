# YouTube AI Autopilot — Backend

FastAPI + SQLAlchemy 2 + Alembic + Celery/Redis. PostgreSQL in production, SQLite fallback for dev/tests.

## Run (dev)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # fill in SECRET_KEY, DATABASE_URL, provider keys
alembic upgrade head
uvicorn app.main:app --reload --port 8000
celery -A app.workers.celery_app.celery_app worker --loglevel=info
```
Docs: http://localhost:8000/docs — Health: `GET /health`

## Layout
- `app/main.py` — app, CORS, rate limiting, routers under `/api/v1`
- `app/core/` — settings, JWT/bcrypt/Fernet security, RBAC deps, logging
- `app/models/` — users/orgs, projects/ideas/scripts/storyboards, production, YouTube/analytics
- `app/services/` — research, script, storyboard, voice, visuals, video (FFmpeg), thumbnails, SEO, YouTube, approvals, analytics, storage (local/S3)
- `app/providers/` — LLM/TTS/image/video/music adapters; real adapters raise `ProviderNotConfigured` without a key, Mock providers let the pipeline run in tests
- `app/workers/` — Celery app + tasks (research, script, voice, render, upload, analytics)

## Notes / limits
- No secrets are hardcoded; all keys come from env / encrypted `api_credentials`.
- Render tasks build a real FFmpeg command and store it; actual FFmpeg execution runs on the worker host where FFmpeg is installed.
- YouTube uploads use the mock client unless a channel OAuth token is connected; the real client uses `google-api-python-client`.
- The `app/tasks/` package re-exports `app.workers.tasks` for compatibility.
