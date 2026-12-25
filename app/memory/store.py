import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from app.models import TaskRecord


class MemoryStore:
    def __init__(self, path: str):
        self.path = path
        self._is_memory = path == ":memory:"
        self._db_path = (
            f"file:studio-memory-{uuid4().hex}?mode=memory&cache=shared"
            if self._is_memory else path
        )
        if not self._is_memory:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._anchor = self._connect() if self._is_memory else None
        with self.connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS job_queue (
                    task_id TEXT PRIMARY KEY REFERENCES tasks(id),
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_job_queue_status_created "
                "ON job_queue(status, created_at)"
            )
            db.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute(
                "INSERT OR IGNORE INTO schema_migrations(version) VALUES (1)"
            )

    def _connect(self):
        db = sqlite3.connect(self._db_path, uri=self._is_memory, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        if not self._is_memory:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute("PRAGMA foreign_keys = ON")
        return db

    @contextmanager
    def connection(self):
        db = self._connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def save(self, task: TaskRecord):
        with self.connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO tasks VALUES (?, ?, ?)",
                (task.id, task.model_dump_json(), task.created_at.isoformat()),
            )

    def enqueue(self, task: TaskRecord):
        with self.connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO tasks VALUES (?, ?, ?)",
                (task.id, task.model_dump_json(), task.created_at.isoformat()),
            )
            db.execute(
                "INSERT INTO job_queue(task_id,status,attempts,created_at,updated_at) "
                "VALUES (?, 'queued', 0, ?, ?) "
                "ON CONFLICT(task_id) DO UPDATE SET status='queued', updated_at=excluded.updated_at",
                (task.id, task.created_at.isoformat(), task.created_at.isoformat()),
            )

    def claim_next(self):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT task_id FROM job_queue WHERE status='queued' "
                "ORDER BY created_at LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            task_row = db.execute(
                "SELECT payload FROM tasks WHERE id=?", (row["task_id"],)
            ).fetchone()
            if task_row is None:
                db.execute(
                    "UPDATE job_queue SET status='failed', updated_at=CURRENT_TIMESTAMP "
                    "WHERE task_id=?", (row["task_id"],)
                )
                return None
            task = TaskRecord.model_validate_json(task_row["payload"])
            task.status = "running"
            task.trace.append({
                "from": "job_worker", "to": task.engine, "event": "job_claimed"
            })
            db.execute(
                "UPDATE tasks SET payload=? WHERE id=?",
                (task.model_dump_json(), task.id),
            )
            db.execute(
                "UPDATE job_queue SET status='running', attempts=attempts+1, "
                "updated_at=CURRENT_TIMESTAMP WHERE task_id=? AND status='queued'",
                (task.id,),
            )
            return task

    def finish_job(self, task: TaskRecord):
        with self.connection() as db:
            db.execute(
                "UPDATE tasks SET payload=? WHERE id=?",
                (task.model_dump_json(), task.id),
            )
            db.execute(
                "UPDATE job_queue SET status=?, updated_at=CURRENT_TIMESTAMP WHERE task_id=?",
                (task.status, task.id),
            )

    def recover_interrupted(self, stale_after_seconds: int = 300):
        if not 60 <= stale_after_seconds <= 86400:
            raise ValueError("stale_after_seconds must be between 60 and 86400")
        # Only reclaim stale leases; never reset a healthy worker's active jobs.
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT task_id FROM job_queue WHERE status='running' "
                "AND updated_at <= datetime('now', ?)",
                (f"-{stale_after_seconds} seconds",),
            ).fetchall()
            for row in rows:
                task_row = db.execute(
                    "SELECT payload FROM tasks WHERE id=?", (row["task_id"],)
                ).fetchone()
                if task_row is None:
                    db.execute(
                        "UPDATE job_queue SET status='failed' WHERE task_id=?",
                        (row["task_id"],),
                    )
                    continue
                task = TaskRecord.model_validate_json(task_row["payload"])
                task.status = "queued"
                task.trace.append({
                    "from": "job_recovery", "to": "job_queue",
                    "event": "stale_job_requeued",
                })
                db.execute(
                    "UPDATE tasks SET payload=? WHERE id=?",
                    (task.model_dump_json(), task.id),
                )
                db.execute(
                    "UPDATE job_queue SET status='queued', updated_at=CURRENT_TIMESTAMP "
                    "WHERE task_id=?", (task.id,)
                )
            return len(rows)

    def queue_stats(self):
        with self.connection() as db:
            rows = db.execute(
                "SELECT status, COUNT(*) AS count FROM job_queue GROUP BY status"
            ).fetchall()
        return {row["status"]: row["count"] for row in rows}

    def get(self, task_id: str):
        with self.connection() as db:
            row = db.execute(
                "SELECT payload FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
        return TaskRecord.model_validate_json(row["payload"]) if row else None

    def recent(self, limit=20):
        with self.connection() as db:
            rows = db.execute(
                "SELECT payload FROM tasks ORDER BY created_at DESC LIMIT ?",
                (max(1, min(limit, 100)),),
            ).fetchall()
        return [TaskRecord.model_validate_json(row["payload"]) for row in rows]
