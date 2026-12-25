from app.memory.store import MemoryStore
from app.models import TaskRecord


def make_task():
    return TaskRecord(goal="Prepare a storyboard", engine="video-studio", status="queued")


def test_enqueue_claim_and_finish():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    claimed = store.claim_next()
    token = store.get_lease_token(task.id)
    assert claimed and token
    claimed.status = "completed"
    assert store.finish_job(claimed, token)
    assert store.get(task.id).status == "completed"
    assert store.queue_stats() == {"completed": 1}


def test_heartbeat_requires_current_lease_token():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()
    token = store.get_lease_token(task.id)
    assert token
    assert store.heartbeat(task.id, token)
    assert not store.heartbeat(task.id, "wrong-token")


def test_old_worker_cannot_finish_after_recovery_and_reclaim():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    old_claim = store.claim_next()
    old_token = store.get_lease_token(task.id)
    with store.connection() as db:
        db.execute("UPDATE job_queue SET updated_at=datetime('now', '-2 minutes') WHERE task_id=?", (task.id,))
    assert store.recover_interrupted(stale_after_seconds=60) == 1
    new_claim = store.claim_next()
    new_token = store.get_lease_token(task.id)
    assert new_claim and new_token and new_token != old_token
    old_claim.status = "completed"
    assert not store.finish_job(old_claim, old_token)
    assert store.get(task.id).status == "running"
    new_claim.status = "completed"
    assert store.finish_job(new_claim, new_token)


def test_recovery_does_not_interrupt_healthy_job():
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
        db.execute("UPDATE job_queue SET updated_at=datetime('now', '-2 minutes') WHERE task_id=?", (task.id,))
    assert store.recover_interrupted(stale_after_seconds=60) == 1
    assert store.get(task.id).status == "queued"
    assert store.get(task.id).trace[-1]["event"] == "stale_job_requeued"


def test_stale_job_fails_after_attempt_limit():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()
    with store.connection() as db:
        db.execute("UPDATE job_queue SET attempts=3, updated_at=datetime('now', '-2 minutes') WHERE task_id=?", (task.id,))
    assert store.recover_interrupted(stale_after_seconds=60, max_attempts=3) == 1
    assert store.get(task.id).status == "failed"
    assert store.queue_stats() == {"failed": 1}


def test_empty_queue_and_memory_store_isolation():
    first, second = MemoryStore(":memory:"), MemoryStore(":memory:")
    task = make_task()
    assert first.claim_next() is None
    first.enqueue(task)
    assert first.get(task.id)
    assert second.get(task.id) is None


def test_recovery_parameters_are_validated():
    import pytest
    store = MemoryStore(":memory:")
    with pytest.raises(ValueError):
        store.recover_interrupted(stale_after_seconds=1)
    with pytest.raises(ValueError):
        store.recover_interrupted(max_attempts=0)


def test_queued_task_can_be_cancelled_and_cannot_be_claimed():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    assert store.cancel_queued(task.id) == "cancelled"
    assert store.get(task.id).status == "cancelled"
    assert store.claim_next() is None
    assert store.queue_stats() == {"cancelled": 1}


def test_running_task_cannot_be_cancelled_by_queued_cancel_operation():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    store.claim_next()
    assert store.cancel_queued(task.id) == "conflict"
    assert store.get(task.id).status == "running"


def test_failed_task_can_be_retried_with_fresh_attempt_budget():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    claimed = store.claim_next()
    token = store.get_lease_token(task.id)
    claimed.status = "failed"
    assert store.finish_job(claimed, token)
    assert store.retry_failed(task.id) == "queued"
    assert store.get(task.id).status == "queued"
    assert store.queue_stats() == {"queued": 1}
    retried = store.claim_next()
    assert retried and retried.status == "running"
    with store.connection() as db:
        row = db.execute("SELECT attempts FROM job_queue WHERE task_id=?", (task.id,)).fetchone()
    assert row["attempts"] == 1


def test_non_failed_task_cannot_be_retried():
    store = MemoryStore(":memory:")
    task = make_task()
    store.enqueue(task)
    assert store.retry_failed(task.id) == "conflict"
