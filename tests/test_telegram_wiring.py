"""Telegram wiring (v1.1, Step 7b integration).

The notifier service itself is tested in test_telegram_notifier.py.
These tests prove the API routes actually CALL it: an approval request
fires notify_approval_needed, an upload fires notify_upload_done (and
notify_publish_done only when the upload goes public). The fake notifier
records calls instead of hitting the network; the real notifier is a
no-op when TELEGRAM_* are unset, so unconfigured installs are unaffected.
"""
from tests.conftest import auth_headers


class _FakeNotifier:
    def __init__(self):
        self.calls = []

    async def notify_approval_needed(self, project_title, stage):
        self.calls.append(("approval_needed", project_title, stage))
        return True

    async def notify_upload_done(self, project_title, youtube_video_id=None):
        self.calls.append(("upload_done", project_title, youtube_video_id))
        return True

    async def notify_publish_done(self, project_title, youtube_video_id=None):
        self.calls.append(("publish_done", project_title, youtube_video_id))
        return True


def _project(client, token, title="Wiring test"):
    r = client.post("/api/v1/projects", headers=auth_headers(token),
                    json={"title": title, "niche": "test", "language": "en"})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_approval_request_notifies_telegram(authed_client, monkeypatch):
    from backend.app.api import approvals
    fake = _FakeNotifier()
    monkeypatch.setattr(approvals, "get_notifier", lambda: fake)
    client, token, _ = authed_client
    pid = _project(client, token)
    r = client.post(f"/api/v1/projects/{pid}/approvals",
                    headers=auth_headers(token),
                    json={"kind": "stage", "stage": "SCRIPT"})
    assert r.status_code == 201, r.text
    assert ("approval_needed", "Wiring test", "SCRIPT") in fake.calls


def test_upload_notifies_telegram_private_then_public(authed_client, monkeypatch):
    from backend.app.api import uploads
    fake = _FakeNotifier()
    monkeypatch.setattr(uploads, "get_notifier", lambda: fake)
    client, token, _ = authed_client
    pid = _project(client, token)
    # Private upload: upload-done only, no publish notification.
    r = client.post(f"/api/v1/projects/{pid}/uploads",
                    headers=auth_headers(token),
                    json={"channel_id": None, "privacy": "private"})
    assert r.status_code == 201, r.text
    kinds = [c[0] for c in fake.calls]
    assert "upload_done" in kinds
    assert "publish_done" not in kinds
    # Public upload: both upload-done and publish-done.
    fake.calls.clear()
    r = client.post(f"/api/v1/projects/{pid}/uploads",
                    headers=auth_headers(token),
                    json={"channel_id": None, "privacy": "public"})
    assert r.status_code == 201, r.text
    kinds = [c[0] for c in fake.calls]
    assert "upload_done" in kinds
    assert "publish_done" in kinds


def test_telegram_failure_does_not_break_approval(authed_client, monkeypatch):
    """A notifier that raises must not break the approval request."""
    from backend.app.api import approvals
    from backend.app.services.telegram_notifier import TelegramError

    class _FailingNotifier(_FakeNotifier):
        async def notify_approval_needed(self, project_title, stage):
            raise TelegramError("boom")

    monkeypatch.setattr(approvals, "get_notifier", lambda: _FailingNotifier())
    client, token, _ = authed_client
    pid = _project(client, token)
    r = client.post(f"/api/v1/projects/{pid}/approvals",
                    headers=auth_headers(token),
                    json={"kind": "stage", "stage": "SCRIPT"})
    assert r.status_code == 201, r.text
