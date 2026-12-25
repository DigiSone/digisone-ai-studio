import httpx
from app.config import settings

class OpenAICompatibleProvider:
    name="openai-compatible"
    def __init__(self):
        if not all((settings.provider_base_url,settings.provider_api_key,settings.provider_model)):
            raise RuntimeError("OpenAI-compatible provider requires base URL, API key, and model")
        self.model=settings.provider_model
    async def generate(self,prompt: str):
        url=settings.provider_base_url.rstrip("/")+"/chat/completions"
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response=await client.post(url,headers={"Authorization":f"Bearer {settings.provider_api_key}"},json={"model":self.model,"messages":[{"role":"user","content":prompt}],"temperature":0.2})
            response.raise_for_status(); data=response.json()
        try: return data["choices"][0]["message"]["content"]
        except (KeyError,IndexError,TypeError) as exc: raise RuntimeError("Unexpected provider response") from exc
