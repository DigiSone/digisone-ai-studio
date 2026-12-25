import asyncio
from types import SimpleNamespace

import pytest

import app.providers.router as router_module
from app.providers.router import ProviderRouter, ProviderUnavailable


class WorkingProvider:
    name = "working"
    model = "unit-test"

    async def generate(self, prompt):
        return "  safe result  "


class UnavailableProvider:
    def __init__(self):
        raise RuntimeError("provider unavailable")


def configure(monkeypatch, primary="openai-compatible", fallback="local"):
    monkeypatch.setattr(
        router_module,
        "settings",
        SimpleNamespace(llm_provider=primary, llm_fallback_provider=fallback),
    )


def test_provider_router_trims_successful_response(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(router_module, "OpenAICompatibleProvider", WorkingProvider)
    provider, model, answer = asyncio.run(ProviderRouter().generate("hello"))
    assert (provider, model, answer) == ("working", "unit-test", "safe result")


def test_provider_router_falls_back_after_expected_failure(monkeypatch):
    configure(monkeypatch)
    monkeypatch.setattr(router_module, "OpenAICompatibleProvider", UnavailableProvider)
    monkeypatch.setattr(router_module, "LocalProvider", WorkingProvider)
    provider, model, answer = asyncio.run(ProviderRouter().generate("hello"))
    assert (provider, model, answer) == ("working", "unit-test", "safe result")


def test_provider_router_does_not_hide_programming_errors(monkeypatch):
    class BrokenProvider:
        def __init__(self):
            raise TypeError("implementation bug")

    configure(monkeypatch, fallback="")
    monkeypatch.setattr(router_module, "OpenAICompatibleProvider", BrokenProvider)
    with pytest.raises(TypeError, match="implementation bug"):
        asyncio.run(ProviderRouter().generate("hello"))


def test_provider_router_rejects_blank_prompt():
    with pytest.raises(ValueError, match="non-empty"):
        asyncio.run(ProviderRouter().generate("   "))


def test_provider_router_reports_empty_provider_configuration(monkeypatch):
    configure(monkeypatch, primary="", fallback="")
    with pytest.raises(ProviderUnavailable, match="No LLM provider"):
        asyncio.run(ProviderRouter().generate("hello"))


def test_provider_router_deduplicates_fallback(monkeypatch):
    configure(monkeypatch, primary="local", fallback="local")
    router = ProviderRouter()
    assert len(router.candidates()) == 1
