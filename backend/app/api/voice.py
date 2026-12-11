"""Voiceovers: generate from a script, list."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Script
from ..models.production import Voiceover
from ..models.user import User
from ..services import voice_service

router = APIRouter(prefix="/projects/{project_id}/voiceovers", tags=["voice"])

@router.post("", status_code=201)
async def generate(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    script = db.get(Script, payload.get("script_id")) if payload.get("script_id") else db.query(Script).filter_by(project_id=project_id).order_by(Script.id.desc()).first()
    if not script: raise HTTPException(status_code=404, detail="No script found")
    vo = await voice_service.generate_voiceover(db, project, script)
    return {"id": vo.id, "provider": vo.provider, "voice": vo.voice, "status": vo.status.value, "storage_key": vo.storage_key, "duration_seconds": vo.duration_seconds}

@router.get("")
def list_voiceovers(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": v.id, "provider": v.provider, "voice": v.voice, "status": v.status.value, "duration_seconds": v.duration_seconds} for v in db.query(Voiceover).filter_by(project_id=project_id).all()]
