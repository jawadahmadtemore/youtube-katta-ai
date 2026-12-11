"""Step 3: slowapi + Redis storage with in-memory fallback.

Real backend contract (backend/app/core/rate_limit.py):
- create_limiter(redis_url, rate_limit_per_minute) -> RateLimiterConfig
  with ``.limiter`` (slowapi Limiter) and ``.backend`` ("redis"|"memory").
- Redis unreachable -> backend "memory", a clear warning is logged, and
  the limiter still enforces limits (no crash).
- Redis reachable -> backend "redis" with in-memory fallback enabled.
- /health, /docs, /openapi.json are exempt from limiting.

No Redis server is running in this environment, so the fallback path is
the one exercised live; the Redis path is covered by stubbing the ping.
"""
import logging

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from backend.app.core.rate_limit import create_limiter, exempt_docs_routes


def _tiny_app(limit_per_minute: int, redis_url: str):
    """Minimal app wired exactly like backend/app/main.py (limiter +
    SlowAPIMiddleware + the same 429 JSON shape)."""
    cfg = create_limiter(redis_url, limit_per_minute)
    app = FastAPI()
    app.state.limiter = cfg.limiter
    app.add_middleware(SlowAPIMiddleware)
    app.add_exception_handler(
        RateLimitExceeded,
        lambda req, exc: JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"}))

    @app.get("/health")
    @cfg.limiter.exempt
    def health():
        return {"status": "ok"}

    @app.get("/ping")
    def ping():
        return {"pong": True}

    exempt_docs_routes(cfg.limiter, app)
    return app, cfg


UNREACHABLE_REDIS = "redis://127.0.0.1:6399/0"  # nothing listens here


def test_fallback_when_redis_unreachable(caplog):
    with caplog.at_level(logging.WARNING):
        cfg = create_limiter(UNREACHABLE_REDIS, 60)
    assert cfg.backend == "memory"
    assert type(cfg.limiter._storage).__name__ == "MemoryStorage"
    assert "falling back to in-memory" in caplog.text


def test_fallback_limiter_still_limits_requests():
    app, _cfg = _tiny_app(2, UNREACHABLE_REDIS)
    client = TestClient(app)
    assert client.get("/ping").status_code == 200
    assert client.get("/ping").status_code == 200
    r = client.get("/ping")
    assert r.status_code == 429
    assert r.json() == {"detail": "Rate limit exceeded"}


def test_health_exempt_from_limit():
    app, _cfg = _tiny_app(2, UNREACHABLE_REDIS)
    client = TestClient(app)
    for _ in range(5):
        assert client.get("/health").status_code == 200
    # /docs is exempt too (same set the old middleware exempted).
    assert client.get("/docs").status_code == 200


def test_redis_backend_when_reachable(monkeypatch):
    class FakeRedis:
        def ping(self):
            return True

        def register_script(self, script):
            # limits' RedisStorage registers Lua scripts at construction.
            return lambda *a, **k: None

    monkeypatch.setattr(
        "redis.Redis.from_url", lambda *a, **k: FakeRedis())
    cfg = create_limiter("redis://localhost:6379/0", 60)
    assert cfg.backend == "redis"
    assert cfg.limiter._storage_uri == "redis://localhost:6379/0"
    # A Redis outage mid-run must degrade, not crash requests.
    assert cfg.limiter._in_memory_fallback_enabled is True


def test_real_app_uses_fallback_without_redis():
    # No Redis server runs in this environment: the real app must have
    # fallen back to in-memory limiting at import time, not crashed.
    from backend.app.main import rate_limiter
    assert rate_limiter.backend == "memory"
