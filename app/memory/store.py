import sqlite3
from contextlib import contextmanager
from pathlib import Path
from app.models import TaskRecord

class MemoryStore:
    def __init__(self, path: str):
        self.path = path
        self._is_memory = path == ":memory:"
        self._db_path = f"file:studio-memory-{id(self)}?mode=memory&cache=shared" if self._is_memory else path
        if not self._is_memory:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._anchor = self._connect() if self._is_memory else None
        with self.connection() as db:
            db.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL)")

    def _connect(self):
        db = sqlite3.connect(self._db_path, uri=self._is_memory)
        db.row_factory = sqlite3.Row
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
            db.execute("INSERT OR REPLACE INTO tasks VALUES (?, ?, ?)", (task.id, task.model_dump_json(), task.created_at.isoformat()))

    def get(self, task_id: str):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM tasks WHERE id=?", (task_id,)).fetchone()
        return TaskRecord.model_validate_json(row["payload"]) if row else None

    def recent(self, limit=20):
        with self.connection() as db:
            rows = db.execute("SELECT payload FROM tasks ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 100)),)).fetchall()
        return [TaskRecord.model_validate_json(row["payload"]) for row in rows]
