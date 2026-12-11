"""Telegram notifications (Step 7b, v1.1).

Sends Bot API messages on approval-needed, upload-done and publish-done
events. Configuration comes from the environment only — no config.py
changes were in scope for this step, so the two settings are read here
with safe defaults (unset = not configured):

    TELEGRAM_BOT_TOKEN   Bot token from @BotFather
    TELEGRAM_CHAT_ID     Chat / channel id that receives the messages

When either value is missing the notifier is a no-op: every notify/send
call logs an info message and returns False instead of raising, so a
missing Telegram setup can never crash a pipeline or approval flow.
Real sends use httpx with a 10 s timeout; Telegram API errors and
transport errors are mapped to :class:`TelegramError`.
"""
import asyncio
import logging
import os

import httpx

logger = logging.getLogger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org"
SEND_TIMEOUT_SECONDS = 10.0


class TelegramError(Exception):
    """Raised when a configured Telegram send fails (API or transport)."""


class TelegramNotifier:
    """Minimal Telegram Bot API notifier. Safe to construct unconfigured."""

    def __init__(self, bot_token: str | None = None,
                 chat_id: str | None = None,
                 timeout: float = SEND_TIMEOUT_SECONDS) -> None:
        self.bot_token = bot_token if bot_token is not None else os.environ.get("TELEGRAM_BOT_TOKEN") or None
        self.chat_id = chat_id if chat_id is not None else os.environ.get("TELEGRAM_CHAT_ID") or None
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        """True only when both a bot token and a chat id are set."""
        return bool(self.bot_token and self.chat_id)

    def _send_url(self) -> str:
        return f"{TELEGRAM_API_BASE}/bot{self.bot_token}/sendMessage"

    async def send_message(self, text: str) -> bool:
        """Send one plain-text message.

        Returns True on a successful send, False (with a log line) when
        Telegram is not configured. Raises TelegramError on API or
        transport failure — callers that must not fail should catch it.
        """
        if not self.configured:
            logger.info("Telegram not configured (TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID missing); skipping notification.")
            return False
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self._send_url(),
                    json={"chat_id": self.chat_id, "text": text,
                          "disable_web_page_preview": True},
                )
        except httpx.HTTPError as exc:
            raise TelegramError(f"Telegram request failed: {exc}") from exc
        if response.status_code != 200:
            raise TelegramError(
                f"Telegram API returned HTTP {response.status_code}: "
                f"{response.text[:300]}")
        try:
            payload = response.json()
        except ValueError as exc:
            raise TelegramError("Telegram API returned a non-JSON response.") from exc
        if not payload.get("ok"):
            raise TelegramError(
                f"Telegram API error: {payload.get('description', 'unknown error')}")
        return True

    async def notify_approval_needed(self, project_title: str, stage: str) -> bool:
        """Human gate is waiting: a project needs an approval decision."""
        return await self.send_message(
            f"Approval needed: '{project_title}' is waiting at stage '{stage}'. "
            "Open the dashboard to approve, reject, or request a revision.")

    async def notify_upload_done(self, project_title: str,
                                 youtube_video_id: str | None = None) -> bool:
        """A video finished uploading to YouTube (still a private draft)."""
        suffix = f" (video id {youtube_video_id})" if youtube_video_id else ""
        return await self.send_message(
            f"Upload done: '{project_title}' was uploaded to YouTube{suffix}. "
            "It is still a private draft — nothing publishes without approval.")

    async def notify_publish_done(self, project_title: str,
                                  youtube_video_id: str | None = None) -> bool:
        """A video was published on YouTube after approval."""
        suffix = f" — https://www.youtube.com/watch?v={youtube_video_id}" if youtube_video_id else ""
        return await self.send_message(
            f"Published: '{project_title}' is now live on YouTube{suffix}.")


def get_notifier() -> TelegramNotifier:
    """Notifier built from the current environment (TELEGRAM_* vars)."""
    return TelegramNotifier()


def notify_blocking(coro) -> bool:
    """Run a notifier coroutine from sync code; never raise.

    Used by the sync FastAPI endpoints. When Telegram is not configured
    the underlying call returns False; any transport/API error is logged
    and swallowed here so a notification failure can never break an
    approval, upload or publish flow. Must be called from sync code
    (no running event loop) — the API endpoints are sync.
    """
    try:
        return bool(asyncio.run(coro))
    except Exception as exc:  # noqa: BLE001 — notifications must never break flows
        logger.warning("Telegram notification failed (ignored): %s", exc)
        return False
