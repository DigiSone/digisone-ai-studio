from app.memory.store import MemoryStore
from app.models import TaskRecord


def make_task():
    return TaskRecord(goal="Prepare a storyboard", engine="video-studio", status="queued")


def test_enqueue_claim_save_and_finish_preserves_foreign_key():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    claimed = store.claim_next()
    assert claimed is not None and claimed.status == "running"
    claimed.trace.append({"from": "test", "to": "store", "event": "progress"})
    store.save(claimed)
    claimed.status = "completed"
    store.finish_job(claimed)
    assert store.get(task.id).status == "completed"
    assert store.queue_stats() == {"completed": 1}


def test_heartbeat_refreshes_only_running_jobs():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    assert store.heartbeat(task.id) is False
    store.claim_next()
    assert store.heartbeat(task.id) is True


def test_recovery_does_not_interrupt_a_healthy_job():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()
    assert store.recover_interrupted(stale_after_seconds=60) == 0
    assert store.get(task.id).status == "running"


def test_stale_jobs_are_requeued():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()
    with store.connection() as db:
        db.execute(
            "UPDATE job_queue SET updated_at=datetime('now', '-2 minutes') WHERE task_id=?",
            (task.id,),
        )
    assert store.recover_interrupted(stale_after_seconds=60) == 1
    assert store.get(task.id).status == "queued"
    assert store.get(task.id).trace[-1]["event"] == "stale_job_requeued"


def test_empty_queue_returns_none():
    assert MemoryStore(":memory:").claim_next() is None


def test_in_memory_stores_are_isolated():
    first = MemoryStore(":memory:")
    second = MemoryStore(":memory:")
    task = make_task()
    first.enqueue(task)
    assert first.get(task.id) is not None
    assert second.get(task.id) is None
    assert second.queue_stats() == {}


def test_recovery_window_is_validated():
    import pytest
    store = MemoryStore(":memory:")
    with pytest.raises(ValueError):
        store.recover_interrupted(stale_after_seconds=1)
