"""Analytics: channel summary, per-video stats, YouTube import, quota status.

Import (v1.1): POST /analytics/import pulls real stats through the
YouTube Data/Analytics API client (``RealYouTubeClient`` when the org
has a connected OAuth token, otherwise the mock client) and stores
``AnalyticsSnapshot`` rows. It also logs the YouTube quota the import
consumed and runs the 80% spend/quota threshold check, so an import
that pushes usage over the limit creates the alert immediately.
"""
import logging
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..models.youtube import OAuthConnection, YoutubeChannel
from ..services import analytics_service, quota_service
from ..services.youtube_service import (
    MockYouTubeClient, RealYouTubeClient, decrypt_oauth_token)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
def summary(channel_id: int | None = None, video_id: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return analytics_service.summarise(db, channel_id=channel_id, video_id=video_id)


@router.get("/videos/{video_id}")
def video_stats(video_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return analytics_service.summarise(db, video_id=video_id)


def _resolve_client(db: Session, user: User):
    """Real YouTube client when the org has a connected channel token,
    otherwise the mock client (no credentials, zeroed data)."""
    conn = db.query(OAuthConnection).filter_by(
        organization_id=user.organization_id).order_by(OAuthConnection.id.desc()).first()
    if conn and conn.encrypted_access_token:
        try:
            return RealYouTubeClient(decrypt_oauth_token(conn.encrypted_access_token))
        except Exception as exc:
            logger.warning("Analytics import: stored YouTube token unusable (%s); using mock client", exc)
    return MockYouTubeClient()


@router.post("/import")
def import_analytics(payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Import YouTube stats and store snapshots.

    Payload: ``{"video_ids": [...]}`` (per-video Data API stats) and/or
    ``{"youtube_channel_id": "...", "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD"}`` (daily Analytics report; defaults to the
    last 7 days). ``channel_id`` (DB id) links snapshots to a channel.
    Returns the stored snapshots and any threshold alerts created.
    """
    video_ids = payload.get("video_ids") or []
    youtube_channel_id = payload.get("youtube_channel_id") or ""
    channel_id = payload.get("channel_id")
    channel = None
    if channel_id:
        channel = db.query(YoutubeChannel).filter_by(
            id=channel_id, organization_id=user.organization_id).first()
        if not channel:
            raise HTTPException(status_code=404, detail="Channel not found")
        youtube_channel_id = youtube_channel_id or channel.youtube_channel_id
    if not video_ids and not youtube_channel_id:
        raise HTTPException(
            status_code=400,
            detail="Provide video_ids and/or youtube_channel_id to import.")
    client = _resolve_client(db, user)
    snaps = []
    quota_units = 0
    if video_ids:
        snaps.extend(analytics_service.import_video_stats(
            db, client, list(video_ids), channel_id=channel.id if channel else None))
        quota_units += len(video_ids)  # ~1 unit per videos.list call
    if youtube_channel_id:
        end = payload.get("end_date") or date.today().isoformat()
        start = payload.get("start_date") or (date.today() - timedelta(days=7)).isoformat()
        snaps.extend(analytics_service.import_channel_analytics(
            db, client, channel.id if channel else None,
            youtube_channel_id, start, end))
        quota_units += 1  # ~1 unit per Analytics reports.query call
    if quota_units:
        quota_service.record_quota_use(
            db, user.organization_id, quota_units, operation="analytics_import")
    alerts = quota_service.check_thresholds(db, user.organization_id, user.id)
    return {"imported_snapshots": len(snaps),
            "snapshots": [{"id": s.id, "channel_id": s.channel_id, "video_id": s.video_id,
                           "views": s.views, "likes": s.likes, "comments": s.comments,
                           "watch_time_minutes": s.watch_time_minutes, "ctr": s.ctr}
                          for s in snaps],
            "alerts": [{"id": a.id, "kind": a.kind, "title": a.title} for a in alerts]}


@router.get("/quota")
def quota(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Today's provider spend and YouTube quota vs the configured daily
    limits, with the 80% alert state (read-only; no alert is created)."""
    return quota_service.quota_status(db, user.organization_id)
