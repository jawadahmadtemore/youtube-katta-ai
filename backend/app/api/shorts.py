"""YouTube Shorts: Shorts scripts, 9:16 Shorts renders, and auto-clips.

A Short is at most 60 seconds, vertical 9:16 (1080x1920). Clips are cut
from a longer source video with FFmpeg; a missing FFmpeg binary returns
503 with a clear message instead of a faked success. Publishing still
goes through the existing human-approval workflow -- nothing here
publishes or uploads.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.deps import get_db, get_current_user
from ..models.content import Project
from ..models.user import User
from ..schemas.project import ScriptCreate, ScriptOut
from ..services import script_service, video_service
from ..services.video_service import FFmpegNotFoundError, RenderExecutionError, SHORTS_MAX_SECONDS

router = APIRouter(prefix="/projects/{project_id}/shorts", tags=["shorts"])


def _get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/scripts", response_model=ScriptOut, status_code=201)
async def generate_shorts_script(project_id: int, payload: ScriptCreate,
                                 db: Session = Depends(get_db),
                                 user: User = Depends(get_current_user)):
    """Generate a Shorts script (format "shorts", <= 60s / ~150 words)."""
    project = _get_project(db, project_id, user)
    return await script_service.generate_shorts_script(
        db, project, language=payload.language, brief=payload.brief,
        target_words=payload.target_words, title=payload.title or project.title)


@router.post("/renders", status_code=201)
def create_shorts_render(project_id: int, payload: dict,
                         db: Session = Depends(get_db),
                         user: User = Depends(get_current_user)):
    """Create a Shorts render job: 9:16 preset, flagged as a Short."""
    project = _get_project(db, project_id, user)
    job = video_service.create_shorts_render_job(
        db, project, image_paths=payload.get("image_paths"),
        audio_path=payload.get("audio_path", ""))
    return {"id": job.id, "status": job.status.value, "progress": job.progress,
            "aspect_ratio": job.aspect_ratio, "resolution": job.resolution,
            "is_shorts": job.is_shorts, "attempts": job.attempts,
            "ffmpeg_command": job.ffmpeg_command, "output_key": job.output_key,
            "error": job.error}


@router.post("/clips", status_code=201)
def create_clip(project_id: int, payload: dict,
                db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    """Cut <=60s vertical clip(s) from a longer source video with FFmpeg.

    Payload: ``source_path`` (required), ``start_seconds`` (default 0),
    ``duration_seconds`` (default 60, max 60). With ``split_all: true``
    and ``total_duration_seconds`` set, the whole source is split into
    consecutive <=60s clips and every clip is returned.
    """
    _get_project(db, project_id, user)
    source_path = payload.get("source_path", "")
    if not source_path:
        raise HTTPException(status_code=422, detail="source_path is required")
    tag = uuid.uuid4().hex[:8]
    try:
        start = float(payload.get("start_seconds", 0))
        duration = float(payload.get("duration_seconds", SHORTS_MAX_SECONDS))
        split_all = bool(payload.get("split_all", False))
        if split_all:
            total = payload.get("total_duration_seconds")
            if total is None or float(total) <= 0:
                raise HTTPException(status_code=422,
                                    detail="total_duration_seconds is required when split_all is true")
            prefix = f"/tmp/shorts_clip_{project_id}_{tag}"
            clips = []
            for i, (seg_start, seg_duration) in enumerate(
                    video_service.plan_short_clips(float(total)), start=1):
                out = f"{prefix}_part{i}.mp4"
                video_service.create_short_clip(source_path, out, seg_start, seg_duration)
                clips.append({"output_path": out, "start_seconds": seg_start,
                              "duration_seconds": seg_duration, "aspect_ratio": "9:16"})
            return {"clips": clips, "count": len(clips)}
        out = f"/tmp/shorts_clip_{project_id}_{tag}.mp4"
        video_service.create_short_clip(source_path, out, start, duration)
        return {"output_path": out, "start_seconds": start,
                "duration_seconds": duration, "aspect_ratio": "9:16"}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FFmpegNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RenderExecutionError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
