"""YouTube channels, OAuth, uploads, scheduling, analytics, usage, notifications, audit, providers."""
import enum
from sqlalchemy import Boolean, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..db.base import Base, TimestampMixin

class UploadStatus(str, enum.Enum):
    DRAFT="draft"; QUEUED="queued"; UPLOADING="uploading"; PROCESSING="processing"; PUBLISHED="published"; FAILED="failed"; SCHEDULED="scheduled"

class YoutubeChannel(Base, TimestampMixin):
    __tablename__="youtube_channels"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    youtube_channel_id: Mapped[str]=mapped_column(String(100), default="")
    title: Mapped[str]=mapped_column(String(300), default="")
    handle: Mapped[str]=mapped_column(String(200), default="")
    subscriber_count: Mapped[int]=mapped_column(Integer, default=0)

class OAuthConnection(Base, TimestampMixin):
    __tablename__="oauth_connections"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    channel_id: Mapped[int | None]=mapped_column(ForeignKey("youtube_channels.id"), nullable=True)
    provider: Mapped[str]=mapped_column(String(50), default="google")
    encrypted_access_token: Mapped[str]=mapped_column(Text, default="")
    encrypted_refresh_token: Mapped[str]=mapped_column(Text, default="")
    scopes: Mapped[dict]=mapped_column(JSON, default=list)
    expires_at: Mapped[str]=mapped_column(String(50), default="")

class UploadJob(Base, TimestampMixin):
    __tablename__="upload_jobs"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    channel_id: Mapped[int | None]=mapped_column(ForeignKey("youtube_channels.id"), nullable=True)
    youtube_video_id: Mapped[str]=mapped_column(String(100), default="")
    status: Mapped[UploadStatus]=mapped_column(Enum(UploadStatus), default=UploadStatus.DRAFT)
    privacy: Mapped[str]=mapped_column(String(20), default="private")
    playlist_id: Mapped[str]=mapped_column(String(100), default="")
    error: Mapped[str]=mapped_column(Text, default="")

class ScheduledPublication(Base, TimestampMixin):
    __tablename__="scheduled_publications"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    upload_job_id: Mapped[int | None]=mapped_column(ForeignKey("upload_jobs.id"), nullable=True)
    publish_at: Mapped[str]=mapped_column(String(50), nullable=False)
    timezone: Mapped[str]=mapped_column(String(50), default="UTC")
    status: Mapped[str]=mapped_column(String(50), default="scheduled")

class AnalyticsSnapshot(Base, TimestampMixin):
    __tablename__="analytics"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    channel_id: Mapped[int | None]=mapped_column(ForeignKey("youtube_channels.id"), nullable=True)
    video_id: Mapped[str]=mapped_column(String(100), default="", index=True)
    views: Mapped[int]=mapped_column(Integer, default=0)
    likes: Mapped[int]=mapped_column(Integer, default=0)
    comments: Mapped[int]=mapped_column(Integer, default=0)
    watch_time_minutes: Mapped[float]=mapped_column(Float, default=0.0)
    ctr: Mapped[float]=mapped_column(Float, default=0.0)
    retention: Mapped[dict]=mapped_column(JSON, default=list)

class AiProvider(Base, TimestampMixin):
    __tablename__="ai_providers"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    name: Mapped[str]=mapped_column(String(100), nullable=False)
    kind: Mapped[str]=mapped_column(String(50), nullable=False)  # llm | tts | image | video | music
    model: Mapped[str]=mapped_column(String(100), default="")
    is_enabled: Mapped[bool]=mapped_column(Boolean, default=True)
    priority: Mapped[int]=mapped_column(Integer, default=1)

class UsageRecord(Base, TimestampMixin):
    __tablename__="usage_records"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    provider: Mapped[str]=mapped_column(String(100), nullable=False)
    model: Mapped[str]=mapped_column(String(100), default="")
    units: Mapped[float]=mapped_column(Float, default=0.0)
    unit_type: Mapped[str]=mapped_column(String(20), default="tokens")
    cost_usd: Mapped[float]=mapped_column(Float, default=0.0)
    __table_args__=(Index("ix_usage_org_provider","organization_id","provider"),)

class Notification(Base, TimestampMixin):
    __tablename__="notifications"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str]=mapped_column(String(300), nullable=False)
    body: Mapped[str]=mapped_column(Text, default="")
    kind: Mapped[str]=mapped_column(String(50), default="info")
    is_read: Mapped[bool]=mapped_column(Boolean, default=False)

class AuditLog(Base, TimestampMixin):
    __tablename__="audit_logs"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int | None]=mapped_column(ForeignKey("organizations.id"), nullable=True)
    user_id: Mapped[int | None]=mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str]=mapped_column(String(200), nullable=False, index=True)
    entity: Mapped[str]=mapped_column(String(100), default="")
    entity_id: Mapped[int | None]=mapped_column(Integer, nullable=True)
    detail: Mapped[dict]=mapped_column(JSON, default=dict)
