import asyncio
import pytest
from app.agents.runtime import AgentRuntime
from app.memory.store import MemoryStore
from app.providers.router import ProviderUnavailable


def test_provider_failure_is_persisted_as_failed_task(monkeypatch):
    async def fail(_prompt):
        raise ProviderUnavailable("provider unavailable")

    runtime = AgentRuntime(MemoryStore(":memory:"))
    monkeypatch.setattr(runtime.providers, "generate", fail)

    with pytest.raises(ProviderUnavailable):
        asyncio.run(runtime.run("Build a small app", "app-forge"))

    saved = runtime.memory.recent(1)[0]
    assert saved.status == "failed"
    assert saved.trace[-1]["event"] == "execution_failed"
    assert "provider unavailable" not in str(saved.result)


def test_unexpected_programming_error_is_persisted_and_not_relabelled(monkeypatch):
    async def fail(_prompt):
        raise TypeError("programming defect")

    runtime = AgentRuntime(MemoryStore(":memory:"))
    monkeypatch.setattr(runtime.providers, "generate", fail)

    with pytest.raises(TypeError, match="programming defect"):
        asyncio.run(runtime.run("Build a small app", "app-forge"))

    saved = runtime.memory.recent(1)[0]
    assert saved.status == "failed"
    assert saved.trace[-1]["event"] == "execution_failed"
    assert "programming defect" not in str(saved.result)
