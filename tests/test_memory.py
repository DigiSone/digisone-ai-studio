from app.memory.store import MemoryStore
from app.models import TaskRecord

def test_task_round_trip():
    store=MemoryStore(":memory:"); task=TaskRecord(goal="Build app",engine="app-forge")
    store.save(task); loaded=store.get(task.id)
    assert loaded is not None and loaded.goal==task.goal

def test_recent_limit():
    store=MemoryStore(":memory:")
    for i in range(3): store.save(TaskRecord(goal=f"Task {i}",engine="app-forge"))
    assert len(store.recent(2))==2
