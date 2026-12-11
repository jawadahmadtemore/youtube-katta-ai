"""Notifications: list, mark read."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..models.youtube import Notification

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("")
def list_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": n.id, "title": n.title, "body": n.body, "kind": n.kind, "is_read": n.is_read}
            for n in db.query(Notification).filter_by(user_id=user.id).order_by(Notification.id.desc()).limit(50).all()]

@router.post("/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = db.query(Notification).filter_by(id=notification_id, user_id=user.id).first()
    if not n: raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True; db.commit()
    return {"id": n.id, "is_read": True}
