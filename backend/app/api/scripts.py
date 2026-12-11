"""Scripts: generate, list, get, create a new version."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Script
from ..models.user import User
from ..schemas.project import ScriptCreate, ScriptOut
from ..services import script_service

router = APIRouter(prefix="/projects/{project_id}/scripts", tags=["scripts"])

@router.post("", response_model=ScriptOut, status_code=201)
async def generate(project_id: int, payload: ScriptCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    return await script_service.generate_script(db, project, fmt=payload.format, language=payload.language,
        brief=payload.brief, target_words=payload.target_words, title=payload.title or project.title)

@router.get("", response_model=list[ScriptOut])
def list_scripts(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Script).filter_by(project_id=project_id).order_by(Script.id.desc()).all()

@router.get("/{script_id}", response_model=ScriptOut)
def get_script(project_id: int, script_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Script).filter_by(id=script_id, project_id=project_id).first()
    if not s: raise HTTPException(status_code=404, detail="Script not found")
    return s

@router.post("/{script_id}/versions", status_code=201)
def new_version(project_id: int, script_id: int, body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(Script).filter_by(id=script_id, project_id=project_id).first()
    if not s: raise HTTPException(status_code=404, detail="Script not found")
    v = script_service.create_version(db, s, body.get("body", ""), body.get("note", ""))
    return {"version": v.version, "word_count": s.word_count}
