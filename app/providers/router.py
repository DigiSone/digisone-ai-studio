import httpx

from app.config import settings
from app.providers.local import LocalProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


class ProviderUnavailable(RuntimeError):
    pass


class ProviderRouter:
    """Ordered provider failover without hiding programming errors."""

    def candidates(self):
        names = (settings.llm_provider, settings.llm_fallback_provider)
        choices = []
        seen = set()
        for name in names:
            if not name or name in seen:
                continue
            seen.add(name)
            if name == "local":
                choices.append((name, LocalProvider))
            elif name == "openai-compatible":
                choices.append((name, OpenAICompatibleProvider))
            else:
                raise ProviderUnavailable("Unsupported provider is configured")
        return choices

    async def generate(self, prompt: str):
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string")

        failures = []
        for name, factory in self.candidates():
            try:
                provider = factory()
                response = await provider.generate(prompt)
                if not isinstance(response, str) or not response.strip():
                    raise RuntimeError("Provider returned an empty response")
                return provider.name, provider.model, response.strip()
            except (httpx.HTTPError, RuntimeError):
                # Provider/network failures may trigger fallback. Do not hide
                # TypeError, AttributeError, cancellation, or other code defects.
                failures.append(name)

        if not failures:
            raise ProviderUnavailable("No LLM provider is configured")
        raise ProviderUnavailable(
            "All configured providers failed: " + ", ".join(failures)
        )
