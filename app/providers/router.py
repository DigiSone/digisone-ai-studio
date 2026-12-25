from app.config import settings
from app.providers.local import LocalProvider
from app.providers.openai_compatible import OpenAICompatibleProvider

class ProviderRouter:
    def get_provider(self):
        name=settings.llm_provider.lower()
        if name=="local": return LocalProvider()
        if name=="openai-compatible": return OpenAICompatibleProvider()
        raise ValueError(f"Unsupported LLM_PROVIDER: {name}")
