"""Application settings (pydantic-settings). No secrets are hardcoded."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    app_name: str = "YouTube AI Autopilot"
    app_version: str = "1.1.0"
    environment: str = "development"
    debug: bool = False
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    database_url: str = "sqlite:///./youtube_ai.db"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    storage_backend: str = "local"  # local | s3
    storage_local_path: str = "./storage"
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "us-east-1"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    google_api_key: str = ""
    stability_api_key: str = ""
    runway_api_key: str = ""
    youtube_api_key: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    encryption_key: str = ""  # Fernet key; generated if empty in dev only via security helper
    # --- v1.1: Telegram notifications ---
    telegram_bot_token: str = ""  # Bot token from @BotFather; empty = notifications off
    telegram_chat_id: str = ""  # Chat/channel id that receives notifications
    rate_limit_per_minute: int = 120
    # --- v1.1: music library / HTTP music provider ---
    music_api_base_url: str = ""  # optional licensed stock-music API base URL
    music_api_key: str = ""
    music_library_path: str = "./media/music"  # local licensed tracks live here
    runway_max_wait_seconds: int = 600
    runway_poll_interval_seconds: float = 5.0
    # --- v1.1: analytics + cost/quota alerts ---
    daily_spend_limit_usd: float = 10.0  # alert when today's provider spend hits 80% of this
    daily_youtube_quota_limit: int = 10000  # YouTube Data API default daily quota units
    quota_alert_threshold: float = 0.8  # alert at 80% of either limit
    alert_email: str = ""  # optional recipient for quota/cost alerts (hook only; no mailer wired by default)
    max_upload_mb: int = 512
    ffmpeg_path: str = "ffmpeg"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
