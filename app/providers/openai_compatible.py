import httpx
from app.config import settings


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(self):
        settings.validate_openai_compatible()
        self.model = settings.provider_model

    async def generate(self, prompt: str) -> str:
        base = settings.provider_base_url.rstrip("/")
        endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
                response = await client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {settings.provider_api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.2,
                    },
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            # Provider exceptions may contain private URLs, headers, or credentials.
            raise RuntimeError("Provider request failed") from None
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError("Provider returned an invalid response") from None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Provider returned an empty response")
        return content.strip()
