"""Approval stage machine: IDEA -> ... -> HUMAN_APPROVAL -> UPLOAD -> SCHEDULE/PUBLISH.
Upload approval and publish approval are separate kinds."""
from sqlalchemy.orm import Session
from ..models.content import Project, PipelineStage
from ..models.production import Approval, ApprovalKind, ApprovalStatus
from ..models.user import User

STAGES = [s.value for s in PipelineStage]

def next_stage(current: str) -> str | None:
    try:
        i = STAGES.index(current)
    except ValueError:
        return None
    return STAGES[i + 1] if i + 1 < len(STAGES) else None

def request_approval(db: Session, project: Project, stage: str, kind: ApprovalKind, user: User) -> Approval:
    approval = Approval(project_id=project.id, stage=stage, kind=kind,
                        status=ApprovalStatus.PENDING, requested_by_id=user.id)
    db.add(approval); db.commit(); db.refresh(approval)
    return approval

def decide(db: Session, approval: Approval, decision: str, user: User, note: str = "") -> Approval:
    mapping = {"approve": ApprovalStatus.APPROVED, "reject": ApprovalStatus.REJECTED,
               "request_revision": ApprovalStatus.REVISION_REQUESTED}
    if decision not in mapping:
        raise ValueError(f"Unknown decision: {decision}")
    approval.status = mapping[decision]; approval.decided_by_id = user.id; approval.note = note
    db.commit(); db.refresh(approval)
    return approval

def advance_project(db: Session, project: Project) -> Project:
    nxt = next_stage(project.stage)
    if nxt:
        project.stage = PipelineStage(nxt)
        db.commit(); db.refresh(project)
    return project
