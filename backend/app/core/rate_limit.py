"""Redis-backed rate limiting (slowapi) with in-memory fallback.

Behaviour
---------
- When ``REDIS_URL`` is reachable, limits are stored in Redis so every
  worker / process shares one counter (``storage_uri=<redis_url>``).
- When Redis is unreachable at startup, the limiter is built on
  ``memory://`` storage and a clear warning is logged — the API keeps
  serving, with per-process counters only.
- Even with Redis, slowapi's ``in_memory_fallback`` is enabled, so a
  Redis outage mid-run degrades to in-memory limiting instead of
  crashing requests.
- ``/health``, ``/docs`` and ``/openapi.json`` are exempt (same set the
  old in-memory middleware exempted).

Env vars: ``REDIS_URL`` (default ``redis://localhost:6379/0``),
``RATE_LIMIT_PER_MINUTE`` (default 120).
"""
import logging
from dataclasses import dataclass

from slowapi import Limiter
from slowapi.util import get_remote_address

logger = logging.getLogger(__name__)

EXEMPT_PATHS = ("/health", "/docs", "/openapi.json")


@dataclass
class RateLimiterConfig:
    limiter: Limiter
    backend: str  # "redis" | "memory"


def _redis_reachable(redis_url: str, timeout: float = 2.0) -> bool:
    """Ping Redis once. Any failure (no server, refused, timeout, missing
    ``redis`` package) means 'unreachable' — never raises."""
    try:
        import redis
        client = redis.Redis.from_url(
            redis_url, socket_connect_timeout=timeout, socket_timeout=timeout)
        return bool(client.ping())
    except Exception as exc:  # noqa: BLE001 - any Redis failure => fallback
        logger.warning("Rate limiting: Redis ping failed for %s (%s)",
                       redis_url, exc)
        return False


def create_limiter(redis_url: str, rate_limit_per_minute: int,
                   *, redis_timeout: float = 2.0) -> RateLimiterConfig:
    """Build the app-wide limiter, preferring Redis, falling back to
    in-memory storage when Redis is unavailable."""
    limit = f"{int(rate_limit_per_minute)}/minute"
    if _redis_reachable(redis_url, timeout=redis_timeout):
        logger.info("Rate limiting: Redis storage enabled (%s), limit %s",
                    redis_url, limit)
        limiter = Limiter(
            key_func=get_remote_address, storage_uri=redis_url,
            default_limits=[limit],
            in_memory_fallback=[limit], in_memory_fallback_enabled=True)
        return RateLimiterConfig(limiter=limiter, backend="redis")
    logger.warning(
        "Rate limiting: Redis unavailable at %s — falling back to "
        "in-memory storage (limits are per-process only)", redis_url)
    limiter = Limiter(key_func=get_remote_address, storage_uri="memory://",
                      default_limits=[limit])
    return RateLimiterConfig(limiter=limiter, backend="memory")


def exempt_docs_routes(limiter: Limiter, app) -> None:
    """Mark FastAPI's generated docs routes (``/docs``, ``/openapi.json``)
    exempt from limiting — the same set the old middleware exempted.
    slowapi 0.1.9 request filters take no request argument, so per-path
    exemption is done by registering the route endpoints with
    ``limiter.exempt`` (hand-written routes use ``@limiter.exempt``)."""
    for route in app.routes:
        if getattr(route, "path", None) in EXEMPT_PATHS:
            limiter.exempt(route.endpoint)
