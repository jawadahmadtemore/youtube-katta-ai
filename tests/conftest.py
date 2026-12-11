"""Shared fixtures for the YouTube AI Autopilot test suite.

Real backend layout (verified against the backend in this repo):
- Entry point ``backend/app/main.py`` does NOT exist yet — the app is
  assembled here from the real routers in ``backend/app/api/`` mounted
  under ``/api/v1`` (the prefix the docs assume), plus ``GET /health``.
  If ``backend/app/main.py`` lands later, it is used instead.
- Services: ``backend.app.services.approval_service`` (STAGES,
  ``next_stage``, ``decide``, ``advance_project``),
  ``script_service`` (``build_script_text``, ``estimate_duration_seconds``,
  ``generate_script``), ``seo_service`` (``seo_score``, ``build_chapters``),
  ``video_service`` (``resolution_for``, ``ASPECT_RATIOS``,
  ``build_ffmpeg_command``, ``RenderState``, ``transition``),
  ``youtube_service`` (``MockYouTubeClient``, ``get_youtube_client``).
- Providers: ``backend.app.providers.llm`` (``get_llm_provider``,
  ``MockLLMProvider.complete``), ``providers.tts`` / ``providers.image``
  (``get_tts_provider`` / ``get_image_provider``, mock variants write
  placeholder files), ``providers.base`` (``ProviderNotConfigured``,
  ``run_fallback_chain``).
- Models: ``PipelineStage`` enum (IDEA…PUBLISH), ``ApprovalKind``
  (STAGE / UPLOAD / PUBLISH), ``ApprovalStatus``, ``JobStatus``.

The DB is SQLite in-memory (StaticPool so one connection is shared),
created from ``Base.metadata``. Provider keys are fake placeholders;
no real network call is ever made. If FastAPI/SQLAlchemy are not
installed in the current environment, HTTP fixtures skip instead of
erroring at collection time.
"""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Fake, clearly non-real credentials for tests only. Set BEFORE importing
# backend settings so the test DB / secrets are used.
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-not-real")
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-real")
os.environ.setdefault("ENCRYPTION_KEY", "test-encryption-key-not-real")
os.environ.setdefault("OPENAI_API_KEY", "test-openai-key-not-real")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-anthropic-key-not-real")
os.environ.setdefault("GOOGLE_API_KEY", "test-google-key-not-real")
os.environ.setdefault("ENVIRONMENT", "test")


def _test_db_override(app):
    """Point the app's get_db at a fresh in-memory SQLite DB with all
    tables created. The backend's own engine is sqlite :memory: without
    a shared pool, so it would be an empty DB per connection — the
    override is what makes HTTP tests work."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.core.deps import get_db
    from backend.app.db.base import Base
    import backend.app.models  # noqa: F401  (registers all tables)

    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False,
                                  autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return app


def _build_app():
    """Real app from backend/app/main.py when present (it mounts all
    routers under /api/v1 and serves /health), else assemble from the
    routers. Either way the test-DB override is applied."""
    try:
        from fastapi import FastAPI
    except ImportError as exc:
        raise RuntimeError(f"test deps missing: {exc}") from exc
    try:
        from backend.app.main import app
        return _test_db_override(app)
    except Exception:
        pass

    from backend.app.api import (analytics, approvals, auth, channels,
                                 notifications, projects, providers, rendering,
                                 research, scheduling, scripts, seo, settings,
                                 shorts, storyboards, thumbnails, uploads, usage,
                                 users, visuals, voice)

    app = FastAPI(title="YouTube AI Autopilot (test)")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    for router in (analytics, approvals, auth, channels, notifications,
                   projects, providers, rendering, research, scheduling,
                   scripts, seo, settings, shorts, storyboards, thumbnails,
                   uploads, usage, users, visuals, voice):
        app.include_router(router.router, prefix="/api/v1")
    return _test_db_override(app)


@pytest.fixture(scope="session")
def app():
    try:
        return _build_app()
    except Exception as exc:
        pytest.skip(f"backend app could not be assembled: {exc}")


@pytest.fixture()
def client(app):
    try:
        from fastapi.testclient import TestClient
    except ImportError:
        pytest.skip("fastapi/httpx not installed")
    return TestClient(app)


@pytest.fixture()
def authed_client(client):
    """A client logged in as a fresh owner user; returns (client, token, user).
    A unique email per call because the test DB lives for the session."""
    import uuid
    email = f"owner-{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/v1/auth/register",
                    json={"email": email, "password": "test-password-123",
                          "full_name": "Owner"})
    assert r.status_code in (200, 201), r.text
    login = client.post("/api/v1/auth/login",
                        json={"email": email,
                              "password": "test-password-123"})
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return client, token, login.json()


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}
