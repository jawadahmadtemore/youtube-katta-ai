"""Users: list, get, update, deactivate (admin/owner only)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user, require_role
from ..models.user import User
from ..schemas.auth import UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])

@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(User).filter_by(organization_id=user.organization_id).all()

@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    obj = db.query(User).filter_by(id=user_id, organization_id=user.organization_id).first()
    if not obj: raise HTTPException(status_code=404, detail="User not found")
    return obj

@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db), _admin: User = Depends(require_role("owner", "admin"))):
    obj = db.get(User, user_id)
    if not obj: raise HTTPException(status_code=404, detail="User not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit(); db.refresh(obj)
    return obj
