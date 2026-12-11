"""Settings: store an encrypted API credential, list providers/credentials (values never returned)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user, require_role
from ..core.security import encrypt_token
from ..models.user import ApiCredential, User
from ..schemas.project import SettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])

@router.post("/credentials", status_code=201)
def save_credential(payload: SettingsUpdate, db: Session = Depends(get_db), user: User = Depends(require_role("owner", "admin"))):
    cred = ApiCredential(organization_id=user.organization_id, provider=payload.provider,
                         label=payload.label, encrypted_value=encrypt_token(payload.value))
    db.add(cred); db.commit(); db.refresh(cred)
    return {"id": cred.id, "provider": cred.provider, "label": cred.label, "is_active": cred.is_active}

@router.get("/credentials")
def list_credentials(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": c.id, "provider": c.provider, "label": c.label, "is_active": c.is_active}
            for c in db.query(ApiCredential).filter_by(organization_id=user.organization_id).all()]

@router.get("")
def get_settings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"organization_id": user.organization_id, "plan": "free", "language": "en"}
