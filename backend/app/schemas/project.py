"""Project / script / approval / channel / upload / analytics / settings schemas."""
from pydantic import BaseModel, Field
from typing import Any
class ProjectCreate(BaseModel):
    title: str; description: str = ""; niche: str = ""; language: str = "en"; type: str = "long_form"; target_duration_seconds: int = 600; channel_id: int | None = None; is_shorts: bool = False
class ProjectUpdate(BaseModel):
    title: str | None = None; description: str | None = None; status: str | None = None; stage: str | None = None; niche: str | None = None; is_shorts: bool | None = None
class ProjectOut(BaseModel):
    id: int; title: str; description: str = ""; niche: str = ""; language: str = "en"; type: str; status: str; stage: str; target_duration_seconds: int; organization_id: int; owner_id: int; is_shorts: bool = False
    model_config = {"from_attributes": True}
class IdeaCreate(BaseModel):
    title: str; angle: str = ""; score: float = 0.0
class ResearchRequest(BaseModel):
    topic: str; urls: list[str] = []; keywords: list[str] = []
class ScriptCreate(BaseModel):
    title: str = ""; format: str = "long_form"; language: str = "en"; brief: str = ""; target_words: int = 1200
class ScriptOut(BaseModel):
    id: int; project_id: int; title: str; body: str; format: str; language: str; word_count: int; version: int
    model_config = {"from_attributes": True}
class ApprovalDecision(BaseModel):
    note: str = ""
class ChannelCreate(BaseModel):
    youtube_channel_id: str = ""; title: str; handle: str = ""
class UploadCreate(BaseModel):
    channel_id: int | None = None; privacy: str = "private"; playlist_id: str = ""; publish_at: str | None = None
class ScheduleCreate(BaseModel):
    publish_at: str; timezone: str = "UTC"
class SeoOut(BaseModel):
    title: str; description: str; tags: list[str] = []; hashtags: list[str] = []; chapters: list[dict] = []; seo_score: float = 0.0
class AnalyticsOut(BaseModel):
    video_id: str; views: int = 0; likes: int = 0; comments: int = 0; watch_time_minutes: float = 0.0; ctr: float = 0.0
class SettingsUpdate(BaseModel):
    provider: str; label: str = ""; value: str
    model_config = {"extra": "allow"}
class ProviderOut(BaseModel):
    id: int; name: str; kind: str; model: str = ""; is_enabled: bool = True; priority: int = 1
    model_config = {"from_attributes": True}
