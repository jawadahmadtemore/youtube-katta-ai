"""Daily YouTube quota + provider-spend tracking with threshold alerts.

How it works
------------
- Provider spend: summed from ``UsageRecord.cost_usd`` for the
  organisation, for today (UTC). YouTube API quota: summed from
  ``UsageRecord`` rows with ``provider="youtube"`` and
  ``unit_type="quota_units"`` — record them with :func:`record_quota_use`
  whenever the app calls the YouTube Data/Analytics API (1 unit per
  ``videos.list``-style call; the exact cost per call is whatever the
  caller passes in).
- :func:`check_thresholds` compares both totals against their configured
  daily limits (``DAILY_SPEND_LIMIT_USD``, default $10, and
  ``DAILY_YOUTUBE_QUOTA_LIMIT``, default 10000 units — the YouTube
  default daily quota) and, at or above ``QUOTA_ALERT_THRESHOLD``
  (default 0.8 = 80%), creates one :class:`Notification` per kind per
  user per day (deduplicated, so a noisy day produces one alert, not
  one per call) and fires the optional email hook.
- Email: there is no mailer wired in by default. Set
  ``ALERT_EMAIL`` to a recipient address and register a hook with
  :func:`set_alert_email_hook` (a callable taking the created
  ``Notification``) — e.g. from the Celery worker or app startup —
  or the alert stays in-app only, which is the honest default.

Env vars: ``DAILY_SPEND_LIMIT_USD``, ``DAILY_YOUTUBE_QUOTA_LIMIT``,
``QUOTA_ALERT_THRESHOLD``, ``ALERT_EMAIL``.
"""
import logging
from datetime import date
from typing import Callable

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.youtube import Notification, UsageRecord

logger = logging.getLogger(__name__)

ALERT_KIND_SPEND = "cost_alert"
ALERT_KIND_QUOTA = "quota_alert"
YOUTUBE_QUOTA_PROVIDER = "youtube"
YOUTUBE_QUOTA_UNIT_TYPE = "quota_units"

# Optional email hook: set_alert_email_hook(fn) where fn(notification) -> None.
ALERT_EMAIL_HOOK: Callable[[Notification], None] | None = None


def set_alert_email_hook(fn: Callable[[Notification], None] | None) -> None:
    global ALERT_EMAIL_HOOK
    ALERT_EMAIL_HOOK = fn


def _today() -> str:
    return date.today().isoformat()


def _today_filter(column):
    # func.date() works on both SQLite (tests) and Postgres.
    return func.date(column) == _today()


def daily_spend_usd(db: Session, organization_id: int) -> float:
    """Provider spend (USD) recorded for the organisation today."""
    total = db.query(func.coalesce(func.sum(UsageRecord.cost_usd), 0.0)).filter(
        UsageRecord.organization_id == organization_id,
        _today_filter(UsageRecord.created_at)).scalar()
    return round(float(total or 0.0), 4)


def daily_quota_units(db: Session, organization_id: int) -> float:
    """YouTube API quota units recorded for the organisation today."""
    total = db.query(func.coalesce(func.sum(UsageRecord.units), 0.0)).filter(
        UsageRecord.organization_id == organization_id,
        UsageRecord.provider == YOUTUBE_QUOTA_PROVIDER,
        UsageRecord.unit_type == YOUTUBE_QUOTA_UNIT_TYPE,
        _today_filter(UsageRecord.created_at)).scalar()
    return float(total or 0.0)


