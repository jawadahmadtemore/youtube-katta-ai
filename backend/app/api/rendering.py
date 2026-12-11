"""Rendering: create a render job (FFmpeg command built), get status, retry."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project
from ..models.production import RenderJob, JobStatus
from ..models.user import User
from ..services import video_service

router = APIRouter(prefix="/projects/{project_id}/renders", tags=["rendering"])

@router.post("", status_code=201)
def create(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    job = video_service.create_render_job(db, project, aspect_ratio=payload.get("aspect_ratio", "16:9"),
        image_paths=payload.get("image_paths"), audio_path=payload.get("audio_path", ""))
    return {"id": job.id, "status": job.status.value, "aspect_ratio": job.aspect_ratio, "resolution": job.resolution, "ffmpeg_command": job.ffmpeg_command, "output_key": job.output_key}

@router.get("")
def list_renders(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": j.id, "status": j.status.value, "progress": j.progress, "aspect_ratio": j.aspect_ratio, "output_key": j.output_key, "error": j.error} for j in db.query(RenderJob).filter_by(project_id=project_id).order_by(RenderJob.id.desc()).all()]

@router.get("/{job_id}")
def get_render(project_id: int, job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.query(RenderJob).filter_by(id=job_id, project_id=project_id).first()
    if not job: raise HTTPException(status_code=404, detail="Render job not found")
    return {"id": job.id, "status": job.status.value, "progress": job.progress, "ffmpeg_command": job.ffmpeg_command, "output_key": job.output_key}

@router.post("/{job_id}/retry")
def retry(project_id: int, job_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.query(RenderJob).filter_by(id=job_id, project_id=project_id).first()
    if not job: raise HTTPException(status_code=404, detail="Render job not found")
    video_service.transition(job, JobStatus.QUEUED)
    db.commit()
    return {"id": job.id, "status": job.status.value}
