import asyncio
import pytest

from app.agents.specialists import SPECIALIST_BRIEFS, build_specialist_prompt
from app.agents.runtime import AgentRuntime
from app.memory.store import MemoryStore


@pytest.mark.parametrize("engine", list(SPECIALIST_BRIEFS))
def test_each_engine_has_a_specialist_prompt(engine):
    prompt = build_specialist_prompt(engine, "Make a useful deliverable")
    assert "USER GOAL" in prompt and "Make a useful deliverable" in prompt


def test_local_provider_does_not_claim_specialist_execution():
    async def run():
        return await AgentRuntime(MemoryStore(":memory:")).run("Build an app", "app-forge")
    task = asyncio.run(run())
    assert task.status == "planned"
    assert task.result["execution_mode"] == "development-stub"
