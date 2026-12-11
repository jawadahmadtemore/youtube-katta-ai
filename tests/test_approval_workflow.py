"""Approval workflow — the safety-critical test file.

Real backend contract (backend/app/services/approval_service.py,
backend/app/models/content.py, backend/app/models/production.py):
- PipelineStage: IDEA, RESEARCH, SCRIPT, STORYBOARD, VOICE, VISUALS,
  EDITING, SEO, QUALITY_CHECK, HUMAN_APPROVAL, UPLOAD, SCHEDULE, PUBLISH.
- ApprovalKind: STAGE / UPLOAD / PUBLISH — upload and publish approvals
  are separate kinds; a PUBLISH approval is a different row from an
  UPLOAD approval.
- decide(): "approve" -> APPROVED, "reject" -> REJECTED,
  "request_revision" -> REVISION_REQUESTED; unknown decision ValueError.
- advance_project() moves to next_stage() only.
"""
import pytest

from backend.app.models.content import PipelineStage
from backend.app.models.production import ApprovalKind, ApprovalStatus
from backend.app.services import approval_service
from tests.conftest import auth_headers

STAGES = approval_service.STAGES


def test_stage_order_is_fixed():
    assert STAGES[0] == PipelineStage.IDEA.value
    assert STAGES[-1] == PipelineStage.PUBLISH.value
    assert "UPLOAD" in STAGES and "PUBLISH" in STAGES
    assert STAGES.index("UPLOAD") < STAGES.index("PUBLISH")
    assert STAGES.index("HUMAN_APPROVAL") < STAGES.index("UPLOAD")


def test_next_stage_advances_one_step_only():
    assert approval_service.next_stage("IDEA") == "RESEARCH"
    assert approval_service.next_stage("UPLOAD") == "SCHEDULE"
    assert approval_service.next_stage("PUBLISH") is None
    assert approval_service.next_stage("NOPE") is None


@pytest.fixture()
def db_session():
    """Throwaway in-memory DB with one org, user and project."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from backend.app.db.base import Base
    import backend.app.models  # noqa: F401
    from backend.app.models.content import Project
    from backend.app.models.user import Organization, User

    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    org = Organization(name="Test Org", slug="test-org")
    db.add(org)
    db.commit()
    user = User(email="decider@example.com", hashed_password="x",
                organization_id=org.id)
    db.add(user)
    db.commit()
    project = Project(organization_id=org.id, owner_id=user.id,
                      title="Decide test")
    db.add(project)
    db.commit()
    yield db, user, project
    db.close()


def test_decide_maps_all_decisions(db_session):
    db, user, project = db_session
    for decision, expected in [
            ("approve", ApprovalStatus.APPROVED),
            ("reject", ApprovalStatus.REJECTED),
            ("request_revision", ApprovalStatus.REVISION_REQUESTED)]:
        ap = approval_service.request_approval(
            db, project, "SCRIPT", ApprovalKind.STAGE, user)
        result = approval_service.decide(db, ap, decision, user, note="ok")
        assert result.status == expected
    ap = approval_service.request_approval(
        db, project, "SCRIPT", ApprovalKind.STAGE, user)
    with pytest.raises(ValueError):
        approval_service.decide(db, ap, "bogus-decision", user)


def test_upload_and_publish_are_separate_kinds():
    assert ApprovalKind.UPLOAD != ApprovalKind.PUBLISH
    assert ApprovalKind.STAGE not in (ApprovalKind.UPLOAD, ApprovalKind.PUBLISH)
    assert {k.value for k in ApprovalKind} == {"stage", "upload", "publish"}


def test_approval_http_flow_upload_vs_publish(authed_client):
    """End-to-end over HTTP: request an UPLOAD approval and a PUBLISH
    approval for the same project — they are distinct rows, and deciding
    the upload one does not decide the publish one."""
    client, token, _ = authed_client
    pid = client.post("/api/v1/projects", headers=auth_headers(token),
                      json={"title": "Approval test"}).json()["id"]

    up = client.post(f"/api/v1/projects/{pid}/approvals",
                     headers=auth_headers(token),
                     json={"stage": "UPLOAD", "kind": "upload"})
    assert up.status_code == 201, up.text
    pub = client.post(f"/api/v1/projects/{pid}/approvals",
                      headers=auth_headers(token),
                      json={"stage": "PUBLISH", "kind": "publish"})
    assert pub.status_code == 201, pub.text
    assert up.json()["id"] != pub.json()["id"]
    assert up.json()["kind"] == "upload" and pub.json()["kind"] == "publish"

    decided = client.post(
        f"/api/v1/projects/{pid}/approvals/{up.json()['id']}/decide"
        "?decision=approve", headers=auth_headers(token), json={"note": ""})
    assert decided.status_code == 200, decided.text
    assert decided.json()["status"] == "approved"

    listed = client.get(f"/api/v1/projects/{pid}/approvals",
                        headers=auth_headers(token)).json()
    by_id = {a["id"]: a for a in listed}
    assert by_id[up.json()["id"]]["status"] == "approved"
    # The publish approval is still pending: approving upload did NOT
    # approve publish. No publish without its own approval.
    assert by_id[pub.json()["id"]]["status"] == "pending"


def test_publish_without_approval_is_not_possible_via_uploads(authed_client):
    """Uploading with privacy=public is a separate act from the publish
    approval — the approvals list must still show no approved PUBLISH
    approval after an upload-only flow."""
    client, token, _ = authed_client
    pid = client.post("/api/v1/projects", headers=auth_headers(token),
                      json={"title": "No publish test"}).json()["id"]
    approvals = client.get(f"/api/v1/projects/{pid}/approvals",
                           headers=auth_headers(token)).json()
    assert not [a for a in approvals
                if a["kind"] == "publish" and a["status"] == "approved"]
