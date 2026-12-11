"""Visuals: generate scene images for a storyboard, list media assets."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Storyboard
from ..models.production import MediaAsset
from ..models.user import User
from ..services import visual_service

router = APIRouter(prefix="/projects/{project_id}/visuals", tags=["visuals"])

@router.post("", status_code=201)
async def generate(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    board = db.get(Storyboard, payload.get("storyboard_id")) if payload.get("storyboard_id") else db.query(Storyboard).filter_by(project_id=project_id).order_by(Storyboard.id.desc()).first()
    if not board: raise HTTPException(status_code=404, detail="No storyboard found")
    assets = await visual_service.generate_visuals(db, project, board)
    return [{"id": a.id, "kind": a.kind, "storage_key": a.storage_key, "prompt": a.prompt} for a in assets]

@router.get("")
def list_assets(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": a.id, "kind": a.kind, "storage_key": a.storage_key, "url": a.url} for a in db.query(MediaAsset).filter_by(project_id=project_id).all()]
