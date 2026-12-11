"""YouTube channels: connect (OAuth token stored encrypted), list, playlists."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.deps import get_db, get_current_user
from ..models.user import User
from ..models.youtube import OAuthConnection, YoutubeChannel
from ..schemas.project import ChannelCreate
from ..services.youtube_service import MockYouTubeClient, encrypt_oauth_token

router = APIRouter(prefix="/channels", tags=["channels"])

@router.get("")
def list_channels(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [{"id": c.id, "title": c.title, "handle": c.handle, "youtube_channel_id": c.youtube_channel_id, "subscriber_count": c.subscriber_count} for c in db.query(YoutubeChannel).filter_by(organization_id=user.organization_id).all()]

@router.post("", status_code=201)
def create_channel(payload: ChannelCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ch = YoutubeChannel(organization_id=user.organization_id, **payload.model_dump())
    db.add(ch); db.commit(); db.refresh(ch)
    return {"id": ch.id, "title": ch.title, "handle": ch.handle}

@router.post("/{channel_id}/connect")
def connect(channel_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ch = db.query(YoutubeChannel).filter_by(id=channel_id, organization_id=user.organization_id).first()
    if not ch: raise HTTPException(status_code=404, detail="Channel not found")
    if not payload.get("access_token") or not payload.get("refresh_token"):
        raise HTTPException(status_code=400, detail="access_token and refresh_token are required")
    conn = OAuthConnection(organization_id=user.organization_id, channel_id=ch.id,
        encrypted_access_token=encrypt_oauth_token(payload["access_token"]),
        encrypted_refresh_token=encrypt_oauth_token(payload["refresh_token"]),
        scopes=payload.get("scopes", []))
    db.add(conn); db.commit(); db.refresh(conn)
    return {"id": conn.id, "channel_id": ch.id, "provider": "google", "connected": True}

@router.get("/{channel_id}/playlists")
def playlists(channel_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ch = db.query(YoutubeChannel).filter_by(id=channel_id, organization_id=user.organization_id).first()
    if not ch: raise HTTPException(status_code=404, detail="Channel not found")
    return MockYouTubeClient().list_playlists()
