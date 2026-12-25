from dataclasses import replace
import pytest
from app.config import settings


def test_production_requires_strong_api_key():
    with pytest.raises(ValueError, match="API_KEY"):
        replace(settings, app_env="production", api_key="short").validate()


def test_timeout_must_be_bounded():
    with pytest.raises(ValueError, match="REQUEST_TIMEOUT_SECONDS"):
        replace(settings, request_timeout_seconds=500).validate()


def test_remote_provider_requires_https():
    candidate = replace(
        settings,
        llm_provider="openai-compatible",
        provider_base_url="http://api.example.com/v1",
        provider_api_key="test-secret",
        provider_model="test-model",
    )
    with pytest.raises(ValueError, match="HTTPS"):
        candidate.validate()


def test_localhost_http_provider_is_allowed():
    candidate = replace(
        settings,
        llm_provider="openai-compatible",
        provider_base_url="http://localhost:11434/v1",
        provider_api_key="test-secret",
        provider_model="test-model",
    )
    candidate.validate()
