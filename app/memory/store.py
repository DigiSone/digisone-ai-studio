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
                    updated_at TEXT NOT NULL,
                    lease_token TEXT
                )
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(job_queue)")}
            if "lease_token" not in columns:
                db.execute("ALTER TABLE job_queue ADD COLUMN lease_token TEXT")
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
            for version in (1, 2, 3):
                db.execute("INSERT OR IGNORE INTO schema_migrations(version) VALUES (?)", (version,))

    def _connect(self):
        db = sqlite3.connect(self._db_path, uri=self._is_memory, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout = 15000")
        db.execute("PRAGMA foreign_keys = ON")
        if not self._is_memory:
            db.execute("PRAGMA journal_mode = WAL")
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

    @staticmethod
    def _upsert_task(db, task: TaskRecord):
        db.execute(
            "INSERT INTO tasks(id,payload,created_at) VALUES (?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload, created_at=excluded.created_at",
            (task.id, task.model_dump_json(), task.created_at.isoformat()),
        )

    def save(self, task: TaskRecord):
        with self.connection() as db:
            self._upsert_task(db, task)

    def enqueue(self, task: TaskRecord):
        with self.connection() as db:
            self._upsert_task(db, task)
            db.execute(
                "INSERT INTO job_queue(task_id,status,attempts,created_at,updated_at,lease_token) "
                "VALUES (?, 'queued', 0, ?, ?, NULL) "
                "ON CONFLICT(task_id) DO UPDATE SET status='queued', updated_at=excluded.updated_at, lease_token=NULL",
                (task.id, task.created_at.isoformat(), task.created_at.isoformat()),
            )

    def claim_next(self):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT task_id FROM job_queue WHERE status='queued' ORDER BY created_at LIMIT 1"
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
            token = uuid4().hex
            task.status = "running"
            task.trace.append({"from": "job_worker", "to": task.engine, "event": "job_claimed"})
            self._upsert_task(db, task)
            db.execute(
                "UPDATE job_queue SET status='running', attempts=attempts+1, "
                "updated_at=CURRENT_TIMESTAMP, lease_token=? "
                "WHERE task_id=? AND status='queued'",
                (token, task.id),
            )
            return task

    def get_lease_token(self, task_id: str) -> str | None:
        with self.connection() as db:
            row = db.execute(
                "SELECT lease_token FROM job_queue WHERE task_id=? AND status='running'",
                (task_id,),
            ).fetchone()
        return row["lease_token"] if row else None

    def heartbeat(self, task_id: str, lease_token: str) -> bool:
        with self.connection() as db:
            cursor = db.execute(
                "UPDATE job_queue SET updated_at=CURRENT_TIMESTAMP "
                "WHERE task_id=? AND status='running' AND lease_token=?",
                (task_id, lease_token),
            )
            return cursor.rowcount == 1

    def finish_job(self, task: TaskRecord, lease_token: str | None) -> bool:
        if not lease_token:
            return False
        with self.connection() as db:
            cursor = db.execute(
                "UPDATE job_queue SET status=?, updated_at=CURRENT_TIMESTAMP, lease_token=NULL "
                "WHERE task_id=? AND status='running' AND lease_token=?",
                (task.status, task.id, lease_token),
            )
            if cursor.rowcount != 1:
                return False
            self._upsert_task(db, task)
            return True

    def recover_interrupted(self, stale_after_seconds: int = 300, max_attempts: int = 3):
        if not 60 <= stale_after_seconds <= 86400:
            raise ValueError("stale_after_seconds must be between 60 and 86400")
        if not 1 <= max_attempts <= 20:
            raise ValueError("max_attempts must be between 1 and 20")
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT task_id, attempts FROM job_queue WHERE status='running' "
                "AND updated_at <= datetime('now', ?)",
                (f"-{stale_after_seconds} seconds",),
            ).fetchall()
            for row in rows:
                task_row = db.execute(
                    "SELECT payload FROM tasks WHERE id=?", (row["task_id"],)
                ).fetchone()
                if task_row is None:
                    db.execute(
                        "UPDATE job_queue SET status='failed', lease_token=NULL WHERE task_id=?",
                        (row["task_id"],),
                    )
                    continue
                task = TaskRecord.model_validate_json(task_row["payload"])
                if row["attempts"] >= max_attempts:
                    task.status = "failed"
                    task.result = {"error": "Job exceeded the maximum number of interrupted execution attempts."}
                    task.trace.append({
                        "from": "job_recovery", "to": "task_store",
                        "event": "interrupted_attempt_limit_reached",
                    })
                    status = "failed"
                else:
                    task.status = "queued"
                    task.trace.append({
                        "from": "job_recovery", "to": "job_queue",
                        "event": "stale_job_requeued",
                    })
                    status = "queued"
                self._upsert_task(db, task)
                db.execute(
                    "UPDATE job_queue SET status=?, updated_at=CURRENT_TIMESTAMP, "
                    "lease_token=NULL WHERE task_id=?",
                    (status, task.id),
                )
            return len(rows)

    def cancel_queued(self, task_id: str):
        """Cancel a task only while it is still queued; running work is not killed unsafely."""
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status FROM job_queue WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                return "not_found"
            if row["status"] != "queued":
                return "conflict"
            task_row = db.execute(
                "SELECT payload FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
            if task_row is None:
                return "not_found"
            task = TaskRecord.model_validate_json(task_row["payload"])
            task.status = "cancelled"
            task.trace.append({
                "from": "user", "to": "job_queue", "event": "queued_job_cancelled"
            })
            self._upsert_task(db, task)
            db.execute(
                "UPDATE job_queue SET status='cancelled', updated_at=CURRENT_TIMESTAMP, "
                "lease_token=NULL WHERE task_id=? AND status='queued'",
                (task_id,),
            )
            return "cancelled"

    def retry_failed(self, task_id: str):
        """Requeue a failed task with a fresh bounded-attempt budget."""
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status FROM job_queue WHERE task_id=?", (task_id,)
            ).fetchone()
            if row is None:
                return "not_found"
            if row["status"] != "failed":
                return "conflict"
            task_row = db.execute(
                "SELECT payload FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
            if task_row is None:
                return "not_found"
            task = TaskRecord.model_validate_json(task_row["payload"])
            task.status = "queued"
            task.result = {"execution_mode": "manual-retry"}
            task.trace.append({
                "from": "user", "to": "job_queue", "event": "failed_job_requeued"
            })
            self._upsert_task(db, task)
            db.execute(
                "UPDATE job_queue SET status='queued', attempts=0, "
                "updated_at=CURRENT_TIMESTAMP, lease_token=NULL "
                "WHERE task_id=? AND status='failed'",
                (task_id,),
            )
            return "queued"

    def queue_stats(self):
        with self.connection() as db:
            rows = db.execute(
                "SELECT status, COUNT(*) AS count FROM job_queue GROUP BY status"
            ).fetchall()
        return {row["status"]: row["count"] for row in rows}

    def get(self, task_id: str):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM tasks WHERE id=?", (task_id,)).fetchone()
        return TaskRecord.model_validate_json(row["payload"]) if row else None

    def recent(self, limit=20):
        with self.connection() as db:
            rows = db.execute(
                "SELECT payload FROM tasks ORDER BY created_at DESC LIMIT ?",
                (max(1, min(limit, 100)),),
            ).fetchall()
        return [TaskRecord.model_validate_json(row["payload"]) for row in rows]
