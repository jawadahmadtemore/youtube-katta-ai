"""Step 6: real YouTube Analytics import + 80% cost/quota alerts.

The YouTube client is stubbed (no Google credentials, no network) with
fixed stats/report rows; the import, quota accounting and alert logic
under test are the real services (backend/app/services/
analytics_service.py, quota_service.py). API tests use the mock client
(no OAuth token connected) through the real endpoints.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import backend.app.models  # noqa: F401  (registers all tables)
from backend.app.db.base import Base
from backend.app.models.user import Organization, User
from backend.app.models.youtube import Notification, UsageRecord
from backend.app.services import analytics_service, quota_service
from backend.app.services.youtube_service import MockYouTubeClient
from tests.conftest import auth_headers


class StubYouTubeClient(MockYouTubeClient):
    """Mock client that returns fixed, non-zero data (like the real API
    would) so the import path can be verified end to end."""

    def get_video_stats(self, video_id: str) -> dict:
        return {"video_id": video_id, "views": 100, "likes": 10,
                "comments": 5, "watch_time_minutes": 42.0, "ctr": 0.05}

    def get_analytics_report(self, channel_id: str, start_date: str, end_date: str) -> dict:
        return {"channel_id": channel_id, "start_date": start_date,
                "end_date": end_date,
                "rows": [{"date": "2026-12-01", "views": 50, "likes": 5,
                          "comments": 1, "watch_time_minutes": 20.0},
                         {"date": "2026-12-02", "views": 70, "likes": 7,
                          "comments": 2, "watch_time_minutes": 30.0}]}


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = Session()
    org = Organization(name="Test Org", slug="test-org")
    session.add(org)
    session.commit()
    user = User(email="owner@example.com", hashed_password="x",
                full_name="Owner", organization_id=org.id)
    session.add(user)
    session.commit()
    yield session, org, user
    session.close()


def _seed_spend(db_session, org_id, amount):
    db_session.add(UsageRecord(organization_id=org_id, provider="openai",
                               model="gpt-4o", units=1000.0,
                               unit_type="tokens", cost_usd=amount))
    db_session.commit()


# --- Analytics import ---

def test_import_video_stats_stores_snapshots(db):
    session, org, user = db
    snaps = analytics_service.import_video_stats(
        session, StubYouTubeClient(), ["vid-a", "vid-b"], channel_id=None)
    assert len(snaps) == 2
    assert snaps[0].video_id == "vid-a" and snaps[0].views == 100
    assert snaps[0].likes == 10 and snaps[0].watch_time_minutes == 42.0
    total = analytics_service.summarise(session)
    assert total["views"] == 200 and total["likes"] == 20


def test_import_channel_analytics_stores_daily_rows(db):
    session, org, user = db
    snaps = analytics_service.import_channel_analytics(
        session, StubYouTubeClient(), None, "UC-test", "2026-12-01", "2026-12-02")
    assert len(snaps) == 2
    assert all(s.video_id == "" for s in snaps)
    assert [s.views for s in snaps] == [50, 70]
    total = analytics_service.summarise(session)
    assert total["views"] == 120 and total["watch_time_minutes"] == 50.0


def test_import_with_mock_client_stores_zeroed_stats(db):
    # The built-in mock returns zeroed stats; the import must still store
    # a snapshot per video rather than failing.
    session, org, user = db
    snaps = analytics_service.import_video_stats(
        session, MockYouTubeClient(), ["vid-x"])
    assert len(snaps) == 1 and snaps[0].views == 0


# --- Quota / spend thresholds ---

def test_spend_below_threshold_no_alert(db):
    session, org, user = db
    _seed_spend(session, org.id, 5.00)  # 50% of a $10 limit
    alerts = quota_service.check_thresholds(
        session, org.id, user.id, spend_limit_usd=10.0, threshold=0.8)
    assert alerts == []
    assert session.query(Notification).count() == 0


def test_spend_at_threshold_creates_alert_once(db):
    session, org, user = db
    _seed_spend(session, org.id, 8.00)  # exactly 80% of a $10 limit
    alerts = quota_service.check_thresholds(
        session, org.id, user.id, spend_limit_usd=10.0, threshold=0.8)
    assert len(alerts) == 1
    assert alerts[0].kind == "cost_alert"
    assert "80" in alerts[0].title and "$8.00" in alerts[0].body
    # Same day, second check: deduplicated, no second notification.
    assert quota_service.check_thresholds(
        session, org.id, user.id, spend_limit_usd=10.0, threshold=0.8) == []
    assert session.query(Notification).count() == 1


def test_spend_above_threshold_creates_alert(db):
    session, org, user = db
    _seed_spend(session, org.id, 9.50)  # 95% of a $10 limit
    alerts = quota_service.check_thresholds(
        session, org.id, user.id, spend_limit_usd=10.0, threshold=0.8)
    assert len(alerts) == 1 and alerts[0].kind == "cost_alert"


def test_quota_units_at_threshold_creates_alert(db):
    session, org, user = db
    quota_service.record_quota_use(session, org.id, 8000, operation="videos.list")
    assert quota_service.daily_quota_units(session, org.id) == 8000
    alerts = quota_service.check_thresholds(
        session, org.id, user.id, quota_limit=10000, threshold=0.8)
    assert len(alerts) == 1
    assert alerts[0].kind == "quota_alert"
    assert "8000" in alerts[0].body


def test_quota_units_below_threshold_no_alert(db):
    session, org, user = db
    quota_service.record_quota_use(session, org.id, 7999, operation="videos.list")
    assert quota_service.check_thresholds(
        session, org.id, user.id, quota_limit=10000, threshold=0.8) == []


def test_alert_email_hook_called(db, monkeypatch):
    session, org, user = db
    seen = []
    monkeypatch.setattr(quota_service, "ALERT_EMAIL_HOOK",
                        lambda note: seen.append(note))
    _seed_spend(session, org.id, 10.00)
    alerts = quota_service.check_thresholds(
        session, org.id, user.id, spend_limit_usd=10.0, threshold=0.8)
    assert len(alerts) == 1 and seen == alerts


def test_quota_status_shape(db):
    session, org, user = db
    _seed_spend(session, org.id, 2.00)
    status = quota_service.quota_status(session, org.id)
    assert status["spend_usd_today"] == 2.00
    assert status["spend_limit_usd"] == 10.0
    assert status["spend_pct"] == 20.0
    assert status["alert_threshold"] == 0.8
    assert status["spend_alert"] is False


# --- API endpoints (mock client: no OAuth token connected) ---

def test_api_import_endpoint(authed_client):
    client, token, _login = authed_client
    r = client.post("/api/v1/analytics/import",
                    json={"video_ids": ["mock-video-123"]},
                    headers=auth_headers(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["imported_snapshots"] == 1
    assert body["snapshots"][0]["video_id"] == "mock-video-123"
    assert body["alerts"] == []


def test_api_import_endpoint_requires_input(authed_client):
    client, token, _login = authed_client
    r = client.post("/api/v1/analytics/import", json={},
                    headers=auth_headers(token))
    assert r.status_code == 400


def test_api_quota_endpoint(authed_client):
    client, token, _login = authed_client
    r = client.get("/api/v1/analytics/quota", headers=auth_headers(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["spend_limit_usd"] == 10.0
    assert body["quota_limit"] == 10000
    assert body["spend_alert"] is False and body["quota_alert"] is False
