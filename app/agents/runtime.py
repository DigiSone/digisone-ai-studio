from app.agents.planner import plan_task
from app.agents.specialists import build_specialist_prompt
from app.memory.store import MemoryStore
from app.models import TaskRecord
from app.providers.router import ProviderRouter, ProviderUnavailable

class AgentRuntime:
    def __init__(self, memory: MemoryStore):
        self.memory = memory
        self.providers = ProviderRouter()

    async def run(self, goal: str, engine: str | None = None) -> TaskRecord:
        selected, plan = plan_task(goal, engine)
        trace = [{"from": "orchestrator", "to": selected, "event": "specialist_routed"}]
        task = TaskRecord(goal=goal, engine=selected, status="running", plan=plan, trace=trace,
                          result={"execution_mode": "specialist-agent"})
        self.memory.save(task)
        try:
            provider, model, output = await self.providers.generate(build_specialist_prompt(selected, goal))
            if provider == "local":
                task.status = "planned"
                task.result = {"execution_mode": "development-stub", "message": "Task is planned. Configure a remote LLM provider to run the specialist agent.", "provider": provider, "model": model}
                task.trace.append({"from": selected, "to": "task_store", "event": "awaiting_remote_provider"})
            else:
                task.status = "completed"
                task.result = {"execution_mode": "llm-specialist", "provider": provider, "model": model, "output": output}
                task.trace.append({"from": selected, "to": "task_store", "event": "specialist_output_persisted"})
        except ProviderUnavailable:
            task.status = "failed"
            task.result = {"error": "No configured LLM provider completed the request."}
            task.trace.append({"from": selected, "to": "task_store", "event": "execution_failed"})
            self.memory.save(task)
            raise
        self.memory.save(task)
        return task
