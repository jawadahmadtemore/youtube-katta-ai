"""Storyboards: build from a script, list scenes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Script, Storyboard
from ..models.user import User
from ..services import storyboard_service

router = APIRouter(prefix="/projects/{project_id}/storyboards", tags=["storyboards"])

@router.post("", status_code=201)
def build(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    script = db.get(Script, payload.get("script_id")) if payload.get("script_id") else db.query(Script).filter_by(project_id=project_id).order_by(Script.id.desc()).first()
    if not script: raise HTTPException(status_code=404, detail="No script found for this project")
    board = storyboard_service.build_storyboard(db, project, script)
    return {"id": board.id, "total_duration_seconds": board.total_duration_seconds,
            "scenes": [{"index": s.index, "narration": s.narration, "visual_prompt": s.visual_prompt, "duration_seconds": s.duration_seconds} for s in board.scenes]}

@router.get("")
def list_boards(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    boards = db.query(Storyboard).filter_by(project_id=project_id).all()
    return [{"id": b.id, "script_id": b.script_id, "total_duration_seconds": b.total_duration_seconds, "scene_count": len(b.scenes)} for b in boards]
