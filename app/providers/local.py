class LocalProvider:
    name="local"; model="local-deterministic"
    async def generate(self,prompt: str):
        return "Local development provider received your request. Configure an OpenAI-compatible provider for model inference.\n\nRequest: "+prompt
