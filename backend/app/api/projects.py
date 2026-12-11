"""Projects: CRUD + stage advance + idea creation."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, VideoIdea
from ..models.user import User
from ..schemas.project import IdeaCreate, ProjectCreate, ProjectOut, ProjectUpdate
from ..services import approval_service

router = APIRouter(prefix="/projects", tags=["projects"])

def _get(db, pid, user):
    p = db.query(Project).filter_by(id=pid, organization_id=user.organization_id).first()
    if not p: raise HTTPException(status_code=404, detail="Project not found")
    return p

@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Project).filter_by(organization_id=user.organization_id).order_by(Project.id.desc()).all()

@router.post("", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = Project(**payload.model_dump(), organization_id=user.organization_id, owner_id=user.id)
    db.add(p); db.commit(); db.refresh(p)
    return p

@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _get(db, project_id, user)

@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, project_id, user)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.commit(); db.refresh(p)
    return p

@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, project_id, user)
    db.delete(p); db.commit()
    return None

@router.post("/{project_id}/advance", response_model=ProjectOut)
def advance(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return approval_service.advance_project(db, _get(db, project_id, user))

@router.post("/{project_id}/ideas", status_code=201)
def add_idea(project_id: int, payload: IdeaCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, project_id, user)
    idea = VideoIdea(project_id=p.id, **payload.model_dump())
    db.add(idea); db.commit(); db.refresh(idea)
    return {"id": idea.id, "title": idea.title, "score": idea.score, "status": idea.status}

@router.get("/{project_id}/ideas")
def list_ideas(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _get(db, project_id, user)
    return [{"id": i.id, "title": i.title, "angle": i.angle, "score": i.score, "status": i.status} for i in p.ideas]
