"""Telegram notifier (Step 7b, v1.1).

HTTP is mocked by replacing httpx.AsyncClient with a fake that records
the request and returns canned responses — no real network call is made
and no real token is used anywhere.
"""
import httpx
import pytest

from backend.app.services.telegram_notifier import (
    TelegramError, TelegramNotifier, get_notifier)


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {"ok": True, "result": {}}
        self.text = text or "{}"

    def json(self):
        return self._payload


class FakeAsyncClient:
    """Stand-in for httpx.AsyncClient; class attrs hold the last call."""

    last_url: str | None = None
    last_json: dict | None = None
    response: FakeResponse = FakeResponse()
    error: Exception | None = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, json=None):
        FakeAsyncClient.last_url = url
        FakeAsyncClient.last_json = json
        if FakeAsyncClient.error is not None:
            raise FakeAsyncClient.error
        return FakeAsyncClient.response


@pytest.fixture(autouse=True)
def fake_http(monkeypatch):
    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)
    FakeAsyncClient.last_url = None
    FakeAsyncClient.last_json = None
    FakeAsyncClient.response = FakeResponse()
    FakeAsyncClient.error = None
    yield


def _configured():
    return TelegramNotifier(bot_token="test-token-not-real", chat_id="123456")


async def test_send_succeeds_and_posts_to_bot_api():
    notifier = _configured()
    assert notifier.configured is True
    assert await notifier.send_message("hello") is True
    assert FakeAsyncClient.last_url == (
        "https://api.telegram.org/bottest-token-not-real/sendMessage")
    assert FakeAsyncClient.last_json == {
        "chat_id": "123456", "text": "hello",
        "disable_web_page_preview": True}


async def test_approval_upload_publish_notifications():
    notifier = _configured()
    assert await notifier.notify_approval_needed("My Video", "SCRIPT") is True
    assert "Approval needed" in FakeAsyncClient.last_json["text"]
    assert "My Video" in FakeAsyncClient.last_json["text"]
    assert await notifier.notify_upload_done("My Video", "abc123") is True
    assert "Upload done" in FakeAsyncClient.last_json["text"]
    assert "abc123" in FakeAsyncClient.last_json["text"]
    assert await notifier.notify_publish_done("My Video", "abc123") is True
    assert "Published" in FakeAsyncClient.last_json["text"]
    assert "youtube.com/watch?v=abc123" in FakeAsyncClient.last_json["text"]


async def test_not_configured_is_noop_and_never_crashes(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    notifier = TelegramNotifier(bot_token="", chat_id="")
    assert notifier.configured is False
    assert await notifier.send_message("hello") is False
    assert await notifier.notify_approval_needed("V", "SCRIPT") is False
    assert FakeAsyncClient.last_url is None  # no HTTP attempt at all
    # Same via the env-based factory when nothing is configured.
    assert get_notifier().configured is False


async def test_api_http_error_is_mapped_to_telegram_error():
    FakeAsyncClient.response = FakeResponse(status_code=403, text="Forbidden")
    with pytest.raises(TelegramError, match="403"):
        await _configured().send_message("hello")


async def test_api_ok_false_is_mapped_to_telegram_error():
    FakeAsyncClient.response = FakeResponse(
        payload={"ok": False, "description": "Forbidden: bot was blocked"})
    with pytest.raises(TelegramError, match="bot was blocked"):
        await _configured().send_message("hello")


async def test_transport_error_is_mapped_to_telegram_error():
    FakeAsyncClient.error = httpx.ConnectError("connection refused")
    with pytest.raises(TelegramError, match="Telegram request failed"):
        await _configured().send_message("hello")
