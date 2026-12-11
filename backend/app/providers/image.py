"""Image adapters: OpenAI DALL-E, Stability + Mock."""
import os
from .base import BaseProvider, ProviderError

class BaseImageProvider(BaseProvider):
    kind="image"
    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        raise NotImplementedError

class MockImageProvider(BaseImageProvider):
    name="mock-image"
    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        path = out_path or "/tmp/mock_image.png"
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        # Minimal valid 1x1 PNG so downstream tools can open it.
        import base64
        data = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
        with open(path, "wb") as f: f.write(data)
        return path

class OpenAIImageProvider(BaseImageProvider):
    name="openai-image"
    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        self.require_key()
        try:
            from openai import AsyncOpenAI
        except ImportError as e: raise ProviderError("openai package not installed") from e
        client = AsyncOpenAI(api_key=self.api_key)
        resp = await client.images.generate(model=self.model or "dall-e-3", prompt=prompt, size=size, n=1)
        import httpx
        url = resp.data[0].url
        path = out_path or "/tmp/generated.png"
        async with httpx.AsyncClient() as c:
            r = await c.get(url); r.raise_for_status()
            with open(path, "wb") as f: f.write(r.content)
        return path

class StabilityImageProvider(BaseImageProvider):
    name="stability"
    async def generate(self, prompt: str, size: str = "1024x1024", out_path: str = "") -> str:
        self.require_key()
        raise ProviderError("Stability provider: HTTP call not wired in this build; use OpenAI or Mock. Key is configured.")

def get_image_provider(name: str, api_key: str = "") -> BaseImageProvider:
    return {"openai": OpenAIImageProvider, "stability": StabilityImageProvider, "mock": MockImageProvider}.get(name.lower(), MockImageProvider)(api_key=api_key)
