# Database

PostgreSQL 16 in development/production; SQLite in-memory in tests
(the test suite creates all tables from `Base.metadata` — see
`tests/conftest.py`). Migrations: Alembic (`backend/alembic/`),
`alembic upgrade head` to apply.

> Table list verified against `backend/app/models/__init__.py` and the
> model files. Column names below are the main ones; see the model
> files for the full definitions.

## Entity-relationship description

```
organizations ──< users ──< projects ──< video_ideas, research,
  │               │           │           scripts ──< script_versions,
  │               │           │           storyboards ──< scenes,
  │               │           │           voiceovers, media_assets,
  │               │           │           render_jobs, thumbnails,
  │               │           │           seo_metadata, approvals,
  │               │           │           upload_jobs,
  │               │           │           scheduled_publications
  │               │           └──< youtube_channels ──< oauth_connections
  │               └──< api_credentials, teams ──< team_memberships
  └──< ai_providers, usage_records, notifications, audit_logs,
      analytics_snapshots (per video)
```

- An **organization** has many **users** and **projects**; a project is
  owned by one user and scoped to its organization (cross-org access
  returns 404 in the API).
- A **project** carries the pipeline stage (`Project.stage`,
  `PipelineStage` enum) and owns all content: ideas, research, scripts,
  storyboard, voiceovers, media, render jobs, thumbnails, SEO, approvals
  and upload jobs.
- **Approvals** are the audit trail: one row per approval request, with
  `kind` (`stage` / `upload` / `publish`) and `status` (`pending` /
  `approved` / `rejected` / `revision_requested`).
- **Upload jobs** record YouTube uploads (`youtube_video_id`, privacy,
  status); **scheduled publications** record timed publishes.
- **OAuth connections** hold encrypted YouTube tokens per channel.

## Tables

| Table | Key columns | Purpose |
|---|---|---|
| `organizations` | id, name, slug (unique), plan | Tenant / workspace |
| `users` | id, email (unique), hashed_password, full_name, role, organization_id, is_active | Accounts; roles `owner`/`admin`/`editor`/`reviewer`/`viewer` |
| `teams` / `team_memberships` | team, user, role | Team grouping inside an org |
| `api_credentials` | id, user_id, provider, encrypted value | Stored provider credentials |
| `projects` | id, organization_id, owner_id, channel_id, title, description, niche, language, type, status, stage | Workspace + pipeline position |
| `video_ideas` | id, project_id, title, angle, score, status | Research ideas |
| `research` | id, project_id, topic, sources | Research output |
| `scripts` / `script_versions` | id, project_id, title, body, format, language, word_count, version | Script + version history |
| `storyboards` / `scenes` | id, project_id/storyboard_id, order, title, narration, visual_prompt | Scene plan |
| `voiceovers` | id, project_id, voice, audio path | TTS output |
| `media_assets` | id, project_id, kind (`image`/`video`/`audio`/`music`), storage_key, url | Generated media |
| `render_jobs` | id, project_id, aspect_ratio, resolution, status, ffmpeg_command, output_key | FFmpeg render jobs |
| `thumbnails` | id, project_id, image path, selected | Thumbnail options |
| `seo_metadata` | id, project_id, title, description, tags, score | SEO package per project |
| `approvals` | id, project_id, stage, kind (`stage`/`upload`/`publish`), status, requested_by_id, decided_by_id, note | Approval history / audit trail |
| `youtube_channels` | id, youtube_channel_id, title, handle | Connected channels |
| `oauth_connections` | id, channel_id, encrypted tokens | YouTube OAuth tokens (encrypted) |
| `upload_jobs` | id, project_id, channel_id, youtube_video_id, privacy, status | YouTube uploads |
| `scheduled_publications` | id, project_id, publish_at, timezone, status | Scheduled publishes |
| `analytics_snapshots` | id, video_id, views, likes, comments, watch_time_minutes, ctr | Periodic metrics |
| `ai_providers` | id, name, kind, model, is_enabled, priority | Configured AI providers |
| `usage_records` | id, provider, units, cost | Provider usage / cost |
| `notifications` | id, user_id, message, read | In-app notifications |
| `audit_logs` | id, user_id, action, entity, detail | Who did what, when |

## Migrations

```bash
alembic upgrade head                 # apply all
alembic revision --autogenerate -m "add x"   # new migration after model change
alembic downgrade -1                 # roll back one (check data impact first)
```

Never edit an applied migration in place — add a new one. Back up before
migrating production (`infra/backup.sh`).
