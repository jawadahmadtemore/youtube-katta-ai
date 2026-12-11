"""Step 4: real provider wiring, with HTTP mocked (no keys, no network).

Covered (backend/app/providers/):
- image.StabilityImageProvider: real Stability v2beta call; success saves
  the PNG, missing key -> ProviderNotConfigured, 401/402/429 mapped.
- video.RunwayProvider: real Runway create + task polling; success
  returns the video URL, FAILED task / bad duration / missing key raise.
- music.LocalMusicProvider: serves files from a local licensed library
  (manifest or filename mood match); empty library raises, never fakes.
- music.HttpMusicProvider: generic stock-music interface; a track is
  only reported after its bytes are really downloaded.
Mocks are untouched and still work.
"""
import asyncio
import json

import pytest

from backend.app.providers import base as pb
from backend.app.providers import image as img
from backend.app.providers import music as mus
from backend.app.providers import video as vid


class FakeResponse:
    def __init__(self, status_code=200, content=b"", json_data=None):
        self.status_code = status_code
        self.content = content
        self._json = json_data
        self.text = content.decode("utf-8", "replace") if content else ""

    def json(self):
        if self._json is not None:
            return self._json
        return json.loads(self.content)


class FakeAsyncClient:
    """Stands in for httpx.AsyncClient. ``responses`` maps
    (method, url-substring) -> FakeResponse or a list of them (popped in
    order, for polling). All calls are recorded."""

    def __init__(self, responses):
        self._responses = responses
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def _next(self, method, url, kwargs):
        self.calls.append((method, url, kwargs))
        for (m, substr), value in self._responses.items():
            if m == method and substr in url:
                if isinstance(value, list):
                    return value.pop(0)
                return value
        raise AssertionError(f"unexpected {method} {url}")

    async def post(self, url, **kw):
        return self._next("POST", url, kw)

    async def get(self, url, **kw):
        return self._next("GET", url, kw)


def _patch_httpx(monkeypatch, module, fake):
    monkeypatch.setattr(module.httpx, "AsyncClient",
                        lambda *a, **k: fake)


# --- Stability ---

def test_stability_success_saves_png(tmp_path, monkeypatch):
    fake = FakeAsyncClient({("POST", "stability.ai"): FakeResponse(200, content=b"\x89PNG-FAKE")})
    _patch_httpx(monkeypatch, img, fake)
    out = str(tmp_path / "img.png")
    provider = img.StabilityImageProvider(api_key="sk-test-not-real")
    path = asyncio.run(provider.generate("a sunset", out_path=out))
    assert path == out
    assert open(out, "rb").read() == b"\x89PNG-FAKE"
    method, url, kwargs = fake.calls[0]
    assert kwargs["headers"]["Authorization"] == "Bearer sk-test-not-real"
    assert kwargs["data"]["prompt"] == "a sunset"
    assert kwargs["data"]["aspect_ratio"] == "1:1"


def test_stability_missing_key_raises_not_configured(tmp_path):
    provider = img.StabilityImageProvider(api_key="")
    with pytest.raises(pb.ProviderNotConfigured):
        asyncio.run(provider.generate("x", out_path=str(tmp_path / "i.png")))


@pytest.mark.parametrize("status,match", [
    (401, "invalid"), (403, "invalid"), (402, "payment"), (500, "HTTP 500")])
def test_stability_error_mapping(tmp_path, monkeypatch, status, match):
    fake = FakeAsyncClient({("POST", "stability.ai"): FakeResponse(
        status, json_data={"message": "boom"})})
    _patch_httpx(monkeypatch, img, fake)
    provider = img.StabilityImageProvider(api_key="sk-test-not-real")
    with pytest.raises(pb.ProviderError, match=match):
        asyncio.run(provider.generate("x", out_path=str(tmp_path / "i.png")))


def test_stability_rate_limited(tmp_path, monkeypatch):
    fake = FakeAsyncClient({("POST", "stability.ai"): FakeResponse(429, json_data={})})
    _patch_httpx(monkeypatch, img, fake)
    provider = img.StabilityImageProvider(api_key="sk-test-not-real")
    with pytest.raises(pb.ProviderRateLimited):
        asyncio.run(provider.generate("x", out_path=str(tmp_path / "i.png")))


# --- Runway ---

def test_runway_success_polls_then_returns_url(monkeypatch):
    fake = FakeAsyncClient({
        ("POST", "text_to_video"): FakeResponse(201, json_data={"id": "task_123"}),
        ("GET", "/v1/tasks/"): [
            FakeResponse(200, json_data={"id": "task_123", "status": "PENDING"}),
            FakeResponse(200, json_data={"id": "task_123", "status": "SUCCEEDED",
                                         "output": ["https://cdn.runwayml.com/v.mp4"]}),
        ],
    })
    _patch_httpx(monkeypatch, vid, fake)
    provider = vid.RunwayProvider(api_key="rw-test-not-real")
    url = asyncio.run(provider.generate_clip(
        "a cat", duration_seconds=5, poll_interval_seconds=0))
    assert url == "https://cdn.runwayml.com/v.mp4"
    assert fake.calls[0][2]["headers"]["X-Runway-Version"] == "2024-11-06"
    assert fake.calls[0][2]["json"]["promptText"] == "a cat"


