"""Image adapters: OpenAI DALL-E, Stability (real HTTP) + Mock.

Stability (v1.1, wired for real)
--------------------------------
Endpoint: ``POST https://api.stability.ai/v2beta/stable-image/generate/sd3``
(multipart form). Required config: ``STABILITY_API_KEY`` (env var, also
``settings.stability_api_key``). Optional model override via the provider
``model`` argument (default ``sd3.5-large``); ``size`` is mapped to a
Stability ``aspect_ratio`` (unknown sizes fall back to ``1:1``).
Errors are mapped: 401/403 -> invalid key, 402 -> payment required,
429 -> ``ProviderRateLimited``, anything else -> ``ProviderError`` with
the API's message when it returns one. No key -> ``ProviderNotConfigured``.
"""
import os

import httpx

from .base import BaseProvider, ProviderError, ProviderNotConfigured, ProviderRateLimited

STABILITY_API_URL = "https://api.stability.ai/v2beta/stable-image/generate/sd3"
STABILITY_DEFAULT_MODEL = "sd3.5-large"

# Stability v2beta aspect ratios for common requested sizes.
_SIZE_TO_ASPECT_RATIO = {
    "1024x1024": "1:1", "1792x1024": "16:9", "1024x1792": "9:16",
    "1536x640": "21:9", "640x1536": "9:21", "1344x768": "3:2",
    "768x1344": "2:3", "1328x1328": "1:1",
}


def _raise_for_stability_error(resp: httpx.Response) -> None:
    status = resp.status_code
    if status in (401, 403):
        raise ProviderError(
            "Stability: invalid or missing API key (HTTP %s). "
            "Check STABILITY_API_KEY." % status)
    if status == 402:
        raise ProviderError(
            "Stability: payment required (HTTP 402) — account credits/billing issue.")
    if status == 429:
        raise ProviderRateLimited("Stability: rate limited (HTTP 429).")
    detail = ""
    try:
        body = resp.json()
        if isinstance(body, dict):
            detail = str(body.get("message") or body.get("error") or body)
    except Exception:
        detail = resp.text[:300]
    raise ProviderError(f"Stability API error HTTP {status}: {detail}")


class BaseImageProvider(BaseProvider):
    kind = "image"

    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        raise NotImplementedError


class MockImageProvider(BaseImageProvider):
    name = "mock-image"

    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        path = out_path or "/tmp/mock_image.png"
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        # Minimal valid 1x1 PNG so downstream tools can open it.
        import base64
        data = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        with open(path, "wb") as f:
            f.write(data)
        return path


class OpenAIImageProvider(BaseImageProvider):
    name = "openai-image"

    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        self.require_key()
        try:
            from openai import AsyncOpenAI
        except ImportError as e:
            raise ProviderError("openai package not installed") from e
        client = AsyncOpenAI(api_key=self.api_key)
        resp = await client.images.generate(model=self.model or "dall-e-3", prompt=prompt, size=size, n=1)
        url = resp.data[0].url
        path = out_path or "/tmp/generated.png"
        async with httpx.AsyncClient() as c:
            r = await c.get(url)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
        return path


class StabilityImageProvider(BaseImageProvider):
    name = "stability"
    api_url = STABILITY_API_URL

    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        """Generate an image via the Stability API and save it to ``out_path``.

        Returns the local file path of the saved PNG. Raises
        ``ProviderNotConfigured`` without a key.
        """
        self.require_key()
        path = out_path or "/tmp/stability_image.png"
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        form = {
            "prompt": prompt,
            "output_format": "png",
            "aspect_ratio": _SIZE_TO_ASPECT_RATIO.get(size, "1:1"),
            "model": self.model or STABILITY_DEFAULT_MODEL,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "image/*"}
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(self.api_url, headers=headers, data=form)
        except httpx.RequestError as exc:
            raise ProviderError(f"Stability request failed: {exc}") from exc
        if resp.status_code == 200:
            with open(path, "wb") as f:
                f.write(resp.content)
            return path
        _raise_for_stability_error(resp)
        raise AssertionError("unreachable")  # _raise_for_stability_error always raises


def get_image_provider(name: str, api_key: str = "", model: str = "") -> BaseImageProvider:
    return {"openai": OpenAIImageProvider, "stability": StabilityImageProvider,
            "mock": MockImageProvider}.get(name.lower(), MockImageProvider)(
                api_key=api_key, model=model)
