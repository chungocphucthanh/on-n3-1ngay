"""SQLite connection helpers with WAL, foreign keys, and busy timeout."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Generator, Optional

from backend.config import DB_PATH


def get_conn(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open a configured SQLite connection with Row factory and pragmas."""
    target = str(db_path or DB_PATH)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """FastAPI dependency yielding a managed SQLite connection."""
    conn = get_conn()
    try:
        yield conn
    finally:
        conn.close()
