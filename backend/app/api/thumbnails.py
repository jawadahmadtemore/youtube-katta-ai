"""Thumbnails: generate A/B variants, select one."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project
from ..models.production import Thumbnail
from ..models.user import User
from ..services import thumbnail_service

router = APIRouter(prefix="/projects/{project_id}/thumbnails", tags=["thumbnails"])

@router.post("", status_code=201)
async def generate(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    thumbs = await thumbnail_service.generate_thumbnails(db, project, payload.get("title") or project.title)
    return [{"id": t.id, "variant": t.variant, "ctr_estimate": t.ctr_estimate, "storage_key": t.storage_key} for t in thumbs]

@router.get("")
def list_thumbs(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": t.id, "variant": t.variant, "ctr_estimate": t.ctr_estimate, "is_selected": bool(t.is_selected)} for t in db.query(Thumbnail).filter_by(project_id=project_id).all()]

@router.post("/{thumb_id}/select")
def select(project_id: int, thumb_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    thumbs = db.query(Thumbnail).filter_by(project_id=project_id).all()
    found = None
    for t in thumbs:
        t.is_selected = 1 if t.id == thumb_id else 0
        if t.id == thumb_id: found = t
    if not found: raise HTTPException(status_code=404, detail="Thumbnail not found")
    db.commit()
    return {"id": found.id, "variant": found.variant, "is_selected": True}
