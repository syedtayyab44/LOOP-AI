from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any


class TaskCancelled(RuntimeError):
    """Raised when a task has been cancelled."""


class TaskQueue:
    """SQLite-backed task journal with atomic claims, leases and durable cancellation."""

    def __init__(self, path: str | Path, *, lease_seconds: int = 300) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lease_seconds = max(10, int(lease_seconds))
        self._lock = threading.RLock()
        self._cancel: dict[str, threading.Event] = {}
        with self._connect() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                    status TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
                    lease_until REAL, result TEXT, error TEXT
                )"""
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS tasks_status_created ON tasks(status, created)"
            )

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=FULL")
        return db

    def enqueue(self, kind: str, payload: dict[str, Any]) -> str:
        if not isinstance(kind, str) or not kind.strip() or len(kind) > 80:
            raise ValueError("kind must contain 1-80 characters")
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        encoded = json.dumps(payload)
        task_id, now = str(uuid.uuid4()), time.time()
        with self._connect() as db:
            db.execute(
                "INSERT INTO tasks(id,kind,payload,status,created,updated) VALUES(?,?,?,?,?,?)",
                (task_id, kind, encoded, "queued", now, now),
            )
        with self._lock:
            self._cancel[task_id] = threading.Event()
        return task_id

    def recover(self) -> int:
        """Requeue expired running leases; cancellation requests become terminal."""
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT id FROM tasks WHERE status='running' "
                "AND (lease_until IS NULL OR lease_until < ?)",
                (now,),
            ).fetchall()
            db.execute(
                "UPDATE tasks SET status='queued', updated=?, lease_until=NULL "
                "WHERE status='running' AND (lease_until IS NULL OR lease_until < ?)",
                (now, now),
            )
            db.execute(
                "UPDATE tasks SET status='cancelled', error=COALESCE(error, 'Cancelled before restart'), "
                "updated=?, lease_until=NULL WHERE status='cancel_requested'",
                (now,),
            )
        return len(rows)

    def claim(self, task_id: str | None = None) -> dict[str, Any] | None:
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if task_id:
                row = db.execute(
                    "SELECT * FROM tasks WHERE id=? AND status='queued'", (task_id,)
                ).fetchone()
            else:
                row = db.execute(
                    "SELECT * FROM tasks WHERE status='queued' ORDER BY created LIMIT 1"
                ).fetchone()
            if row is None:
                return None
            cursor = db.execute(
                "UPDATE tasks SET status='running', updated=?, lease_until=? "
                "WHERE id=? AND status='queued'",
                (now, now + self.lease_seconds, row["id"]),
            )
            if cursor.rowcount != 1:
                return None
            claimed = db.execute(
                "SELECT * FROM tasks WHERE id=?", (row["id"],)
            ).fetchone()
        with self._lock:
            self._cancel.setdefault(claimed["id"], threading.Event())
        return self._decode(claimed)

    @staticmethod
    def _decode(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        result["payload"] = json.loads(result["payload"])
        result["result"] = json.loads(result["result"]) if result["result"] else None
        return result

    def heartbeat(self, task_id: str) -> bool:
        now = time.time()
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE tasks SET updated=?, lease_until=? WHERE id=? AND status='running'",
                (now, now + self.lease_seconds, task_id),
            )
        return cursor.rowcount == 1

    def cancel(self, task_id: str) -> bool:
        with self._lock:
            event = self._cancel.setdefault(task_id, threading.Event())
            event.set()
        now = time.time()
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE tasks SET status=CASE WHEN status='queued' THEN 'cancelled' "
                "ELSE 'cancel_requested' END, updated=?, lease_until=NULL "
                "WHERE id=? AND status IN ('queued','running')",
                (now, task_id),
            )
        return cursor.rowcount == 1

    def cancellation_point(self, task_id: str) -> None:
        with self._lock:
            event = self._cancel.setdefault(task_id, threading.Event())
        if event.is_set():
            raise TaskCancelled(f"Task {task_id} was cancelled.")
        # The database state makes cancellation durable across process boundaries.
        with self._connect() as db:
            row = db.execute("SELECT status FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None or row["status"] in {"cancel_requested", "cancelled"}:
            raise TaskCancelled(f"Task {task_id} was cancelled or is no longer active.")

    def finish(self, task_id: str, result: dict[str, Any]) -> bool:
        encoded = json.dumps(result)
        now = time.time()
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE tasks SET status=CASE WHEN status='cancel_requested' "
                "THEN 'cancelled' ELSE 'completed' END, result=?, error=NULL, "
                "updated=?, lease_until=NULL WHERE id=? AND status IN ('running','cancel_requested')",
                (encoded, now, task_id),
            )
        return cursor.rowcount == 1

    def fail(self, task_id: str, error: str) -> bool:
        now = time.time()
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE tasks SET status=CASE WHEN status='cancel_requested' "
                "THEN 'cancelled' ELSE 'failed' END, error=?, updated=?, lease_until=NULL "
                "WHERE id=? AND status IN ('running','cancel_requested')",
                (str(error)[:2000], now, task_id),
            )
        return cursor.rowcount == 1

    def get(self, task_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return self._decode(row) if row else None

    def list(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM tasks ORDER BY created DESC LIMIT ?",
                (max(1, min(int(limit), 500)),),
            ).fetchall()
        return [self._decode(row) for row in rows]
