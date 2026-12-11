"""Analytics: aggregate snapshots and summarise channel performance."""
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..models.youtube import AnalyticsSnapshot

def summarise(db: Session, channel_id: int | None = None, video_id: str | None = None) -> dict:
    q = db.query(func.coalesce(func.sum(AnalyticsSnapshot.views), 0),
                 func.coalesce(func.sum(AnalyticsSnapshot.likes), 0),
                 func.coalesce(func.sum(AnalyticsSnapshot.comments), 0),
                 func.coalesce(func.sum(AnalyticsSnapshot.watch_time_minutes), 0.0),
                 func.coalesce(func.avg(AnalyticsSnapshot.ctr), 0.0))
    if channel_id: q = q.filter(AnalyticsSnapshot.channel_id == channel_id)
    if video_id: q = q.filter(AnalyticsSnapshot.video_id == video_id)
    views, likes, comments, watch, ctr = q.one()
    return {"views": int(views), "likes": int(likes), "comments": int(comments),
            "watch_time_minutes": float(watch), "avg_ctr": round(float(ctr), 4),
            "engagement_rate": round((likes + comments) / views, 4) if views else 0.0}

def record_snapshot(db: Session, channel_id: int | None, video_id: str, stats: dict) -> AnalyticsSnapshot:
    snap = AnalyticsSnapshot(channel_id=channel_id, video_id=video_id, views=stats.get("views", 0),
        likes=stats.get("likes", 0), comments=stats.get("comments", 0),
        watch_time_minutes=stats.get("watch_time_minutes", 0.0), ctr=stats.get("ctr", 0.0))
    db.add(snap); db.commit(); db.refresh(snap)
    return snap
