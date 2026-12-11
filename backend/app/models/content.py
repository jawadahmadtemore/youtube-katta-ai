"""Projects, ideas, research, scripts, storyboards and scenes."""
import enum
from sqlalchemy import Boolean, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..db.base import Base, TimestampMixin

class ProjectStatus(str, enum.Enum):
    DRAFT="draft"; ACTIVE="active"; PAUSED="paused"; COMPLETED="completed"; ARCHIVED="archived"
class ProjectType(str, enum.Enum):
    LONG_FORM="long_form"; SHORT="short"; SERIES="series"
class PipelineStage(str, enum.Enum):
    IDEA="IDEA"; RESEARCH="RESEARCH"; SCRIPT="SCRIPT"; STORYBOARD="STORYBOARD"; VOICE="VOICE"; VISUALS="VISUALS"; EDITING="EDITING"; SEO="SEO"; QUALITY_CHECK="QUALITY_CHECK"; HUMAN_APPROVAL="HUMAN_APPROVAL"; UPLOAD="UPLOAD"; SCHEDULE="SCHEDULE"; PUBLISH="PUBLISH"

class Project(Base, TimestampMixin):
    __tablename__="projects"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    owner_id: Mapped[int]=mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    channel_id: Mapped[int | None]=mapped_column(ForeignKey("youtube_channels.id"), nullable=True)
    title: Mapped[str]=mapped_column(String(300), nullable=False)
    description: Mapped[str]=mapped_column(Text, default="")
    niche: Mapped[str]=mapped_column(String(200), default="")
    language: Mapped[str]=mapped_column(String(10), default="en")
    type: Mapped[ProjectType]=mapped_column(Enum(ProjectType), default=ProjectType.LONG_FORM)
    status: Mapped[ProjectStatus]=mapped_column(Enum(ProjectStatus), default=ProjectStatus.DRAFT)
    stage: Mapped[PipelineStage]=mapped_column(Enum(PipelineStage), default=PipelineStage.IDEA)
    target_duration_seconds: Mapped[int]=mapped_column(Integer, default=600)
    is_shorts: Mapped[bool]=mapped_column(Boolean, default=False)
    organization=relationship("Organization", back_populates="projects")
    owner=relationship("User", back_populates="projects")
    ideas=relationship("VideoIdea", back_populates="project", cascade="all, delete-orphan")
    scripts=relationship("Script", back_populates="project", cascade="all, delete-orphan")
    __table_args__=(Index("ix_projects_org_status","organization_id","status"),)

class VideoIdea(Base, TimestampMixin):
    __tablename__="video_ideas"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    title: Mapped[str]=mapped_column(String(300), nullable=False)
    angle: Mapped[str]=mapped_column(Text, default="")
    score: Mapped[float]=mapped_column(Float, default=0.0)
    status: Mapped[str]=mapped_column(String(50), default="proposed")
    project=relationship("Project", back_populates="ideas")

class Research(Base, TimestampMixin):
    __tablename__="research"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    idea_id: Mapped[int | None]=mapped_column(ForeignKey("video_ideas.id"), nullable=True)
    sources: Mapped[dict]=mapped_column(JSON, default=list)
    outline: Mapped[dict]=mapped_column(JSON, default=list)
    brief: Mapped[str]=mapped_column(Text, default="")
    keywords: Mapped[dict]=mapped_column(JSON, default=list)

class Script(Base, TimestampMixin):
    __tablename__="scripts"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    title: Mapped[str]=mapped_column(String(300), default="")
    body: Mapped[str]=mapped_column(Text, default="")
    format: Mapped[str]=mapped_column(String(50), default="long_form")
    language: Mapped[str]=mapped_column(String(10), default="en")
    word_count: Mapped[int]=mapped_column(Integer, default=0)
    version: Mapped[int]=mapped_column(Integer, default=1)
    project=relationship("Project", back_populates="scripts")
    versions=relationship("ScriptVersion", back_populates="script", cascade="all, delete-orphan")

class ScriptVersion(Base, TimestampMixin):
    __tablename__="script_versions"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    script_id: Mapped[int]=mapped_column(ForeignKey("scripts.id"), nullable=False, index=True)
    version: Mapped[int]=mapped_column(Integer, nullable=False)
    body: Mapped[str]=mapped_column(Text, default="")
    change_note: Mapped[str]=mapped_column(String(500), default="")
    script=relationship("Script", back_populates="versions")

class Storyboard(Base, TimestampMixin):
    __tablename__="storyboards"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    script_id: Mapped[int | None]=mapped_column(ForeignKey("scripts.id"), nullable=True)
    timeline: Mapped[dict]=mapped_column(JSON, default=list)
    total_duration_seconds: Mapped[int]=mapped_column(Integer, default=0)
    scenes=relationship("Scene", back_populates="storyboard", cascade="all, delete-orphan")

class Scene(Base, TimestampMixin):
    __tablename__="scenes"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    storyboard_id: Mapped[int]=mapped_column(ForeignKey("storyboards.id"), nullable=False, index=True)
    index: Mapped[int]=mapped_column(Integer, default=0)
    narration: Mapped[str]=mapped_column(Text, default="")
    visual_prompt: Mapped[str]=mapped_column(Text, default="")
    duration_seconds: Mapped[float]=mapped_column(Float, default=5.0)
    storyboard=relationship("Storyboard", back_populates="scenes")
