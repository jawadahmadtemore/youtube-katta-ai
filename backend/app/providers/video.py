"""Video-generation adapters: Runway/Pika-style interface + Mock."""
from .base import BaseProvider, ProviderError
class BaseVideoProvider(BaseProvider):
    kind="video"
    async def generate_clip(self, prompt: str, duration_seconds: int = 5, aspect_ratio: str = "16:9") -> str:
        raise NotImplementedError
class MockVideoProvider(BaseVideoProvider):
    name="mock-video"
    async def generate_clip(self, prompt: str, duration_seconds: int = 5, aspect_ratio: str = "16:9") -> str:
        return f"mock://clip/{abs(hash(prompt)) % 100000}.mp4"
class RunwayProvider(BaseVideoProvider):
    name="runway"
    async def generate_clip(self, prompt: str, duration_seconds: int = 5, aspect_ratio: str = "16:9") -> str:
        self.require_key()
        raise ProviderError("Runway provider: API call not wired in this build; key is configured. Use Mock for local testing.")
def get_video_provider(name: str, api_key: str = "") -> BaseVideoProvider:
    return {"runway": RunwayProvider, "mock": MockVideoProvider}.get(name.lower(), MockVideoProvider)(api_key=api_key)
