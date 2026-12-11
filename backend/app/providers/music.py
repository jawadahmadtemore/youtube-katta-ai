"""Music adapters: interface + Mock (no real stock-music download by default)."""
from .base import BaseProvider, ProviderError
class BaseMusicProvider(BaseProvider):
    kind="music"
    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        raise NotImplementedError
class MockMusicProvider(BaseMusicProvider):
    name="mock-music"
    async def get_track(self, mood: str = "calm", duration_seconds: int = 60) -> str:
        return f"mock://music/{mood}-{duration_seconds}s.mp3"
def get_music_provider(name: str = "mock", api_key: str = "") -> BaseMusicProvider:
    if name.lower() != "mock": raise ProviderError(f"Music provider {name} not wired; use mock.")
    return MockMusicProvider(api_key=api_key)
