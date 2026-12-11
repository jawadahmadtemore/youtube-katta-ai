"""LLM adapters: OpenAI, Anthropic, Gemini + Mock. Real adapters raise ProviderNotConfigured without a key."""
from .base import BaseProvider, ProviderNotConfigured, ProviderError, retry_with_backoff, price_for

class LLMResult:
    def __init__(self, text: str, model: str, tokens: int = 0):
        self.text=text; self.model=model; self.tokens=tokens
        self.cost_usd = round((tokens/1000)*price_for(model, "1k_tokens"), 6)

class BaseLLMProvider(BaseProvider):
    kind="llm"
    async def complete(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResult:
        raise NotImplementedError

class MockLLMProvider(BaseLLMProvider):
    name="mock"
    def __init__(self, model: str = "mock-llm"):
        super().__init__(api_key="mock", model=model)
    async def complete(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResult:
        text = (f"[Mock LLM] {system[:80]} \n\n{prompt[:400]} \n\n(Configure a real LLM provider in Settings to get real output.)")
        return LLMResult(text=text, model=self.model, tokens=len(prompt)//4)

class OpenAIProvider(BaseLLMProvider):
    name="openai"
    def __init__(self, api_key: str = "", model: str = "gpt-4o-mini"):
        super().__init__(api_key, model)
    @retry_with_backoff()
    async def complete(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResult:
        self.require_key()
        try:
            from openai import AsyncOpenAI
        except ImportError as e:
            raise ProviderError("openai package not installed") from e
        client = AsyncOpenAI(api_key=self.api_key)
        resp = await client.chat.completions.create(model=self.model, max_tokens=max_tokens,
            messages=[{"role":"system","content":system or "You are a helpful assistant."},{"role":"user","content":prompt}])
        text = resp.choices[0].message.content or ""
        tokens = resp.usage.total_tokens if resp.usage else len(prompt)//4
        return LLMResult(text=text, model=self.model, tokens=tokens)

class AnthropicProvider(BaseLLMProvider):
    name="anthropic"
    def __init__(self, api_key: str = "", model: str = "claude-3-5-sonnet-20240620"):
        super().__init__(api_key, model)
    async def complete(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResult:
        self.require_key()
        try:
            import anthropic
        except ImportError as e:
            raise ProviderError("anthropic package not installed") from e
        client = anthropic.AsyncAnthropic(api_key=self.api_key)
        resp = await client.messages.create(model=self.model, max_tokens=max_tokens, system=system or "",
            messages=[{"role":"user","content":prompt}])
        text = "".join(b.text for b in resp.content if hasattr(b, "text"))
        return LLMResult(text=text, model=self.model, tokens=resp.usage.input_tokens+resp.usage.output_tokens if resp.usage else 0)

class GeminiProvider(BaseLLMProvider):
    name="gemini"
    def __init__(self, api_key: str = "", model: str = "gemini-1.5-pro"):
        super().__init__(api_key, model)
    async def complete(self, prompt: str, system: str = "", max_tokens: int = 2000) -> LLMResult:
        self.require_key()
        try:
            import google.generativeai as genai
        except ImportError as e:
            raise ProviderError("google-generativeai package not installed") from e
        genai.configure(api_key=self.api_key)
        model_obj = genai.GenerativeModel(self.model, system_instruction=system or None)
        resp = await model_obj.generate_content_async(prompt)
        return LLMResult(text=resp.text or "", model=self.model, tokens=len(prompt)//4)

def get_llm_provider(name: str, api_key: str = "", model: str = "") -> BaseLLMProvider:
    mapping = {"openai": OpenAIProvider, "anthropic": AnthropicProvider, "gemini": GeminiProvider, "mock": MockLLMProvider}
    cls = mapping.get(name.lower())
    if not cls: raise ProviderError(f"Unknown LLM provider: {name}")
    return cls(api_key=api_key, model=model or "gpt-4o-mini") if name.lower()!="mock" else MockLLMProvider()
