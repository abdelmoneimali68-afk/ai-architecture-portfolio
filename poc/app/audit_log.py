"""Audit Log (Day 1, A.5 row 7): who asked what, which tool, what decision.

The question text is not stored (no PII at rest). SQLite stands in for PostgreSQL.
"""
import sqlite3
from datetime import datetime, timezone

from .config import AUDIT_DB

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT NOT NULL,
    user_id     TEXT,
    level       TEXT,
    intent      TEXT,
    tool        TEXT,
    decision    TEXT NOT NULL,
    llm_mode    TEXT,
    latency_ms  REAL NOT NULL
)
"""


def record(user_id, level, intent, tool, decision, latency_ms, llm_mode=None) -> None:
    con = sqlite3.connect(AUDIT_DB)
    try:
        con.execute(_SCHEMA)
        con.execute(
            "INSERT INTO audit_log (ts, user_id, level, intent, tool, decision, llm_mode, latency_ms) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), user_id, level,
             intent, tool, decision, llm_mode, round(latency_ms, 1)),
        )
        con.commit()
    finally:
        con.close()


def recent(limit: int = 20) -> list[dict]:
    con = sqlite3.connect(AUDIT_DB)
    con.row_factory = sqlite3.Row
    try:
        con.execute(_SCHEMA)
        return [dict(r) for r in con.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]
    finally:
        con.close()
