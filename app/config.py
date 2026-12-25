from dataclasses import dataclass
import ipaddress
import os
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "DigiSone AI Studio")
    app_env: str = os.getenv("APP_ENV", "development").lower()
    api_key: str = os.getenv("API_KEY", "")
    database_path: str = os.getenv("DATABASE_PATH", "./data/digisone.db")
    llm_provider: str = os.getenv("LLM_PROVIDER", "local").lower()
    llm_fallback_provider: str = os.getenv("LLM_FALLBACK_PROVIDER", "").lower()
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
        allowed = {"local", "openai-compatible"}
        if self.llm_provider not in allowed:
            raise ValueError("Unsupported LLM_PROVIDER")
        if self.llm_fallback_provider and self.llm_fallback_provider not in allowed:
            raise ValueError("Unsupported LLM_FALLBACK_PROVIDER")
        if self.llm_fallback_provider == self.llm_provider:
            raise ValueError("LLM_FALLBACK_PROVIDER must differ from LLM_PROVIDER")
        if "openai-compatible" in {self.llm_provider, self.llm_fallback_provider}:
            self.validate_openai_compatible()

    def validate_openai_compatible(self) -> None:
        if not all((self.provider_base_url, self.provider_api_key, self.provider_model)):
            raise ValueError("OpenAI-compatible provider requires base URL, API key, and model")
        parsed = urlparse(self.provider_base_url)
        hostname = (parsed.hostname or "").lower()
        if not hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Provider URL contains unsupported URL components")
        if parsed.path and parsed.path != "/" and ".." in parsed.path.split("/"):
            raise ValueError("Provider URL path is invalid")
        try:
            port = parsed.port
        except ValueError:
            raise ValueError("Provider URL port is invalid") from None
        if port is not None and not 1 <= port <= 65535:
            raise ValueError("Provider URL port is invalid")
        local_http = hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (parsed.scheme == "http" and local_http and self.app_env in {"development", "test"}):
            raise ValueError("Provider URL must use HTTPS (HTTP is allowed only for local development)")
        if self.app_env in {"staging", "production"}:
            if hostname.endswith((".localhost", ".local", ".internal")) or hostname in {"localhost"}:
                raise ValueError("Private and local provider hosts are not allowed outside development")
            try:
                address = ipaddress.ip_address(hostname)
            except ValueError:
                address = None
            if address and (not address.is_global):
                raise ValueError("Private or non-public provider IP addresses are not allowed")


settings = Settings()
