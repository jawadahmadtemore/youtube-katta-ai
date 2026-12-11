"""Analytics: channel summary and per-video stats."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/summary")
def summary(channel_id: int | None = None, video_id: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return analytics_service.summarise(db, channel_id=channel_id, video_id=video_id)

@router.get("/videos/{video_id}")
def video_stats(video_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return analytics_service.summarise(db, video_id=video_id)
