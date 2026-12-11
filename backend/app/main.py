"""FastAPI application entrypoint."""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from .core.config import settings
from .core.logging import configure_logging, get_logger
from .core.rate_limit import create_limiter, exempt_docs_routes
from .api import auth, users, projects, research, scripts, storyboards, voice, visuals, rendering, thumbnails, seo, channels, uploads, scheduling, approvals, analytics, providers, settings as settings_api, usage, notifications, shorts

configure_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version, description="YouTube AI Automation Platform API", docs_url="/docs", openapi_url="/openapi.json")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Rate limiting: Redis-backed via slowapi when REDIS_URL is reachable,
# in-memory fallback otherwise (see backend/app/core/rate_limit.py).
# CHANGED (v1.1, steps 3): replaced the hand-rolled in-memory middleware
# with slowapi + SlowAPIMiddleware. Same limit
# (settings.rate_limit_per_minute), same 429 JSON shape, same exempt
# paths (/health, /docs, /openapi.json).
rate_limiter = create_limiter(settings.redis_url, settings.rate_limit_per_minute)
limiter = rate_limiter.limiter
app.state.limiter = limiter
logger.info("Rate limiting backend: %s", rate_limiter.backend)
app.add_middleware(SlowAPIMiddleware)

def _rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})

app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

for router in (auth.router, users.router, projects.router, research.router, scripts.router,
               storyboards.router, voice.router, visuals.router, rendering.router, thumbnails.router,
               seo.router, channels.router, uploads.router, scheduling.router, approvals.router,
               analytics.router, providers.router, settings_api.router, usage.router, notifications.router,
               shorts.router):
    app.include_router(router, prefix="/api/v1")

@app.get("/health")
@limiter.exempt
def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version, "environment": settings.environment}

@app.get("/")
@limiter.exempt
def root():
    return {"app": settings.app_name, "docs": "/docs", "health": "/health"}

# Exempt FastAPI's generated docs routes from limiting.
exempt_docs_routes(limiter, app)
