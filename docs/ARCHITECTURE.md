# Architecture

## System overview

```
Browser ──► Next.js frontend (:3000) ──► FastAPI backend (:8000)
                                            ├── PostgreSQL 16 (state)
                                            ├── Redis 7 (cache + Celery broker)
                                            ├── Celery worker (TTS / image / render / upload)
                                            ├── AI providers (OpenAI / Anthropic / Gemini)
                                            └── YouTube Data API v3 (OAuth upload / analytics)
```

## Components

### Frontend (`frontend/`, Next.js + TypeScript)

Pages: dashboard, projects, pipeline (per-stage approval UI), media library,
scheduler, analytics, settings (providers, YouTube connection). Talks to the
API only, with the JWT stored per the frontend's auth design. `NEXT_PUBLIC_API_URL`
points at the API.

### Backend (`backend/`, FastAPI + SQLAlchemy 2)

Layered by router / service / provider:

- **Routers** (`backend/app/api/`, verified): `auth`, `projects`,
  `approvals`, `research`, `scripts`, `storyboards`, `voice`, `visuals`,
  `rendering`, `thumbnails`, `seo`, `uploads`, `scheduling`, `channels`,
  `providers`, `settings`, `analytics`, `users`, `notifications`, `usage`.
  See [API.md](API.md) for the endpoint tables. Note: `backend/app/main.py`
  (the entry point mounting these routers under `/api/v1`) does not exist
  yet — the test suite assembles the app from the routers.
- **Services** (`backend/app/services/`, verified): `approval_service`
  (stage machine), `script_service`, `seo_service`, `video_service`,
  `youtube_service`, `research_service`, `analytics_service`,
  `storage_service`, `storyboard_service`, `thumbnail_service`,
  `visual_service`, `voice_service`.
- **Providers** (`backend/app/providers/`, verified): `llm`
  (OpenAI/Anthropic/Gemini + Mock, `get_llm_provider`),
  `tts` (OpenAI/Edge/Mock), `image` (OpenAI/Stability/Mock), `music`,
  `video`, plus `base` (`ProviderNotConfigured`, `run_fallback_chain`).
  A provider that is not configured raises `ProviderNotConfigured`
  ("…is not configured: no API key set") — never silent fake output.
- **Models** (`backend/app/models/`): SQLAlchemy models; **schemas**
  (`backend/app/schemas/`): Pydantic v2 request/response models.
- **Core** (`backend/app/core/`): config (env), security (JWT, password
  hashing, Fernet encryption for OAuth tokens), rate limiting, logging.

### Worker (Celery + Redis)

Long jobs run async so the API stays responsive: TTS synthesis, image
generation, video render (FFmpeg), YouTube upload, analytics import.
Job state is stored in the `jobs` table and polled by the frontend.
Celery Beat handles scheduled publishes.

### Data

PostgreSQL 16 in dev/prod; SQLite in-memory in tests only. Alembic
migrations in `backend/alembic/`. Media files: local `media/` in dev,
S3/R2 in production (`S3_*` env vars). See [DATABASE.md](DATABASE.md).

## Pipeline stage machine

```
IDEA → RESEARCH → SCRIPT → STORYBOARD → VOICE → VISUALS → EDITING → SEO
  → QUALITY_CHECK → HUMAN_APPROVAL → UPLOAD → SCHEDULE → PUBLISH
```
(`PipelineStage` in `backend/app/models/content.py`; the frontend
`PIPELINE_STAGES` in `frontend/lib/types.ts` mirrors this with
VOICEOVER/THUMBNAIL/PUBLISH_APPROVAL/PUBLISHED labels.)

- A project holds its current stage (`Project.stage`); `advance_project()`
  moves exactly one step via `next_stage()` (verified in
  `tests/test_approval_workflow.py`).
- Each approval is a row in `approvals` with a `kind`
  (`ApprovalKind`: `stage` / `upload` / `publish`) and a `status`
  (`ApprovalStatus`: `pending` / `approved` / `rejected` /
  `revision_requested`). `decide()` maps `approve` / `reject` /
  `request_revision` to those statuses and raises `ValueError` on an
  unknown decision.
- `upload` and `publish` approvals are **separate kinds / separate rows**:
  approving an UPLOAD approval leaves the PUBLISH approval `pending`.
  Nothing goes public without its own publish approval — enforced in
  the service layer and covered by `tests/test_approval_workflow.py`.
- Only `owner` / `admin` / `reviewer` can decide an approval
  (`require_role` on the decide endpoint).

## Auth & authorisation

JWT (HS256, `JWT_SECRET`), access tokens with `JWT_EXPIRE_MINUTES`.
Roles (`Role` in `backend/app/models/user.py`): `owner`, `admin`,
`editor`, `reviewer`, `viewer`. Only owner/admin/reviewer can decide an
approval (`require_role` on the decide endpoint). Passwords hashed
(`hash_password` in `backend/app/core/security.py`). YouTube OAuth tokens
encrypted with `ENCRYPTION_KEY` (Fernet) — see
`encrypt_token`/`decrypt_token` in `core/security.py` and
`youtube_service.encrypt_oauth_token`.

## Failure modes

| Failure | Behaviour |
|---|---|
| No AI key configured | 503 `provider_not_configured`, job fails visibly |
| Primary LLM fails | One fallback attempt with the next configured provider, then the job fails with an error |
| YouTube quota exhausted | Upload job fails with the quota error; video stays in `upload` stage, retryable |
| Worker down | Jobs stay `pending`; API reports worker status on `/health` |
| DB down | API `/health` reports degraded; requests fail fast, no partial writes |

## Scaling notes

- Stateless API: scale `api` replicas behind nginx; Celery workers scale
  independently for render-heavy loads.
- Render jobs are CPU/FFmpeg-bound — give the worker more CPU before
  adding API replicas.
- Move `media/` to S3/R2 before running more than one API/worker host.
