"""Music/SFX providers: local licensed library + optional HTTP interface + Mock.

Local library (v1.1)
--------------------
``LocalMusicProvider`` serves audio files the operator placed in
``settings.music_library_path`` (default ``./media/music``) — see
``media/music/README.md`` for the licensing rules. Nothing is ever
downloaded or claimed from the internet: tracks only exist if a licensed
file is physically in the library. An optional ``library.json`` manifest
in the same directory can tag files with mood / duration / license::

    {"tracks": [{"file": "calm-piano.mp3", "mood": "calm",
                 "duration_seconds": 90, "license": "CC-BY 4.0, Artist"}]}

Without a manifest, a file matches a mood when its filename contains
the mood word. ``get_track`` returns the local file path, or raises
``ProviderError`` when the library has no matching track.

HTTP provider (v1.1, optional interface)
-----------------------------------------
``HttpMusicProvider`` speaks a small generic stock-music interface:
``GET {MUSIC_API_BASE_URL}/tracks?mood=<mood>&duration=<seconds>``
with ``Authorization: Bearer <MUSIC_API_KEY>``, expecting JSON
``{"tracks": [{"download_url": "...", "license": "...", ...}]}``.
The first track is really downloaded (``httpx``) into
``<library>/downloads/`` and its local path returned — a download is
only ever reported when the bytes were actually received. Point
``MUSIC_API_BASE_URL`` / ``MUSIC_API_KEY`` at a licensed stock-music
API that returns this shape; with no base URL the provider raises
``ProviderError`` explaining the missing config.

Mock (unchanged): returns a ``mock://`` URI, for tests only.
"""
import json
import os

import httpx

from ..core.config import settings
from .base import BaseProvider, ProviderError, ProviderRateLimited

SUPPORTED_EXTENSIONS = (".mp3", ".wav", ".ogg", ".flac", ".m4a")


class LocalMusicLibrary:
    """A directory of licensed audio files, optionally described by a
    ``library.json`` manifest. No downloads, no network."""

    def __init__(self, library_path: str):
        self.library_path = library_path

    def _manifest_tracks(self) -> list[dict]:
        manifest = os.path.join(self.library_path, "library.json")
        if not os.path.isfile(manifest):
            return []
        try:
            with open(manifest, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return []
        tracks = []
        for entry in data.get("tracks", []) if isinstance(data, dict) else []:
            path = os.path.join(self.library_path, str(entry.get("file", "")))
            if os.path.isfile(path):
                tracks.append({"path": path,
                               "mood": str(entry.get("mood", "")).lower(),
                               "duration_seconds": entry.get("duration_seconds"),
                               "license": entry.get("license", "")})
        return tracks

    def list_tracks(self) -> list[dict]:
        """All audio files in the library (manifest entries first, then
        any other supported audio file found on disk)."""
        tracks = self._manifest_tracks()
        seen = {t["path"] for t in tracks}
        if os.path.isdir(self.library_path):
            for name in sorted(os.listdir(self.library_path)):
                path = os.path.join(self.library_path, name)
                if path in seen or not os.path.isfile(path):
                    continue
                if os.path.splitext(name)[1].lower() in SUPPORTED_EXTENSIONS:
                    tracks.append({"path": path,
                                   "mood": os.path.splitext(name)[0].lower(),
                                   "duration_seconds": None, "license": ""})
        return tracks

    def find_track(self, mood: str = "calm", duration_seconds: int = 60) -> str | None:
        """Best matching track path, or ``None`` when the library is empty
        or has no track for the mood. Exact mood match wins; if no file
        matches the mood, any track is returned (the caller asked for
        background music, not a specific song)."""
        tracks = self.list_tracks()
        if not tracks:
            return None
        mood = (mood or "").lower()
        for track in tracks:
            if mood and mood in str(track.get("mood", "")).lower():
                return track["path"]
        return tracks[0]["path"]


class BaseMusicProvider(BaseProvider):
    kind = "music"

    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        raise NotImplementedError


class MockMusicProvider(BaseMusicProvider):
    name = "mock-music"

    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        return f"mock://music/{mood}-{duration_seconds}s.mp3"


class LocalMusicProvider(BaseMusicProvider):
    """Serve a track from the local licensed library. No API key needed."""

    name = "local-music"

    def __init__(self, api_key: str = "", library_path: str | None = None):
        super().__init__(api_key=api_key)
        self.library = LocalMusicLibrary(
            library_path or settings.music_library_path)

    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        track = self.library.find_track(mood, duration_seconds)
        if not track:
            raise ProviderError(
                f"No licensed track for mood={mood!r} in the local music "
                f"library ({self.library.library_path}). Add licensed audio "
                "files there (see media/music/README.md) — nothing is "
                "downloaded automatically.")
        return track


class HttpMusicProvider(BaseMusicProvider):
    """Optional HTTP stock-music interface (see module docstring for the
    expected JSON shape). Real download; a track is only reported after
    its bytes are saved locally."""

    name = "http-music"

    def __init__(self, api_key: str = "", base_url: str | None = None,
                 download_dir: str | None = None):
        super().__init__(api_key=api_key)
        self.base_url = (base_url or settings.music_api_base_url or "").rstrip("/")
        if not self.base_url:
            raise ProviderError(
                "Music HTTP provider needs MUSIC_API_BASE_URL set to a "
                "licensed stock-music API (see backend/app/providers/music.py).")
        self.download_dir = download_dir or os.path.join(
            settings.music_library_path, "downloads")

    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.get(
                    f"{self.base_url}/tracks",
                    params={"mood": mood, "duration": duration_seconds},
                    headers=headers)
        except httpx.RequestError as exc:
            raise ProviderError(f"Music API request failed: {exc}") from exc
        if resp.status_code in (401, 403):
            raise ProviderError(
                "Music API: invalid API key (HTTP %s). Check MUSIC_API_KEY."
                % resp.status_code)
        if resp.status_code == 429:
            raise ProviderRateLimited("Music API: rate limited (HTTP 429).")
        if resp.status_code != 200:
            raise ProviderError(
                f"Music API error HTTP {resp.status_code}: {resp.text[:300]}")
        body = resp.json()
        tracks = body.get("tracks", []) if isinstance(body, dict) else []
        if not tracks or not tracks[0].get("download_url"):
            raise ProviderError(
                f"Music API returned no downloadable track for mood={mood!r}.")
        url = tracks[0]["download_url"]
        filename = os.path.basename(url.split("?")[0]) or f"{mood}.mp3"
        os.makedirs(self.download_dir, exist_ok=True)
        path = os.path.join(self.download_dir, filename)
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                dl = await client.get(url, headers=headers)
        except httpx.RequestError as exc:
            raise ProviderError(f"Music download failed: {exc}") from exc
        if dl.status_code != 200:
            raise ProviderError(
                f"Music download failed HTTP {dl.status_code} for {url}.")
        with open(path, "wb") as f:
            f.write(dl.content)
        return path


def get_music_provider(name: str = "mock", api_key: str = "",
                       library_path: str | None = None,
                       base_url: str | None = None) -> BaseMusicProvider:
    lowered = name.lower()
    if lowered == "local":
        return LocalMusicProvider(api_key=api_key, library_path=library_path)
    if lowered == "http":
        return HttpMusicProvider(api_key=api_key, base_url=base_url)
    if lowered == "mock":
        return MockMusicProvider(api_key=api_key)
    raise ProviderError(f"Music provider {name} not wired; use mock, local, or http.")
