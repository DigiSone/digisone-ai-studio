from dataclasses import dataclass
import os

@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "DigiSone AI Studio")
    app_env: str = os.getenv("APP_ENV", "development")
    api_key: str = os.getenv("API_KEY", "")
    database_path: str = os.getenv("DATABASE_PATH", "./data/digisone.db")
    llm_provider: str = os.getenv("LLM_PROVIDER", "local")
    provider_base_url: str = os.getenv("OPENAI_COMPATIBLE_BASE_URL", "")
    provider_api_key: str = os.getenv("OPENAI_COMPATIBLE_API_KEY", "")
    provider_model: str = os.getenv("OPENAI_COMPATIBLE_MODEL", "")
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))

settings = Settings()
