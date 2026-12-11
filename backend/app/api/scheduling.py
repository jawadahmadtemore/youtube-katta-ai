"""Scheduling: schedule / cancel a publication."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project
from ..models.user import User
from ..models.youtube import ScheduledPublication, UploadJob
from ..schemas.project import ScheduleCreate

router = APIRouter(prefix="/projects/{project_id}/schedule", tags=["scheduling"])

@router.post("", status_code=201)
def schedule(project_id: int, payload: ScheduleCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    upload = db.query(UploadJob).filter_by(project_id=project_id).order_by(UploadJob.id.desc()).first()
    item = ScheduledPublication(project_id=project_id, upload_job_id=upload.id if upload else None,
                                publish_at=payload.publish_at, timezone=payload.timezone, status="scheduled")
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "publish_at": item.publish_at, "timezone": item.timezone, "status": item.status}

@router.get("")
def list_scheduled(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": s.id, "publish_at": s.publish_at, "timezone": s.timezone, "status": s.status} for s in db.query(ScheduledPublication).filter_by(project_id=project_id).all()]

@router.post("/{item_id}/cancel")
def cancel(item_id: int, project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(ScheduledPublication).filter_by(id=item_id, project_id=project_id).first()
    if not item: raise HTTPException(status_code=404, detail="Scheduled publication not found")
    item.status = "cancelled"; db.commit()
    return {"id": item.id, "status": item.status}
