import sqlite3
from pathlib import Path
from app.models import TaskRecord

class MemoryStore:
    def __init__(self, path: str):
        self.path = path
        if path != ":memory:": Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL)")
    def connect(self):
        db=sqlite3.connect(self.path); db.row_factory=sqlite3.Row; return db
    def save(self, task: TaskRecord):
        with self.connect() as db: db.execute("INSERT OR REPLACE INTO tasks VALUES (?, ?, ?)",(task.id,task.model_dump_json(),task.created_at.isoformat()))
    def get(self, task_id: str):
        with self.connect() as db: row=db.execute("SELECT payload FROM tasks WHERE id=?",(task_id,)).fetchone()
        return TaskRecord.model_validate_json(row["payload"]) if row else None
    def recent(self, limit=20):
        with self.connect() as db: rows=db.execute("SELECT payload FROM tasks ORDER BY created_at DESC LIMIT ?",(max(1,min(limit,100)),)).fetchall()
        return [TaskRecord.model_validate_json(r["payload"]) for r in rows]
