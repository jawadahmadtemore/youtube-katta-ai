"""Research: run research for a project, list results."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Research
from ..models.user import User
from ..schemas.project import ResearchRequest
from ..services import research_service

router = APIRouter(prefix="/projects/{project_id}/research", tags=["research"])

@router.post("", status_code=201)
async def run_research(project_id: int, payload: ResearchRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    r = await research_service.run_research(db, project, payload.topic, payload.urls, payload.keywords)
    return {"id": r.id, "brief": r.brief, "outline": r.outline, "keywords": r.keywords, "sources": r.sources}

@router.get("")
def list_research(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Research).filter_by(project_id=project_id).order_by(Research.id.desc()).all()
    return [{"id": r.id, "brief": r.brief, "outline": r.outline, "keywords": r.keywords} for r in rows]
