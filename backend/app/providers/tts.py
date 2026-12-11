"""TTS adapters: OpenAI TTS, Edge TTS + Mock."""
import os
from .base import BaseProvider, ProviderError

class BaseTTSProvider(BaseProvider):
    kind="tts"
    async def synthesize(self, text: str, voice: str = "alloy", language: str = "en", out_path: str = "") -> str:
        raise NotImplementedError

class MockTTSProvider(BaseTTSProvider):
    name="mock-tts"
    async def synthesize(self, text: str, voice: str = "alloy", language: str = "en", out_path: str = "") -> str:
        # Mock writes a tiny placeholder file so the pipeline (render/upload) can run end-to-end in tests.
        path = out_path or "/tmp/mock_voiceover.mp3"
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f: f.write(b"ID3" + text[:100].encode())
        return path

class OpenAITTSProvider(BaseTTSProvider):
    name="openai-tts"
    async def synthesize(self, text: str, voice: str = "alloy", language: str = "en", out_path: str = "") -> str:
        self.require_key()
        try:
            from openai import AsyncOpenAI
        except ImportError as e: raise ProviderError("openai package not installed") from e
        client = AsyncOpenAI(api_key=self.api_key)
        path = out_path or "/tmp/voiceover.mp3"
        resp = await client.audio.speech.create(model=self.model or "tts-1", voice=voice, input=text)
        await resp.astream_to_file(path)
        return path

class EdgeTTSProvider(BaseTTSProvider):
    name="edge-tts"
    async def synthesize(self, text: str, voice: str = "en-US-AriaNeural", language: str = "en", out_path: str = "") -> str:
        try:
            import edge_tts
        except ImportError as e: raise ProviderError("edge-tts package not installed") from e
        path = out_path or "/tmp/voiceover.mp3"
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(path)
        return path

def get_tts_provider(name: str, api_key: str = "") -> BaseTTSProvider:
    return {"openai": OpenAITTSProvider, "edge": EdgeTTSProvider, "mock": MockTTSProvider}.get(name.lower(), MockTTSProvider)(api_key=api_key)
