from app.memory.store import MemoryStore
from app.models import TaskRecord


def make_task():
    return TaskRecord(
        goal="Prepare a storyboard",
        engine="video-studio",
        status="queued",
    )


def test_enqueue_claim_and_finish_job():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)

    claimed = store.claim_next()
    assert claimed is not None
    assert claimed.id == task.id
    assert claimed.status == "running"

    claimed.status = "completed"
    store.finish_job(claimed)
    assert store.get(task.id).status == "completed"
    assert store.queue_stats() == {"completed": 1}


def test_interrupted_jobs_are_requeued():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()

    assert store.recover_interrupted() == 1
    assert store.get(task.id).status == "queued"
    assert store.queue_stats() == {"queued": 1}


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
