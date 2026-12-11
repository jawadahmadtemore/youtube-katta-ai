"""SEO: generate metadata + score for a project."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.content import Project, Script
from ..models.production import SeoMetadata
from ..models.user import User
from ..services import seo_service

router = APIRouter(prefix="/projects/{project_id}/seo", tags=["seo"])

@router.post("", status_code=201)
def generate(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    script = db.query(Script).filter_by(project_id=project_id).order_by(Script.id.desc()).first()
    seo = seo_service.generate_seo(db, project, script.body if script else "", payload.get("keywords", []))
    return {"id": seo.id, "title": seo.title, "description": seo.description, "tags": seo.tags, "hashtags": seo.hashtags, "chapters": seo.chapters, "seo_score": seo.seo_score}

@router.get("")
def get_seo(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    seo = db.query(SeoMetadata).filter_by(project_id=project_id).order_by(SeoMetadata.id.desc()).first()
    if not seo: raise HTTPException(status_code=404, detail="No SEO metadata yet")
    return {"id": seo.id, "title": seo.title, "description": seo.description, "tags": seo.tags, "hashtags": seo.hashtags, "chapters": seo.chapters, "seo_score": seo.seo_score}
