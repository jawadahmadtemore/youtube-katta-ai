"""Providers, fully mocked: LLM / TTS / image, fallback, not-configured.

Real backend contract:
- backend.app.providers.base: ProviderNotConfigured(provider),
  ProviderError, run_fallback_chain(providers, coro_fn, *args).
- backend.app.providers.llm: get_llm_provider(name, api_key, model),
  MockLLMProvider.complete(prompt, system) -> LLMResult(text, model);
  OpenAIProvider.complete() raises ProviderNotConfigured with no key.
- backend.app.providers.tts: get_tts_provider(name) — "mock" writes a
  placeholder mp3; OpenAI TTS with no key raises ProviderNotConfigured.
- backend.app.providers.image: get_image_provider(name) — "mock" writes
  a 1x1 PNG; OpenAI image with no key raises ProviderNotConfigured.
No real API key or network is touched anywhere here.
"""
import asyncio

import pytest

from backend.app.providers import base as provider_base
from backend.app.providers import image as image_providers
from backend.app.providers import llm as llm_providers
from backend.app.providers import tts as tts_providers


def test_mock_llm_complete_returns_text():
    mock = llm_providers.get_llm_provider("mock")
    result = asyncio.run(mock.complete("Write a hook about saving money"))
    assert "[Mock LLM]" in result.text
    assert result.model == "mock-llm"


def test_llm_without_key_raises_not_configured():
    provider = llm_providers.get_llm_provider("openai", api_key="")
    with pytest.raises(provider_base.ProviderNotConfigured):
        asyncio.run(provider.complete("hello"))


def test_unknown_llm_provider_rejected():
    with pytest.raises(provider_base.ProviderError):
        llm_providers.get_llm_provider("not-a-provider")


def test_fallback_chain_skips_unconfigured_and_uses_next():
    async def main():
        providers = [
            llm_providers.get_llm_provider("openai", api_key=""),
            llm_providers.get_llm_provider("mock"),
        ]
        return await provider_base.run_fallback_chain(
            providers, lambda p, prompt: p.complete(prompt), "hello")
    result = asyncio.run(main())
    assert "[Mock LLM]" in result.text


def test_fallback_chain_all_fail_raises_last_error():
    async def main():
        providers = [llm_providers.get_llm_provider("openai", api_key="")]
        return await provider_base.run_fallback_chain(
            providers, lambda p, prompt: p.complete(prompt), "hello")
    with pytest.raises(provider_base.ProviderNotConfigured):
        asyncio.run(main())


def test_mock_tts_writes_file(tmp_path):
    provider = tts_providers.get_tts_provider("mock")
    out = str(tmp_path / "voice.mp3")
    path = asyncio.run(provider.synthesize("Hello world", out_path=out))
    assert path == out
    assert open(out, "rb").read()[:3] == b"ID3"


def test_openai_tts_without_key_raises_not_configured(tmp_path):
    provider = tts_providers.get_tts_provider("openai", api_key="")
    with pytest.raises(provider_base.ProviderNotConfigured):
        asyncio.run(provider.synthesize("Hello",
                                        out_path=str(tmp_path / "v.mp3")))


def test_mock_image_writes_png(tmp_path):
    provider = image_providers.get_image_provider("mock")
    out = str(tmp_path / "scene.png")
    path = asyncio.run(provider.generate("a sunset", out_path=out))
    assert path == out
    assert open(out, "rb").read()[:8] == b"\x89PNG\r\n\x1a\n"


def test_openai_image_without_key_raises_not_configured(tmp_path):
    provider = image_providers.get_image_provider("openai", api_key="")
    with pytest.raises(provider_base.ProviderNotConfigured):
        asyncio.run(provider.generate("a sunset",
                                      out_path=str(tmp_path / "i.png")))
