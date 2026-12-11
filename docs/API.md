# API Reference

Base URL: `http://localhost:8000` (or `NEXT_PUBLIC_API_URL`). Routers live
in `backend/app/api/` and are mounted under `/api/v1` (the prefix this
document assumes).

> **Note:** `backend/app/main.py` (the FastAPI entry point that mounts
> these routers and serves `/health` and `/docs`) does not exist yet in
> this repo — the test suite assembles the app from the routers
> (`tests/conftest.py`). Once `main.py` lands, the live Swagger docs
> (`GET /docs`) are authoritative; this file was verified against the
> router sources listed below.

All endpoints except `POST /api/v1/auth/register`,
`POST /api/v1/auth/login` and `GET /health` require a JWT:
`Authorization: Bearer <token>`. Roles: `owner` / `admin` / `editor` /
`reviewer` / `viewer` (`backend/app/models/user.py` — `Role`).
Errors: `{ "detail": "..." }`; unconfigured providers surface as
`ProviderNotConfigured` ("…is not configured: no API key set").

## Health / Auth — `backend/app/api/auth.py` (`/auth`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Liveness: `{"status": "ok"}` (added by `main.py` / test app) |
| POST | `/api/v1/auth/register` | `{email, password (min 8), full_name, organization_name}` → 201 `UserOut` (role `owner`, new organization) |
| POST | `/api/v1/auth/login` | `{email, password}` → `{access_token, token_type: "bearer"}`; bad credentials 401 |
| GET | `/api/v1/auth/me` | Current user profile |

## Projects — `backend/app/api/projects.py` (`/projects`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/projects` | List projects in the user's organization |
| POST | `/api/v1/projects` | Create `{title, description, niche, language, type, target_duration_seconds, channel_id}` → 201, stage `IDEA` |
| GET | `/api/v1/projects/{id}` | Project detail (404 if another org's) |
| PATCH | `/api/v1/projects/{id}` | Update title/description/status/stage/niche |
| DELETE | `/api/v1/projects/{id}` | Delete → 204 |
| POST | `/api/v1/projects/{id}/advance` | Advance to the next pipeline stage |
| POST | `/api/v1/projects/{id}/ideas` | Add a video idea `{title, angle, score}` → 201 |
| GET | `/api/v1/projects/{id}/ideas` | List ideas |

## Approvals — `backend/app/api/approvals.py` (`/projects/{id}/approvals`)

Upload and publish approvals are **separate kinds**
(`ApprovalKind`: `stage` / `upload` / `publish`).

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/projects/{id}/approvals` | Request `{stage, kind}` → 201 `{id, stage, kind, status: "pending"}` |
| GET | `/api/v1/projects/{id}/approvals` | List approvals for the project |
| POST | `/api/v1/projects/{id}/approvals/{approval_id}/decide?decision=approve\|reject\|request_revision` | Decide (owner/admin/reviewer); body `{note}` |

## Pipeline content — all under `/api/v1/projects/{id}/…`

| Router | Prefix | Endpoints |
|---|---|---|
| `research.py` | `/research` | `POST ""` (create research), `GET ""` |
| `scripts.py` | `/scripts` | `POST ""` → 201 `ScriptOut`, `GET ""`, `GET "/{script_id}"`, `POST "/{script_id}/versions"` |
| `storyboards.py` | `/storyboards` | `POST ""`, `GET ""` |
| `voice.py` | `/voiceovers` | `POST ""`, `GET ""` |
| `visuals.py` | `/visuals` | `POST ""`, `GET ""` |
| `rendering.py` | `/renders` | `POST ""` → 201, `GET ""`, `GET "/{job_id}"`, `POST "/{job_id}/retry"` |
| `thumbnails.py` | `/thumbnails` | `POST ""`, `GET ""`, `POST "/{thumb_id}/select"` |
| `seo.py` | `/seo` | `POST ""`, `GET ""` |

## Upload / schedule / publish — `uploads.py`, `scheduling.py`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/projects/{id}/uploads` | Create upload `{channel_id, privacy, playlist_id, publish_at}` → 201; mock YouTube client uploads, status `published` only if `privacy == "public"`, otherwise `scheduled` |
| GET | `/api/v1/projects/{id}/uploads` | List upload jobs |
| POST | `/api/v1/projects/{id}/schedule` | Schedule a publication `{publish_at, timezone}` → 201 |
| GET | `/api/v1/projects/{id}/schedule` | List scheduled publications |
| POST | `/api/v1/projects/{id}/schedule/{item_id}/cancel` | Cancel a scheduled publication |

## Channels / providers / settings — `channels.py`, `providers.py`, `settings.py`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/channels` | List YouTube channels |
| POST | `/api/v1/channels` | Add a channel → 201 |
| POST | `/api/v1/channels/{id}/connect` | Connect (OAuth) a channel |
| GET | `/api/v1/channels/{id}/playlists` | Playlists for a channel |
| GET | `/api/v1/providers` | List configured AI providers |
| POST | `/api/v1/providers` | Add a provider → 201 |
| POST | `/api/v1/providers/{id}/test` | Test a provider connection |
| POST | `/api/v1/settings/credentials` | Store a credential (encrypted) → 201 |
| GET | `/api/v1/settings/credentials` | List credentials |
| GET | `/api/v1/settings` | Settings |

## Analytics / users / notifications / usage

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/analytics/summary` | Analytics summary |
| GET | `/api/v1/analytics/videos/{video_id}` | Per-video metrics |
| GET | `/api/v1/users` | User list |
| GET | `/api/v1/users/{id}` | User detail |
| PATCH | `/api/v1/users/{id}` | Update user (owner/admin only) |
| GET | `/api/v1/notifications` | Notifications |
| POST | `/api/v1/notifications/{id}/read` | Mark read |
| GET | `/api/v1/usage` | Usage records |
