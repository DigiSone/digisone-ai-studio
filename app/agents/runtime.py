from app.agents.planner import plan_task
from app.memory.store import MemoryStore
from app.models import TaskRecord

class AgentRuntime:
    def __init__(self, memory: MemoryStore): self.memory=memory
    def run(self, goal: str, engine: str | None = None):
        selected, plan=plan_task(goal,engine)
        trace=[{"from":"orchestrator","to":selected,"event":"specialist_routed"}, {"from":selected,"to":"task_store","event":"plan_persisted"}]
        task=TaskRecord(goal=goal,engine=selected,plan=plan,trace=trace,result={"message":"Task planned and persisted. Specialist production execution is not implemented yet.","execution_mode":"planning-only"})
        self.memory.save(task)
        return task
