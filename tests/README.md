# Tests

Backend tests use FastAPI's `TestClient` against the real routers
(`backend/app/api/*`, assembled under `/api/v1` by `tests/conftest.py`
— `backend/app/main.py` does not exist yet) with an in-memory SQLite
database and mocked AI providers / YouTube client — no real keys, no
network calls. Service tests call the real pure functions directly.

## Run

```bash
pip install -r requirements-dev.txt
pytest                    # whole suite
pytest tests/test_approval_workflow.py -v
pytest -m "not slow"      # skip slow tests
```

## Layout

| File | Covers (real backend imports) |
|---|---|
| `conftest.py` | `sys.path` setup, fake env, in-memory SQLite, app assembled from real routers, `authed_client` fixture |
| `test_api_smoke.py` | Health + docs endpoints |
| `test_auth.py` | `api.auth`: register (201, duplicate 400, short password 422), login, `/me` |
| `test_projects.py` | `api.projects`: create/list/get/patch/delete, org scoping (404) |
| `test_approval_workflow.py` | `services.approval_service` (`STAGES`, `next_stage`, `decide`) + HTTP approvals: upload vs publish are separate kinds, approving upload leaves publish pending |
| `test_providers_mock.py` | `providers.llm/tts/image/base`: MockLLM/TTS/Image, `ProviderNotConfigured` with no key, `run_fallback_chain` |
| `test_youtube_mock.py` | `services.youtube_service`: `MockYouTubeClient.upload_video` / `get_video_stats`, `get_youtube_client`, real client requires config |
| `test_script_engine.py` | `services.script_service`: `build_script_text`, `estimate_duration_seconds`, `HOOKS`/`CTA` |
| `test_seo.py` | `services.seo_service`: `seo_score`, `build_chapters` |
| `test_video_pipeline.py` | `services.video_service`: `ASPECT_RATIOS`, `resolution_for`, `build_ffmpeg_command`, `RenderState`, `transition` |
| `test_security.py` | Auth required (401), bogus token, upload requires auth, role-gated user patch |

Frontend smoke test: `frontend/tests/smoke.test.ts`
(`cd frontend && npm test`) — `cn`/`formatNumber` from
`frontend/lib/utils.ts` and `PIPELINE_STAGES` from
`frontend/lib/types.ts`.

## Notes

- The suite needs FastAPI + SQLAlchemy installed
  (`backend/requirements.txt` + `requirements-dev.txt`); without them
  the HTTP fixtures skip.
- `tests/conftest.py` documents every assumed backend path; if the
  backend renames a module, the corresponding test file names the
  import at its top so the failure points at the right place.
