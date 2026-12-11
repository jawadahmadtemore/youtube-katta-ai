"""Media assets, voiceovers, renders, thumbnails, SEO and approvals."""
import enum
from sqlalchemy import Boolean, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..db.base import Base, TimestampMixin

class JobStatus(str, enum.Enum):
    QUEUED="queued"; RUNNING="running"; SUCCEEDED="succeeded"; FAILED="failed"; CANCELLED="cancelled"
class ApprovalStatus(str, enum.Enum):
    PENDING="pending"; APPROVED="approved"; REJECTED="rejected"; REVISION_REQUESTED="revision_requested"
class ApprovalKind(str, enum.Enum):
    STAGE="stage"; UPLOAD="upload"; PUBLISH="publish"

class MediaAsset(Base, TimestampMixin):
    __tablename__="media_assets"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    kind: Mapped[str]=mapped_column(String(50), nullable=False)  # image | video | audio | music
    storage_key: Mapped[str]=mapped_column(String(500), nullable=False)
    url: Mapped[str]=mapped_column(String(1000), default="")
    prompt: Mapped[str]=mapped_column(Text, default="")
    width: Mapped[int]=mapped_column(Integer, default=0)
    height: Mapped[int]=mapped_column(Integer, default=0)
    duration_seconds: Mapped[float]=mapped_column(Float, default=0.0)

class Voiceover(Base, TimestampMixin):
    __tablename__="voiceovers"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    script_id: Mapped[int | None]=mapped_column(ForeignKey("scripts.id"), nullable=True)
    provider: Mapped[str]=mapped_column(String(100), default="mock")
    voice: Mapped[str]=mapped_column(String(100), default="")
    language: Mapped[str]=mapped_column(String(10), default="en")
    storage_key: Mapped[str]=mapped_column(String(500), default="")
    duration_seconds: Mapped[float]=mapped_column(Float, default=0.0)
    status: Mapped[JobStatus]=mapped_column(Enum(JobStatus), default=JobStatus.QUEUED)

class RenderJob(Base, TimestampMixin):
    __tablename__="render_jobs"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    aspect_ratio: Mapped[str]=mapped_column(String(10), default="16:9")
    resolution: Mapped[str]=mapped_column(String(20), default="1920x1080")
    status: Mapped[JobStatus]=mapped_column(Enum(JobStatus), default=JobStatus.QUEUED)
    progress: Mapped[float]=mapped_column(Float, default=0.0)
    attempts: Mapped[int]=mapped_column(Integer, default=0)
    is_shorts: Mapped[bool]=mapped_column(Boolean, default=False)
    output_key: Mapped[str]=mapped_column(String(500), default="")
    ffmpeg_command: Mapped[str]=mapped_column(Text, default="")
    error: Mapped[str]=mapped_column(Text, default="")

class Thumbnail(Base, TimestampMixin):
    __tablename__="thumbnails"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    storage_key: Mapped[str]=mapped_column(String(500), default="")
    variant: Mapped[str]=mapped_column(String(50), default="A")
    ctr_estimate: Mapped[float]=mapped_column(Float, default=0.0)
    is_selected: Mapped[bool]=mapped_column(Integer, default=0)

class SeoMetadata(Base, TimestampMixin):
    __tablename__="seo_metadata"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    title: Mapped[str]=mapped_column(String(200), default="")
    description: Mapped[str]=mapped_column(Text, default="")
    tags: Mapped[dict]=mapped_column(JSON, default=list)
    hashtags: Mapped[dict]=mapped_column(JSON, default=list)
    chapters: Mapped[dict]=mapped_column(JSON, default=list)
    seo_score: Mapped[float]=mapped_column(Float, default=0.0)

class Approval(Base, TimestampMixin):
    __tablename__="approvals"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    stage: Mapped[str]=mapped_column(String(50), nullable=False)
    kind: Mapped[ApprovalKind]=mapped_column(Enum(ApprovalKind), default=ApprovalKind.STAGE)
    status: Mapped[ApprovalStatus]=mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    requested_by_id: Mapped[int | None]=mapped_column(ForeignKey("users.id"), nullable=True)
    decided_by_id: Mapped[int | None]=mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str]=mapped_column(Text, default="")
    __table_args__=(Index("ix_approvals_project_stage","project_id","stage"),)
