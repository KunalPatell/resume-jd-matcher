"""
Tiny SQLite persistence layer for saved match analyses (full CRUD).

SQLite keeps the project zero-setup and runnable anywhere. In production this
is a drop-in swap for PostgreSQL/Supabase — same CRUD shape, different driver.
"""
from __future__ import annotations

import datetime
import json
import logging
import sqlite3
import threading

from . import config

log = logging.getLogger("matcher.db")
_lock = threading.Lock()
_available = True  # flips to False if SQLite can't be opened


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init() -> None:
    """Create the table. Never crash the app if the DB can't be opened."""
    global _available
    try:
        with _conn() as c:
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT    NOT NULL,
                    score      INTEGER NOT NULL,
                    verdict    TEXT    NOT NULL,
                    jd_title   TEXT    NOT NULL,
                    payload    TEXT    NOT NULL
                )
                """
            )
        log.info("DB ready at %s", config.DB_PATH)
    except Exception as exc:  # noqa: BLE001
        _available = False
        log.warning("DB unavailable (%s) — history disabled, matching still works", exc)


def available() -> bool:
    return _available


def create(score: int, verdict: str, jd_title: str, payload: dict) -> int | None:
    if not _available:
        return None
    now = datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"
    try:
        with _lock, _conn() as c:
            cur = c.execute(
                "INSERT INTO analyses (created_at, score, verdict, jd_title, payload) VALUES (?, ?, ?, ?, ?)",
                (now, score, verdict, jd_title, json.dumps(payload)),
            )
            return int(cur.lastrowid)
    except Exception as exc:  # noqa: BLE001
        log.warning("DB write failed: %s", exc)
        return None


def list_all(limit: int = 50) -> list[dict]:
    if not _available:
        return []
    with _conn() as c:
        rows = c.execute(
            "SELECT id, created_at, score, verdict, jd_title FROM analyses ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get(item_id: int) -> dict | None:
    with _conn() as c:
        row = c.execute("SELECT * FROM analyses WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["payload"] = json.loads(d["payload"])
        return d


def delete(item_id: int) -> bool:
    with _lock, _conn() as c:
        cur = c.execute("DELETE FROM analyses WHERE id = ?", (item_id,))
        return cur.rowcount > 0
