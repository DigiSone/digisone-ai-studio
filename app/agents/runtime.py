from app.agents.planner import plan_task
from app.agents.specialists import build_specialist_prompt
from app.memory.store import MemoryStore
from app.models import TaskRecord
from app.providers.router import ProviderRouter, ProviderUnavailable


class AgentRuntime:
    def __init__(self, memory: MemoryStore):
        self.memory = memory
        self.providers = ProviderRouter()

    def enqueue(self, goal: str, engine: str | None = None) -> TaskRecord:
        selected, plan = plan_task(goal, engine)
        task = TaskRecord(
            goal=goal,
            engine=selected,
            status="queued",
            plan=plan,
            trace=[{"from": "orchestrator", "to": selected, "event": "specialist_routed"}],
            result={"execution_mode": "durable-queued-job"},
        )
        self.memory.enqueue(task)
        return task

    async def execute(self, task: TaskRecord, lease_token: str | None = None) -> TaskRecord:
        try:
            provider, model, output = await self.providers.generate(
                build_specialist_prompt(task.engine, task.goal)
            )
            if provider == "local":
                task.status = "planned"
                task.result = {
                    "execution_mode": "development-stub",
                    "message": "Task is planned only. Configure a remote LLM provider for model inference.",
                    "provider": provider,
                    "model": model,
                }
                task.trace.append({
                    "from": task.engine, "to": "task_store",
                    "event": "awaiting_remote_provider",
                })
            else:
                task.status = "completed"
                task.result = {
                    "execution_mode": "llm-specialist",
                    "provider": provider,
                    "model": model,
                    "output": output,
                }
                task.trace.append({
                    "from": task.engine, "to": "task_store",
                    "event": "specialist_output_persisted",
                })
        except Exception:
            task.status = "failed"
            task.result = {
                "error": "Specialist execution failed; check server configuration and provider availability."
            }
            task.trace.append({
                "from": task.engine, "to": "task_store", "event": "execution_failed"
            })
            # Persist the terminal state, but preserve the original exception so
            # programming defects are not disguised as provider outages.
            self.memory.finish_job(task, lease_token)
            raise
        if not self.memory.finish_job(task, lease_token):
            raise ProviderUnavailable("Worker lease expired before task completion")
        return task

    async def run(self, goal: str, engine: str | None = None) -> TaskRecord:
        task = self.enqueue(goal, engine)
        claimed = self.memory.claim_next()
        if claimed is None or claimed.id != task.id:
            raise ProviderUnavailable("Unable to claim newly queued task")
        token = self.memory.get_lease_token(claimed.id)
        return await self.execute(claimed, token)
