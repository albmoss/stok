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


def recover_stuck_events(db_path: Path | str) -> int:
    conn = db.connect(db_path)
    try:
        with db.transaction(conn):
            cur = conn.execute(
                "UPDATE event_outbox SET status = 'pending', last_error = 'Wznowiono po restarcie' "
                "WHERE status = 'processing'"
            )
            return int(cur.rowcount or 0)
    finally:
        conn.close()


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


def outbox_stats(conn: sqlite3.Connection, shop_ids: int | list[int] | None = None) -> dict:
    if shop_ids is None:
        rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM event_outbox GROUP BY status").fetchall()
    else:
        ph, sids = db.in_clause(db.normalize_shop_ids(shop_ids))
        rows = conn.execute(
            f"SELECT status, COUNT(*) AS cnt FROM event_outbox WHERE shop_id IN ({ph}) OR shop_id IS NULL GROUP BY status",
            sids,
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


def list_events(conn: sqlite3.Connection, shop_ids: int | list[int], limit: int = 30) -> dict:
    sids = db.normalize_shop_ids(shop_ids)
    ph, params = db.in_clause(sids)
    rows = conn.execute(
        f"SELECT e.id, e.shop_id, COALESCE(sh.name, '') AS shop_name, e.event_type, e.status, e.summary, e.created_at, e.processed_at "
        f"FROM event_outbox e LEFT JOIN shops sh ON sh.id = e.shop_id "
        f"WHERE e.shop_id IN ({ph}) OR e.shop_id IS NULL ORDER BY e.id DESC LIMIT ?",
        [*params, limit],
    ).fetchall()
    return {
        "stats": outbox_stats(conn, sids),
        "items": [
            {
                "id": r["id"],
                "shop_id": r["shop_id"],
                "shop_name": r["shop_name"],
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
        from . import pos_connector

        try:
            await run_in_threadpool(recover_stuck_events, self.db_path)
        except Exception:
            pass
        tick = 0
        while not self._stop.is_set():
            try:
                await run_in_threadpool(drain_outbox, self.db_path, 5)
            except Exception:
                pass
            if tick % 10 == 0:
                try:
                    await run_in_threadpool(pos_connector.poll_all_watch_folders, self.db_path)
                except Exception:
                    pass
            tick += 1
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=self.poll_seconds)
            except asyncio.TimeoutError:
                continue
