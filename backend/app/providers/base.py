"""Provider base: errors, retry with exponential backoff, fallback chain."""
import asyncio, functools, random, time
from typing import Any, Callable
class ProviderError(Exception): pass
class ProviderNotConfigured(ProviderError):
    def __init__(self, provider: str):
        super().__init__(f"Provider {provider} is not configured: no API key set. Set the key in Settings > Providers.")
        self.provider = provider
class ProviderRateLimited(ProviderError): pass

def retry_with_backoff(max_attempts: int = 3, base_delay: float = 1.0):
    def deco(fn):
        @functools.wraps(fn)
        def sync_wrapper(*a, **kw):
            last=None
            for i in range(max_attempts):
                try: return fn(*a, **kw)
                except ProviderRateLimited as e:
                    last=e; time.sleep(base_delay*(2**i)+random.random()*0.3)
            raise last
        @functools.wraps(fn)
        async def async_wrapper(*a, **kw):
            last=None
            for i in range(max_attempts):
                try: return await fn(*a, **kw)
                except ProviderRateLimited as e:
                    last=e; await asyncio.sleep(base_delay*(2**i)+random.random()*0.3)
            raise last
        return async_wrapper if asyncio.iscoroutinefunction(fn) else sync_wrapper
    return deco

class BaseProvider:
    name: str = "base"; kind: str = "base"
    def __init__(self, api_key: str = "", model: str = ""):
        self.api_key = api_key; self.model = model
    def require_key(self):
        if not self.api_key: raise ProviderNotConfigured(self.name)
    def estimate_cost_usd(self, units: float, unit_price: float) -> float:
        return round(units * unit_price, 6)

# Per-model price table (USD). Update when providers change pricing.
PRICE_TABLE: dict[str, float] = {
    "gpt-4o:1k_tokens": 0.005, "gpt-4o-mini:1k_tokens": 0.00015, "claude-3-5-sonnet:1k_tokens": 0.003,
    "gemini-1.5-pro:1k_tokens": 0.0035, "tts-1:1k_chars": 0.015, "dall-e-3:image": 0.04,
    "stability-sdxl:image": 0.02, "runway-gen3:second": 0.05,
}
def price_for(model: str, unit: str) -> float:
    return PRICE_TABLE.get(f"{model}:{unit}", 0.0)

async def run_fallback_chain(providers: list, coro_fn: Callable, *args: Any):
    """Try each provider in order; raise the last error only if all fail."""
    last: Exception | None = None
    for p in providers:
        try: return await coro_fn(p, *args)
        except ProviderNotConfigured as e: last = e; continue
        except Exception as e: last = e; continue
    raise last or ProviderError("All providers failed")
