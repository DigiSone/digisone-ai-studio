from dataclasses import dataclass
import os
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "DigiSone AI Studio")
    app_env: str = os.getenv("APP_ENV", "development").lower()
    api_key: str = os.getenv("API_KEY", "")
    database_path: str = os.getenv("DATABASE_PATH", "./data/digisone.db")
    llm_provider: str = os.getenv("LLM_PROVIDER", "local").lower()
    provider_base_url: str = os.getenv("OPENAI_COMPATIBLE_BASE_URL", "")
    provider_api_key: str = os.getenv("OPENAI_COMPATIBLE_API_KEY", "")
    provider_model: str = os.getenv("OPENAI_COMPATIBLE_MODEL", "")
    request_timeout_seconds: float = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))

    def validate(self) -> None:
        if self.app_env not in {"development", "test", "staging", "production"}:
            raise ValueError("APP_ENV must be development, test, staging, or production")
        if self.app_env in {"staging", "production"} and len(self.api_key) < 32:
            raise ValueError("A minimum 32-character API_KEY is required outside development")
        if not 0.5 <= self.request_timeout_seconds <= 180:
            raise ValueError("REQUEST_TIMEOUT_SECONDS must be between 0.5 and 180")
        if self.llm_provider not in {"local", "openai-compatible"}:
            raise ValueError("Unsupported LLM_PROVIDER")
        if self.llm_provider == "openai-compatible":
            self.validate_openai_compatible()

    def validate_openai_compatible(self) -> None:
        if not all((self.provider_base_url, self.provider_api_key, self.provider_model)):
            raise ValueError("OpenAI-compatible provider requires base URL, API key, and model")
        parsed = urlparse(self.provider_base_url)
        local_http = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and local_http):
            raise ValueError("Provider URL must use HTTPS (HTTP is allowed only for localhost)")
        if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Provider URL contains unsupported URL components")


settings = Settings()
