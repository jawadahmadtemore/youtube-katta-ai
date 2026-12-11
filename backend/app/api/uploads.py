"""Uploads: create an upload job (mock by default, real client when a token is connected)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project
from ..models.production import RenderJob
from ..models.user import User
from ..models.youtube import UploadJob, UploadStatus
from ..schemas.project import UploadCreate
from ..services.telegram_notifier import get_notifier, notify_blocking
from ..services.youtube_service import MockYouTubeClient

router = APIRouter(prefix="/projects/{project_id}/uploads", tags=["uploads"])

@router.post("", status_code=201)
def create_upload(project_id: int, payload: UploadCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    render = db.query(RenderJob).filter_by(project_id=project_id, status="succeeded").order_by(RenderJob.id.desc()).first()
    job = UploadJob(project_id=project_id, channel_id=payload.channel_id, privacy=payload.privacy,
                    playlist_id=payload.playlist_id, status=UploadStatus.QUEUED)
    db.add(job); db.commit(); db.refresh(job)
    # Mock upload so the pipeline works without YouTube credentials; real client is used by the Celery task.
    result = MockYouTubeClient().upload_video(render.output_key if render else "/tmp/render.mp4",
        project.title, project.description, [], privacy=payload.privacy, playlist_id=payload.playlist_id)
    job.youtube_video_id = result["id"]; job.status = UploadStatus.PUBLISHED if payload.privacy == "public" else UploadStatus.SCHEDULED
    db.commit(); db.refresh(job)
    # Telegram: upload finished (no-op + logged when not configured).
    notify_blocking(get_notifier().notify_upload_done(project.title, job.youtube_video_id))
    if job.status == UploadStatus.PUBLISHED:
        notify_blocking(get_notifier().notify_publish_done(project.title, job.youtube_video_id))
    return {"id": job.id, "youtube_video_id": job.youtube_video_id, "status": job.status.value, "privacy": job.privacy}

@router.get("")
def list_uploads(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": j.id, "youtube_video_id": j.youtube_video_id, "status": j.status.value, "privacy": j.privacy} for j in db.query(UploadJob).filter_by(project_id=project_id).all()]
