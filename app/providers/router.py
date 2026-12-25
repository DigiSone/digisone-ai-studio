from app.config import settings
from app.providers.local import LocalProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


class ProviderUnavailable(RuntimeError):
    pass


class ProviderRouter:
    def candidates(self):
        names = [settings.llm_provider, settings.llm_fallback_provider]
        choices = []
        for name in names:
            if not name:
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
                # Do not leak credentials, endpoint details, or provider exception text.
                failures.append(name)
        raise ProviderUnavailable("All configured providers failed: " + ", ".join(failures))
