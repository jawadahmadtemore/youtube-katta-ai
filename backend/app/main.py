"""FastAPI application entrypoint."""
import time
from collections import defaultdict
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .core.config import settings
from .core.logging import configure_logging, get_logger
from .api import auth, users, projects, research, scripts, storyboards, voice, visuals, rendering, thumbnails, seo, channels, uploads, scheduling, approvals, analytics, providers, settings as settings_api, usage, notifications

configure_logging()
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name, version=settings.app_version, description="YouTube AI Automation Platform API", docs_url="/docs", openapi_url="/openapi.json")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Simple in-memory per-IP rate limiting (use Redis / slowapi in production at scale).
_hits: dict[str, list[float]] = defaultdict(list)

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path in ("/health", "/docs", "/openapi.json"):
        return await call_next(request)
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = [t for t in _hits[ip] if now - t < 60]
    window.append(now); _hits[ip] = window
    if len(window) > settings.rate_limit_per_minute:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    return await call_next(request)

for router in (auth.router, users.router, projects.router, research.router, scripts.router,
               storyboards.router, voice.router, visuals.router, rendering.router, thumbnails.router,
               seo.router, channels.router, uploads.router, scheduling.router, approvals.router,
               analytics.router, providers.router, settings_api.router, usage.router, notifications.router):
    app.include_router(router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version, "environment": settings.environment}

@app.get("/")
def root():
    return {"app": settings.app_name, "docs": "/docs", "health": "/health"}