def test_runway_missing_key_raises_not_configured():
    provider = vid.RunwayProvider(api_key="")
    with pytest.raises(pb.ProviderNotConfigured):
        asyncio.run(provider.generate_clip("x"))


def test_runway_create_unauthorized(monkeypatch):
    fake = FakeAsyncClient({("POST", "text_to_video"): FakeResponse(
        401, json_data={"message": "bad key"})})
    _patch_httpx(monkeypatch, vid, fake)
    provider = vid.RunwayProvider(api_key="rw-test-not-real")
    with pytest.raises(pb.ProviderError, match="invalid"):
        asyncio.run(provider.generate_clip("x"))


def test_runway_failed_task_raises(monkeypatch):
    fake = FakeAsyncClient({
        ("POST", "text_to_video"): FakeResponse(201, json_data={"id": "task_9"}),
        ("GET", "/v1/tasks/"): FakeResponse(200, json_data={
            "id": "task_9", "status": "FAILED", "failure": "content policy"}),
    })
    _patch_httpx(monkeypatch, vid, fake)
    provider = vid.RunwayProvider(api_key="rw-test-not-real")
    with pytest.raises(pb.ProviderError, match="content policy"):
        asyncio.run(provider.generate_clip("x", poll_interval_seconds=0))


def test_runway_bad_duration_rejected_before_any_http_call(monkeypatch):
    fake = FakeAsyncClient({})
    _patch_httpx(monkeypatch, vid, fake)
    provider = vid.RunwayProvider(api_key="rw-test-not-real")
    with pytest.raises(pb.ProviderError, match="5 or 10"):
        asyncio.run(provider.generate_clip("x", duration_seconds=7))
    assert fake.calls == []


# --- Local music library ---

def _write(tmp_path, name, data=b"fake-audio"):
    p = tmp_path / name
    p.write_bytes(data)
    return p


def test_local_music_mood_match_by_filename(tmp_path):
    _write(tmp_path, "calm-piano.mp3")
    _write(tmp_path, "energetic-drums.wav")
    provider = mus.LocalMusicProvider(library_path=str(tmp_path))
    assert asyncio.run(provider.get_track("calm")) == str(tmp_path / "calm-piano.mp3")


def test_local_music_manifest_match(tmp_path):
    _write(tmp_path, "track1.mp3")
    (tmp_path / "library.json").write_text(json.dumps(
        {"tracks": [{"file": "track1.mp3", "mood": "focus",
                     "duration_seconds": 90, "license": "CC-BY 4.0"}]}))
    provider = mus.LocalMusicProvider(library_path=str(tmp_path))
    assert asyncio.run(provider.get_track("focus")) == str(tmp_path / "track1.mp3")


def test_local_music_empty_library_raises(tmp_path):
    provider = mus.LocalMusicProvider(library_path=str(tmp_path))
    with pytest.raises(pb.ProviderError, match="No licensed track"):
        asyncio.run(provider.get_track("calm"))


# --- HTTP music provider ---

def test_http_music_downloads_real_bytes(tmp_path, monkeypatch):
    fake = FakeAsyncClient({
        ("GET", "/tracks"): FakeResponse(200, json_data={
            "tracks": [{"download_url": "https://cdn.example.com/t/ambient.mp3",
                        "license": "CC0"}]}),
        ("GET", "cdn.example.com"): FakeResponse(200, content=b"MP3DATA"),
    })
    _patch_httpx(monkeypatch, mus, fake)
    provider = mus.HttpMusicProvider(
        api_key="mu-test-not-real", base_url="https://music.example.com",
        download_dir=str(tmp_path / "downloads"))
    path = asyncio.run(provider.get_track("calm"))
    assert path == str(tmp_path / "downloads" / "ambient.mp3")
    assert open(path, "rb").read() == b"MP3DATA"


def test_http_music_no_base_url_raises():
    with pytest.raises(pb.ProviderError, match="MUSIC_API_BASE_URL"):
        mus.HttpMusicProvider(api_key="x", base_url="")


def test_http_music_no_tracks_raises(tmp_path, monkeypatch):
    fake = FakeAsyncClient({("GET", "/tracks"): FakeResponse(200, json_data={"tracks": []})})
    _patch_httpx(monkeypatch, mus, fake)
    provider = mus.HttpMusicProvider(
        api_key="x", base_url="https://music.example.com",
        download_dir=str(tmp_path))
    with pytest.raises(pb.ProviderError, match="no downloadable track"):
        asyncio.run(provider.get_track("calm"))


def test_http_music_api_error_raises(tmp_path, monkeypatch):
    fake = FakeAsyncClient({("GET", "/tracks"): FakeResponse(500, content=b"oops")})
    _patch_httpx(monkeypatch, mus, fake)
    provider = mus.HttpMusicProvider(
        api_key="x", base_url="https://music.example.com",
        download_dir=str(tmp_path))
    with pytest.raises(pb.ProviderError, match="HTTP 500"):
        asyncio.run(provider.get_track("calm"))


def test_mock_music_still_works():
    provider = mus.get_music_provider("mock")
    assert asyncio.run(provider.get_track("calm")) == "mock://music/calm-60s.mp3"


def test_unknown_music_provider_rejected():
    with pytest.raises(pb.ProviderError):
        mus.get_music_provider("spotify")
