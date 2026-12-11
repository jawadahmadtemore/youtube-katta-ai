# Changelog

All notable changes to YouTube AI Autopilot are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.1.0] — 2026-12-11

> Verified by the coordinator: pytest 139 passed, 0 failed; `tsc --noEmit`
> 0 errors; `npm run build` succeeded (25/25 pages); Alembic 0001 → 0003
> verified on SQLite. Live Postgres/Redis and live provider API calls
> still need real keys/deployment — see BUILD_REPORT.md.

### Added

- README / repository fix: the live public repo is now
  `jawadahmadtemore/youtube-katta-ai` (v0.1.0 pushed 2026-12-11); the
  old incorrect repo notice and clone URL are corrected.
- Real FFmpeg render execution with retries (max 3, backoff), progress
  and output-path tracking; missing ffmpeg fails clearly, never fakes success.
- Redis-backed rate limiting (slowapi) with in-memory fallback.
- Wired Stability / Runway / music providers (real HTTP interfaces,
  mocked in tests; mock providers kept).
- Shorts pipeline: Shorts script variant, 9:16 render preset, auto-clip
  helper, `is_shorts` flag, `POST /shorts/*` endpoints, Alembic 0003.
- Analytics import (YouTube Analytics API) + cost/quota alerts at 80%
  of the configured daily limit.
- Pashto / Dari i18n (frontend locales + language switcher, RTL) and
  Pashto/Dari script prompts; Telegram notifications wired into the
  approval, upload and publish API routes.

### Fixed

- 6 pre-existing v1.0 TypeScript errors (editor page Axios response
  handling, `FolderVideo` → `FileVideo` import); added `@types/jest`.
- Test fake-ffmpeg runner no longer writes a stray `-version` file.

## [0.1.0] — 2026-12-10

### Added

- Initial release (v0.1.0).
- Project workspaces: create/manage projects with niche, audience, tone
  and language settings.
- Full pipeline: research → script → voice → images → video → SEO →
  review → upload → published, with human approval at every stage.
- Approval workflow: approve / reject / request-revision per stage, with
  upload approval kept separate from publish approval — nothing goes
  public on YouTube without explicit publish approval.
- AI generation with OpenAI, Anthropic and Google Gemini, with provider
  fallback and a clear `provider_not_configured` error when no key is set.
- Text-to-speech voiceover, AI image generation, FFmpeg video rendering
  (16:9, 9:16, 1:1), background music.
- SEO toolkit: title variants, description, tags, thumbnail text.
- YouTube integration: Google OAuth, upload, scheduling, status polling,
  analytics import (YouTube Data API v3).
- Scheduling: one-off and recurring publish slots (Celery Beat).
- JWT authentication and role-based access control (owner / admin / member).
- Audit log for approvals, uploads and settings changes.
- Docker Compose stack: PostgreSQL 16, Redis 7, API, Celery worker,
  Next.js frontend; production override without exposed database ports.
- Docs: architecture, database, API, deployment, security and user guide.
- Test suite: auth, projects, approval workflow, mocked providers,
  mocked YouTube client, script engine, SEO, video pipeline, security
  and API smoke tests (pytest, in-memory SQLite).
- GitHub Actions: CI (pytest + lint), lint (ruff/black + ESLint),
  Docker image builds; bug-report / feature-request issue templates
  and a pull-request template.

### Known limitations (v0.1.0)

- YouTube Data API default quota (10,000 units/day) applies to uploads
  and analytics; large channels may need a quota increase from Google.
- Video rendering requires FFmpeg on the host/worker image.
- Live Postgres/Redis and real provider keys are not verified by the
  mocked test suite — verify on a real deployment before relying on it.
