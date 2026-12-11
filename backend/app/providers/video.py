"""Video-generation adapters: Runway (real HTTP, async job polling) + Mock.

Runway (v1.1, wired for real)
-----------------------------
API: ``https://api.dev.runwayml.com`` (Runway API, ``X-Runway-Version:
2024-11-06``). Required config: ``RUNWAY_API_KEY`` (env var, also
``settings.runway_api_key``).
Flow: ``POST /v1/text_to_video`` with ``{promptText, model, duration,
ratio}`` -> task ``id``; then poll ``GET /v1/tasks/{id}`` until the task
is ``SUCCEEDED`` (returns the video ``output`` URL) or ``FAILED``.
``generate_clip`` returns the finished video URL (a remote URL, not a
local file — download it with the storage service if a local copy is
needed). Polling waits at most ``max_wait_seconds`` (default from
``settings.runway_max_wait_seconds`` = 600) at ``poll_interval_seconds``
(default 5). No key -> ``ProviderNotConfigured``. Errors are mapped:
401/403 -> invalid key, 429 -> ``ProviderRateLimited``, task failure or
timeout -> ``ProviderError``. ``gen3a_turbo`` (the default model) only
supports 5 or 10 second durations.
"""
import asyncio
import time

import httpx

from ..core.config import settings
from .base import BaseProvider, ProviderError, ProviderNotConfigured, ProviderRateLimited

RUNWAY_API_BASE = "https://api.dev.runwayml.com"
RUNWAY_API_VERSION = "2024-11-06"
RUNWAY_DEFAULT_MODEL = "gen3a_turbo"


def _raise_for_runway_error(resp: httpx.Response) -> None:
    status = resp.status_code
    if status in (401, 403):
        raise ProviderError(
            "Runway: invalid or missing API key (HTTP %s). "
            "Check RUNWAY_API_KEY." % status)
    if status == 429:
        raise ProviderRateLimited("Runway: rate limited (HTTP 429).")
    detail = ""
    try:
        body = resp.json()
        if isinstance(body, dict):
            detail = str(body.get("message") or body.get("error") or body)
    except Exception:
        detail = resp.text[:300]
    raise ProviderError(f"Runway API error HTTP {status}: {detail}")


class BaseVideoProvider(BaseProvider):
    kind = "video"

    async def generate_clip(self, prompt: str, duration_seconds: int = 5, aspect_ratio: str = "16:9") -> str:
        raise NotImplementedError


class MockVideoProvider(BaseVideoProvider):
    name = "mock-video"

    async def generate_clip(self, prompt: str, duration_seconds: int = 5, aspect_ratio: str = "16:9") -> str:
        return f"mock://clip/{abs(hash(prompt)) % 100000}.mp4"


class RunwayProvider(BaseVideoProvider):
    name = "runway"
    api_base = RUNWAY_API_BASE

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}",
                "X-Runway-Version": RUNWAY_API_VERSION,
                "Content-Type": "application/json"}

    async def generate_clip(self, prompt: str, duration_seconds: int = 5,
                            aspect_ratio: str = "16:9", *,
                            model: str | None = None,
                            max_wait_seconds: int | None = None,
                            poll_interval_seconds: float | None = None) -> str:
        """Generate a clip via Runway and return the finished video URL.

        Polls the task until SUCCEEDED/FAILED or ``max_wait_seconds``
        elapses. Raises ``ProviderNotConfigured`` without a key.
        """
        self.require_key()
        model = model or self.model or RUNWAY_DEFAULT_MODEL
        if model == "gen3a_turbo" and duration_seconds not in (5, 10):
            raise ProviderError(
                "Runway gen3a_turbo supports only 5 or 10 second durations; "
                f"got {duration_seconds}.")
        max_wait = (settings.runway_max_wait_seconds if max_wait_seconds is None
                    else max_wait_seconds)
        poll_interval = (settings.runway_poll_interval_seconds if poll_interval_seconds is None
                         else poll_interval_seconds)
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.api_base}/v1/text_to_video", headers=self._headers(),
                    json={"promptText": prompt, "model": model,
                          "duration": duration_seconds, "ratio": aspect_ratio})
                if resp.status_code not in (200, 201):
                    _raise_for_runway_error(resp)
                task_id = resp.json().get("id")
                if not task_id:
                    raise ProviderError("Runway: create-task response had no task id.")
                deadline = time.monotonic() + max_wait
                last_status = ""
                while True:
                    task_resp = await client.get(
                        f"{self.api_base}/v1/tasks/{task_id}", headers=self._headers())
                    if task_resp.status_code != 200:
                        _raise_for_runway_error(task_resp)
                    data = task_resp.json()
                    last_status = str(data.get("status", ""))
                    if last_status == "SUCCEEDED":
                        output = data.get("output") or []
                        if not output:
                            raise ProviderError(
                                f"Runway task {task_id} succeeded but returned no output URL.")
                        return str(output[0])
                    if last_status == "FAILED":
                        raise ProviderError(
                            f"Runway task {task_id} failed: "
                            f"{data.get('failure') or data.get('failureCode') or 'unknown reason'}")
                    if time.monotonic() > deadline:
                        raise ProviderError(
                            f"Runway task {task_id} did not finish within "
                            f"{max_wait}s (last status: {last_status or 'unknown'}).")
                    await asyncio.sleep(poll_interval)
        except httpx.RequestError as exc:
            raise ProviderError(f"Runway request failed: {exc}") from exc


def get_video_provider(name: str, api_key: str = "", model: str = "") -> BaseVideoProvider:
    return {"runway": RunwayProvider, "mock": MockVideoProvider}.get(
        name.lower(), MockVideoProvider)(api_key=api_key, model=model)
