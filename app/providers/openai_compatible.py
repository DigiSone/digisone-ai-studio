import httpx
from app.config import settings


class OpenAICompatibleProvider:
    name = "openai-compatible"
    max_response_bytes = 1_048_576
    max_output_characters = 100_000

    def __init__(self):
        settings.validate_openai_compatible()
        self.model = settings.provider_model

    async def generate(self, prompt: str) -> str:
        base = settings.provider_base_url.rstrip("/")
        endpoint = base if base.endswith("/chat/completions") else base + "/chat/completions"
        timeout = httpx.Timeout(
            connect=min(10.0, settings.request_timeout_seconds),
            read=settings.request_timeout_seconds,
            write=min(20.0, settings.request_timeout_seconds),
            pool=5.0,
        )
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                async with client.stream(
                    "POST",
                    endpoint,
                    headers={"Authorization": f"Bearer {settings.provider_api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.2,
                    },
                ) as response:
                    response.raise_for_status()
                    chunks = []
                    total = 0
                    async for chunk in response.aiter_bytes():
                        total += len(chunk)
                        if total > self.max_response_bytes:
                            raise RuntimeError("Provider response exceeded size limit")
                        chunks.append(chunk)
            import json
            data = json.loads(b"".join(chunks))
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError("Provider request failed or returned invalid JSON") from None
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError("Provider returned an invalid response") from None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Provider returned an empty response")
        content = content.strip()
        if len(content) > self.max_output_characters:
            raise RuntimeError("Provider output exceeded character limit")
        return content
