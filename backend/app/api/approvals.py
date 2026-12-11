"""Approvals: request, list, approve / reject / request revision. Upload vs publish are separate kinds."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user, require_role
from ..models.content import Project
from ..models.production import Approval, ApprovalKind
from ..models.user import User
from ..schemas.project import ApprovalDecision
from ..services import approval_service
from ..services.telegram_notifier import get_notifier, notify_blocking

router = APIRouter(prefix="/projects/{project_id}/approvals", tags=["approvals"])

@router.post("", status_code=201)
def request(project_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = db.query(Project).filter_by(id=project_id, organization_id=user.organization_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")
    kind = ApprovalKind(payload.get("kind", "stage"))
    ap = approval_service.request_approval(db, project, payload.get("stage", project.stage), kind, user)
    # Telegram: human gate is waiting (no-op + logged when not configured;
    # a notification failure never breaks the approval request).
    notify_blocking(get_notifier().notify_approval_needed(project.title, ap.stage))
    return {"id": ap.id, "stage": ap.stage, "kind": ap.kind.value, "status": ap.status.value}

@router.get("")
def list_approvals(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": a.id, "stage": a.stage, "kind": a.kind.value, "status": a.status.value, "note": a.note} for a in db.query(Approval).filter_by(project_id=project_id).order_by(Approval.id.desc()).all()]

@router.post("/{approval_id}/decide")
def decide(project_id: int, approval_id: int, payload: ApprovalDecision, decision: str = "approve", db: Session = Depends(get_db), user: User = Depends(require_role("owner", "admin", "reviewer"))):
    ap = db.query(Approval).filter_by(id=approval_id, project_id=project_id).first()
    if not ap: raise HTTPException(status_code=404, detail="Approval not found")
    # Decision comes from the query string (?decision=approve|reject|request_revision) or the body note only.
    result = approval_service.decide(db, ap, decision, user, payload.note)
    return {"id": result.id, "status": result.status.value, "stage": result.stage, "kind": result.kind.value}
