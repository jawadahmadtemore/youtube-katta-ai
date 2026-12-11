# YouTube AI Autopilot — Professional

An AI-powered YouTube automation platform: research a niche, generate scripts,
voiceovers, images, video and music, approve every stage, then upload and
schedule to YouTube — with analytics to close the loop.

> **Status:** v1.1.0 — small-step updates (real FFmpeg renders, Shorts,
> Redis rate limiting, wired Stability/Runway/music providers, analytics +
> cost alerts, Pashto/Dari i18n, Telegram notifications). Backend (`backend/`)
> and frontend (`frontend/`) are built separately; this repository contains
> the docs, infrastructure, tests and GitHub automation for the whole platform.
>
> **GitHub:** the live public repository is
> [jawadahmadtemore/youtube-katta-ai](https://github.com/jawadahmadtemore/youtube-katta-ai).
> v0.1.0 was pushed there on 2026-12-11 (commit `33db45c`, "YouTube AI
> Autopilot Professional v0.1.0 — initial release"). See
> [GitHub upload](#github-upload) for the Termux push flow.

## Overview

YouTube AI Autopilot turns one idea into a published, scheduled video:

1. **Create a project** — niche, audience, language, channel.
2. **Research** — trending topics, keywords, competitor titles (AI-assisted).
3. **Script** — AI script generation with hooks, chapters and CTAs.
4. **Approve** — every stage needs explicit human approval. Nothing is
   published without it (see `tests/test_approval_workflow.py`).
5. **Produce** — text-to-speech voiceover, AI images, video render,
   background music.
6. **SEO** — titles, description, tags, thumbnail text.
7. **Upload / schedule** — to YouTube via OAuth, or schedule for later.
8. **Analytics** — views, watch time, CTR per video and per project.

## Architecture

```
                          +------------------+
                          |  Next.js frontend|
                          |  (frontend/, :3000)|
                          +--------+---------+
                                   | REST / JWT
                          +--------v---------+
                          |  FastAPI backend |
                          |  (backend/, :8000)|
                          +--+----+----+-----+
                             |    |    |
              +--------------+    |    +--------------+
              |                   |                   |
     +--------v--------+ +--------v--------+ +--------v--------+
     | PostgreSQL 16   | | Redis 7         | | Celery worker   |
     | projects, users,| | cache, queues,  | | render / upload |
     | scripts, jobs   | | rate limits     | | / TTS jobs      |
     +-----------------+ +-----------------+ +-----------------+
              |                   |
     +--------v--------+ +--------v--------+
     | AI providers    | | YouTube Data    |
     | OpenAI /        | | API v3 + OAuth  |
     | Anthropic /     | | (upload,        |
     | Gemini / TTS /  | | schedule,       |
     | image / video / | | analytics)      |
     | music           | +-----------------+
     +-----------------+
```

- **API** — FastAPI, SQLAlchemy 2, Alembic migrations, JWT auth, RBAC.
- **Worker** — Celery + Redis for long jobs (TTS, image, render, upload).
- **Frontend** — Next.js (App Router), TypeScript, Tailwind.
- **Storage** — local `media/` in development; S3 / Cloudflare R2 in production.
- **Reverse proxy** — nginx example in `infra/nginx.conf`.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[docs/DATABASE.md](docs/DATABASE.md).

## Features

- Multi-project workspaces with per-project settings (niche, tone, language).
- Pipeline stages: `IDEA → RESEARCH → SCRIPT → STORYBOARD → VOICE →
  VISUALS → EDITING → SEO → QUALITY_CHECK → HUMAN_APPROVAL → UPLOAD →
  SCHEDULE → PUBLISH`, each gated by approval.
- Approval workflow with reject / request-revision, and a separate
  **upload approval** distinct from **publish approval** — a video can be
  uploaded as unlisted/private but never goes public without publish approval.
- AI providers with fallback and a clear `not configured` error when no
  provider key is set (no silent fake output).
- TTS (OpenAI / Edge-style voices), image generation, video rendering
  (16:9, 9:16, 1:1), background music.
- SEO toolkit: title variants, description, tags, thumbnail text, keyword score.
- YouTube OAuth (per-user tokens, encrypted at rest), upload, scheduling,
  status polling, analytics import.
- Scheduling: one-off and recurring publish slots.
- Audit log for every approval, upload and settings change.

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Celery, Pydantic v2 |
| Frontend | Next.js 14+, TypeScript, Tailwind CSS |
| Database | PostgreSQL 16 (SQLite in tests only) |
| Queue / cache | Redis 7, Celery |
| AI | OpenAI, Anthropic, Google Gemini (configurable, any subset) |
| Media | FFmpeg (video), Pillow (images) |
| Infra | Docker, Docker Compose, nginx, Prometheus + Grafana |

## Installation

### Prerequisites

- Python 3.12+, Node.js 20+, Docker + Docker Compose (for the Docker path),
  FFmpeg, PostgreSQL 16 and Redis 7 (only for the local path — Docker provides them).

### Local (development)

```bash
git clone https://github.com/jawadahmadtemore/youtube-katta-ai.git
cd youtube-katta-ai
cp .env.example .env          # then fill in your keys — see Configuration
# Backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn backend.app.main:app --reload --port 8000
# Worker (second terminal, same venv)
celery -A backend.app.workers.celery_app.celery_app worker --loglevel=info
# Frontend (third terminal)
cd frontend && npm install && npm run dev
```

Open http://localhost:3000 (frontend) and http://localhost:8000/docs (API docs).

### Docker

```bash
cp .env.example .env          # fill in at least JWT_SECRET, ENCRYPTION_KEY and one AI key
docker compose up --build
```

This starts postgres, redis, api (`:8000`), worker and frontend (`:3000`).
See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and `docker-compose.prod.yml`
for production (no exposed database ports, restart policies).

## Configuration

Copy `.env.example` to `.env`. **Never commit `.env`** — it is in `.gitignore`.
All values in `.env.example` are placeholders only; there are no real keys
anywhere in this repository.

### Environment variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | e.g. `postgresql+psycopg://user:password@localhost:5432/youtube_autopilot` |
| `REDIS_URL` | Yes | e.g. `redis://localhost:6379/0` |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | Yes | Usually same as `REDIS_URL` (`/1`, `/2`) |
| `JWT_SECRET` | Yes | Long random string for signing JWTs |
| `JWT_ALGORITHM` | No | Default `HS256` |
| `JWT_EXPIRE_MINUTES` | No | Default `1440` (24 h) |
| `ENCRYPTION_KEY` | Yes | Fernet key for encrypting YouTube OAuth tokens at rest |
| `OPENAI_API_KEY` | One AI key* | OpenAI (LLM, TTS, image) |
| `ANTHROPIC_API_KEY` | One AI key* | Anthropic Claude (LLM) |
| `GOOGLE_API_KEY` | One AI key* | Google Gemini (LLM) |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | For YouTube | Google Cloud OAuth client (see below) |
| `YOUTUBE_API_KEY` | For YouTube | YouTube Data API v3 key (research/analytics) |
| `YOUTUBE_REDIRECT_URI` | For YouTube | e.g. `http://localhost:8000/api/v1/youtube/oauth/callback` |
| `S3_BUCKET` / `S3_ENDPOINT_URL` / `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` / `S3_REGION` | Prod storage | S3 or Cloudflare R2; omit for local `media/` storage |
| `MEDIA_ROOT` | No | Default `./media` |
| `NEXT_PUBLIC_API_URL` | Yes (frontend) | e.g. `http://localhost:8000` |
| `NEXT_PUBLIC_APP_URL` | No | e.g. `http://localhost:3000` |
| `ENVIRONMENT` | No | `development` / `staging` / `production` |
| `LOG_LEVEL` | No | Default `INFO` |
| `CORS_ORIGINS` | No | Comma-separated, e.g. `http://localhost:3000` |
| `RATE_LIMIT_PER_MINUTE` | No | Default `60` |
| `MAX_UPLOAD_MB` | No | Default `512` |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` | No | Optional email notifications |
| `SENTRY_DSN` | No | Optional error tracking |
| `PROMETHEUS_ENABLED` | No | Default `false` locally |

\* At least one LLM provider key is required for script/research generation.
If none is configured the API returns a clear `provider_not_configured`
error — it never fabricates output. See [AI provider configuration](#ai-provider-configuration).

### Database setup + migrations

```bash
# Docker: postgres is created automatically from docker-compose.yml
# Local: create the database once
createdb youtube_autopilot
# Apply migrations (Alembic, from the repo root)
alembic upgrade head
# Create a new migration after changing models
alembic revision --autogenerate -m "describe change"
alembic upgrade head
# Roll back one step (careful — data loss is possible)
alembic downgrade -1
```

See [docs/DATABASE.md](docs/DATABASE.md) for the table list and ER description.

## Running locally

```bash
uvicorn backend.app.main:app --reload --port 8000   # API + http://localhost:8000/docs
celery -A backend.app.workers.celery_app.celery_app worker --loglevel=info
celery -A backend.app.workers.celery_app.celery_app beat --loglevel=info   # scheduled publishes
cd frontend && npm run dev
```

## Docker deployment

```bash
docker compose up --build -d
docker compose logs -f api worker
docker compose exec api alembic upgrade head
docker compose down            # stop; add -v to remove volumes/data
# Production override (no exposed DB ports, restart: unless-stopped)
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Backups: `./infra/backup.sh` (pg_dump). Monitoring: Prometheus +
Grafana skeletons in `infra/monitoring/`. Details in
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) and [infra/README.md](infra/README.md).

## Testing

```bash
pip install -r requirements-dev.txt
pytest                    # backend tests in tests/ (SQLite in-memory, mocked providers)
pytest tests/test_approval_workflow.py -v
cd frontend && npm test   # frontend smoke test: frontend/tests/smoke.test.ts
```

Tests import the real backend via `sys.path` insertion in
`tests/conftest.py`: the app is assembled from the real routers in
`backend/app/api/` (mounted under `/api/v1`, since `backend/app/main.py`
does not exist yet) on an in-memory SQLite database, service tests call
the real functions in `backend/app/services/*` and
`backend/app/providers/*`, and providers and the YouTube client are
mocked. See [tests/README.md](tests/README.md).

## AI provider configuration

Set **only the keys you have**; the platform picks the configured provider
per task, in this order unless overridden per project: OpenAI → Anthropic →
Gemini. Provider fallback: if the primary provider fails, the next
configured provider is tried once, then the job fails with an error —
it never returns placeholder text as if it were generated.

| Provider | Env var | Used for |
|---|---|---|
| OpenAI | `OPENAI_API_KEY` | Script, research, SEO, TTS, image |
| Anthropic | `ANTHROPIC_API_KEY` | Script, research, SEO |
| Google Gemini | `GOOGLE_API_KEY` | Script, research, SEO |
| TTS | `OPENAI_API_KEY` (or provider TTS key) | Voiceover; voice + speed per project |
| Image | `OPENAI_API_KEY` | Thumbnails / scene images |
| Video | FFmpeg (local, no key) | Render from images + audio |
| Music | local library / licensed files in `media/music/` | Background music (no key) |

Per-project overrides (provider, model, voice, aspect ratio) live in the
project settings — see [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## Google OAuth + YouTube API setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → create
   a project.
2. **APIs & Services → Library**: enable **YouTube Data API v3**.
3. **APIs & Services → Credentials → Create Credentials → OAuth client ID**
   → application type **Web application**.
4. Add authorised redirect URI exactly matching `YOUTUBE_REDIRECT_URI`
   (e.g. `http://localhost:8000/api/v1/youtube/oauth/callback`).
5. Copy the **Client ID** → `GOOGLE_CLIENT_ID` and **Client secret** →
   `GOOGLE_CLIENT_SECRET` in `.env`.
6. **Create Credentials → API key** → restrict it to YouTube Data API v3 →
   `YOUTUBE_API_KEY`.
7. In the app: **Settings → YouTube → Connect** → sign in with the channel's
   Google account and grant `youtube.upload` + `youtube.readonly` scopes.
   Tokens are encrypted with `ENCRYPTION_KEY` before storage.
8. If Google shows an "unverified app" warning during testing, add your
   account under **OAuth consent screen → Test users**.

## GitHub upload

The live public repository is
[jawadahmadtemore/youtube-katta-ai](https://github.com/jawadahmadtemore/youtube-katta-ai).
v0.1.0 was pushed there from Termux on 2026-12-11 (commit `33db45c`).

To push an update from Termux (phone), use a classic personal access
token (PAT) with `repo` scope as the password — never your GitHub
account password:

```bash
# First time: clone the live repo, then copy the updated project files into it
git clone https://github.com/jawadahmadtemore/youtube-katta-ai.git
cd youtube-katta-ai
# ... copy the new/changed files in (e.g. unzip the new release ZIP over this folder) ...
git add .
git commit -m "YouTube AI Autopilot v1.1.0"
git push origin main
# Username: jawadahmadtemore
# Password: paste your classic PAT (repo scope)
```

If the remote already exists, check it first: `git remote -v`. If you use
SSH instead, replace the remote URL with
`git@github.com:jawadahmadtemore/youtube-katta-ai.git`.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `provider_not_configured` | No AI key set — add at least one of `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY` |
| `alembic` can't find DB | `DATABASE_URL` wrong or postgres not running — `docker compose up -d db` / check the URL |
| Frontend can't reach API | `NEXT_PUBLIC_API_URL` wrong; API must be on `:8000` and in `CORS_ORIGINS` |
| YouTube OAuth redirect mismatch | Redirect URI in Google Cloud must match `YOUTUBE_REDIRECT_URI` exactly |
| Upload fails with quota error | YouTube Data API default quota is 10,000 units/day; check Google Cloud quotas |
| Celery jobs stuck in PENDING | Redis down or worker not running — `docker compose logs worker` |
| Video render fails | FFmpeg missing — install it (`apt install ffmpeg` / `brew install ffmpeg`) |
| `ENCRYPTION_KEY` error on start | Must be a valid Fernet key; generate with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| Tests fail on import | Run from the repo root so `tests/conftest.py` can insert it on `sys.path` |

## Folder structure

```
youtube-ai-autopilot-professional/
├── backend/                 # FastAPI app (built separately — do not edit here)
├── frontend/                # Next.js app (built separately) + frontend/tests/
├── docs/                    # ARCHITECTURE, DATABASE, API, DEPLOYMENT, SECURITY, USER_GUIDE
├── infra/                   # nginx.conf, backup.sh, monitoring/, README
├── tests/                   # pytest suite (FastAPI TestClient + mocks)
├── .github/                 # CI, lint, Docker workflows, issue/PR templates
├── docker-compose.yml       # dev stack: postgres, redis, api, worker, frontend
├── docker-compose.prod.yml  # production override
├── .env.example             # placeholders only — copy to .env
├── pytest.ini               # pytest configuration
├── requirements-dev.txt     # pytest, httpx, pytest-asyncio
├── README.md  LICENSE  CONTRIBUTING.md  SECURITY.md
├── CODE_OF_CONDUCT.md  CHANGELOG.md  .gitignore  .dockerignore
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: see
[SECURITY.md](SECURITY.md) — do not open a public issue for a vulnerability.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 jawadahmadtemore.