def record_quota_use(db: Session, organization_id: int, units: float,
                     operation: str = "youtube_api_call") -> UsageRecord:
    """Log YouTube API quota consumption (``units`` quota units) so the
    daily total — and the 80% alert — reflect real API use."""
    row = UsageRecord(organization_id=organization_id, provider=YOUTUBE_QUOTA_PROVIDER,
                      model=operation, units=float(units),
                      unit_type=YOUTUBE_QUOTA_UNIT_TYPE, cost_usd=0.0)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _alert_once(db: Session, user_id: int, kind: str, title: str, body: str) -> Notification | None:
    """Create the alert unless one of this kind already exists for the
    user today. Returns the new Notification, or None when deduped."""
    existing = db.query(Notification).filter(
        Notification.user_id == user_id, Notification.kind == kind,
        _today_filter(Notification.created_at)).first()
    if existing:
        return None
    note = Notification(user_id=user_id, title=title, body=body, kind=kind)
    db.add(note)
    db.commit()
    db.refresh(note)
    _send_alert_email(note)
    return note


def _send_alert_email(note: Notification) -> None:
    if ALERT_EMAIL_HOOK is not None:
        try:
            ALERT_EMAIL_HOOK(note)
        except Exception as exc:  # noqa: BLE001 - a broken hook must not break the alert
            logger.exception("Alert email hook failed for notification %s: %s", note.id, exc)
    elif settings.alert_email:
        logger.info(
            "Alert email recipient %s is configured but no email hook is "
            "registered; notification %s stored in-app only.",
            settings.alert_email, note.id)


def check_thresholds(db: Session, organization_id: int, user_id: int, *,
                     spend_limit_usd: float | None = None,
                     quota_limit: int | None = None,
                     threshold: float | None = None) -> list[Notification]:
    """Check today's spend and quota against their limits. Creates (at
    most one per kind per day) a Notification for each limit at or above
    ``threshold`` of its configured maximum. Returns created alerts."""
    spend_limit = settings.daily_spend_limit_usd if spend_limit_usd is None else spend_limit_usd
    quota_lim = settings.daily_youtube_quota_limit if quota_limit is None else quota_limit
    thresh = settings.quota_alert_threshold if threshold is None else threshold
    alerts: list[Notification] = []

    spend = daily_spend_usd(db, organization_id)
    if spend_limit > 0 and spend >= thresh * spend_limit:
        pct = round(100 * spend / spend_limit, 1)
        note = _alert_once(
            db, user_id, ALERT_KIND_SPEND,
            f"Provider spend at {pct}% of daily limit",
            f"Today's provider spend is ${spend:.2f} — {pct}% of the "
            f"${spend_limit:.2f} daily limit. New AI jobs will keep adding "
            "cost; consider pausing generation or raising the limit.")
        if note:
            alerts.append(note)

    quota = daily_quota_units(db, organization_id)
    if quota_lim > 0 and quota >= thresh * quota_lim:
        pct = round(100 * quota / quota_lim, 1)
        note = _alert_once(
            db, user_id, ALERT_KIND_QUOTA,
            f"YouTube API quota at {pct}% of daily limit",
            f"Today's YouTube API usage is {int(quota)} of {quota_lim} quota "
            f"units ({pct}%). YouTube will reject further calls when the "
            "quota is exhausted; uploads/analytics imports may fail until "
            "the quota resets (midnight Pacific Time).")
        if note:
            alerts.append(note)
    return alerts


def quota_status(db: Session, organization_id: int) -> dict:
    """Today's usage vs limits, for the API/status display."""
    spend = daily_spend_usd(db, organization_id)
    quota = daily_quota_units(db, organization_id)
    spend_limit = settings.daily_spend_limit_usd
    quota_lim = settings.daily_youtube_quota_limit
    thresh = settings.quota_alert_threshold
    return {
        "date": _today(),
        "spend_usd_today": spend,
        "spend_limit_usd": spend_limit,
        "spend_pct": round(100 * spend / spend_limit, 1) if spend_limit else 0.0,
        "quota_units_today": int(quota),
        "quota_limit": quota_lim,
        "quota_pct": round(100 * quota / quota_lim, 1) if quota_lim else 0.0,
        "alert_threshold": thresh,
        "spend_alert": bool(spend_limit and spend >= thresh * spend_limit),
        "quota_alert": bool(quota_lim and quota >= thresh * quota_lim),
    }
