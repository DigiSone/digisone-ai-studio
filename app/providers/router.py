import os
from app.config import settings
from app.providers.local import LocalProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


class ProviderUnavailable(RuntimeError):
    pass


class ProviderRouter:
    def candidates(self):
        primary = settings.llm_provider.lower()
        fallback = os.getenv("LLM_FALLBACK_PROVIDER", "").lower()
        choices = []
        for name in (primary, fallback):
            if not name or name in [item[0] for item in choices]:
                continue
            if name == "local":
                choices.append((name, LocalProvider))
            elif name == "openai-compatible":
                choices.append((name, OpenAICompatibleProvider))
            else:
                raise ProviderUnavailable("Unsupported provider is configured")
        return choices

    async def generate(self, prompt: str):
        failures = []
        for name, factory in self.candidates():
            try:
                provider = factory()
                response = await provider.generate(prompt)
                if not isinstance(response, str) or not response.strip():
                    raise RuntimeError("Empty provider response")
                return provider.name, provider.model, response.strip()
            except Exception:
                # Never expose provider exception text: it can contain secrets or URLs.
                failures.append(name)
        raise ProviderUnavailable(
            "All configured providers failed: " + ", ".join(failures)
        )
