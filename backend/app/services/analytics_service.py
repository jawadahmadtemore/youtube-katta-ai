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

# --- v1.1: import from the real YouTube client (mocked in tests) ---

def import_video_stats(db: Session, client, video_ids: list[str],
                       channel_id: int | None = None) -> list[AnalyticsSnapshot]:
    """Fetch current stats for each video via the YouTube Data API
    (``client.get_video_stats``) and store one snapshot per video."""
    snaps: list[AnalyticsSnapshot] = []
    for video_id in video_ids:
        stats = client.get_video_stats(video_id)
        snaps.append(record_snapshot(db, channel_id, video_id, stats))
    return snaps


def import_channel_analytics(db: Session, client, channel_id: int,
                             youtube_channel_id: str,
                             start_date: str, end_date: str) -> list[AnalyticsSnapshot]:
    """Fetch the daily channel report via the YouTube Analytics API
    (``client.get_analytics_report``) and store one snapshot per day.
    Channel-level rows have ``video_id=""``; CTR is not provided by the
    Analytics report, so it is stored as 0.0."""
    report = client.get_analytics_report(youtube_channel_id, start_date, end_date)
    snaps: list[AnalyticsSnapshot] = []
    for row in report.get("rows", []):
        snaps.append(record_snapshot(db, channel_id, "", {
            "views": row.get("views", 0), "likes": row.get("likes", 0),
            "comments": row.get("comments", 0),
            "watch_time_minutes": row.get("watch_time_minutes", 0.0), "ctr": 0.0}))
    return snaps
