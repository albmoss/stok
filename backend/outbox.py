import asyncio
import json
import sqlite3
from pathlib import Path

from starlette.concurrency import run_in_threadpool

from . import db

MAX_ATTEMPTS = 3


def process_batch(conn: sqlite3.Connection, limit: int = 50) -> int:
    with db.transaction(conn):
        rows = conn.execute(
            "SELECT id, shop_id, event_type, payload_json, summary, attempts "
            "FROM event_outbox WHERE status = 'pending' ORDER BY id ASC LIMIT ?",
            (limit,),
        ).fetchall()
        if not rows:
            return 0
        ids = [r["id"] for r in rows]
        placeholders = ",".join("?" for _ in ids)
        conn.execute(
            f"UPDATE event_outbox SET status = 'processing', attempts = attempts + 1 WHERE id IN ({placeholders})",
            ids,
        )
    processed = 0
    for row in rows:
        try:
            payload = json.loads(row["payload_json"] or "{}")
            _handle_event(conn, row["event_type"], payload)
            with db.transaction(conn):
                conn.execute(
                    "UPDATE event_outbox SET status = 'done', processed_at = ?, last_error = '' WHERE id = ?",
                    (db.now_iso(), row["id"]),
                )
            processed += 1
        except Exception as exc:
            attempts = int(row["attempts"]) + 1
            next_status = "failed" if attempts >= MAX_ATTEMPTS else "pending"
            with db.transaction(conn):
                conn.execute(
                    "UPDATE event_outbox SET status = ?, last_error = ? WHERE id = ?",
                    (next_status, str(exc)[:500], row["id"]),
                )
    return processed


def _handle_event(conn: sqlite3.Connection, event_type: str, payload: dict) -> None:
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")
    if event_type == "__force_error__":
        raise RuntimeError("Simulated outbox error")
    return None


def drain_outbox(db_path: Path | str, max_batches: int = 20) -> int:
    conn = db.connect(db_path)
    total = 0
    try:
        for _ in range(max_batches):
            count = process_batch(conn, limit=100)
            total += count
            if count == 0:
                break
        return total
    finally:
        conn.close()


def outbox_stats(conn: sqlite3.Connection, shop_id: int | None = None) -> dict:
    if shop_id is None:
        rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM event_outbox GROUP BY status").fetchall()
    else:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM event_outbox WHERE shop_id = ? OR shop_id IS NULL GROUP BY status",
            (shop_id,),
        ).fetchall()
    counts = {"pending": 0, "processing": 0, "done": 0, "failed": 0}
    for r in rows:
        if r["status"] in counts:
            counts[r["status"]] = int(r["cnt"])
    return {
        "pending": counts["pending"] + counts["processing"],
        "done": counts["done"],
        "failed": counts["failed"],
    }


def list_events(conn: sqlite3.Connection, shop_id: int, limit: int = 30) -> dict:
    rows = conn.execute(
        "SELECT id, event_type, status, summary, created_at, processed_at "
        "FROM event_outbox WHERE shop_id = ? OR shop_id IS NULL ORDER BY id DESC LIMIT ?",
        (shop_id, limit),
    ).fetchall()
    return {
        "stats": outbox_stats(conn, shop_id),
        "items": [
            {
                "id": r["id"],
                "event_type": r["event_type"],
                "status": r["status"],
                "summary": r["summary"],
                "created_at": r["created_at"],
                "processed_at": r["processed_at"],
            }
            for r in rows
        ],
    }


class OutboxWorker:
    def __init__(self, db_path: Path, poll_seconds: float = 0.5):
        self.db_path = db_path
        self.poll_seconds = poll_seconds
        self._stop = asyncio.Event()
        self._wake = asyncio.Event()
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop.clear()
            self._task = asyncio.create_task(self._loop(), name="stok-outbox-worker")

    def wake(self) -> None:
        self._wake.set()

    async def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, timeout=3.0)
            except asyncio.TimeoutError:
                self._task.cancel()
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                await run_in_threadpool(drain_outbox, self.db_path, 5)
            except Exception:
                pass
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=self.poll_seconds)
            except asyncio.TimeoutError:
                continue
