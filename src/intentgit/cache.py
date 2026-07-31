from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


_SCHEMA = """
CREATE TABLE IF NOT EXISTS check_cache (
  cache_key TEXT PRIMARY KEY,
  passed INTEGER NOT NULL,
  diagnostics_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  commit_hash TEXT,
  checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  passed INTEGER NOT NULL,
  evaluated INTEGER NOT NULL,
  cache_hits INTEGER NOT NULL
);
"""


class Cache:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.executescript(_SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def get(self, key: str) -> tuple[bool, list[dict[str, Any]]] | None:
        row = self.conn.execute(
            "SELECT passed, diagnostics_json FROM check_cache WHERE cache_key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        return bool(row[0]), json.loads(row[1])

    def put(self, key: str, passed: bool, diagnostics: list[dict[str, Any]]) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO check_cache(cache_key, passed, diagnostics_json) VALUES (?, ?, ?)",
            (key, int(passed), json.dumps(diagnostics, sort_keys=True)),
        )
        self.conn.commit()

    def record_run(self, commit_hash: str | None, passed: bool, evaluated: int, cache_hits: int) -> None:
        self.conn.execute(
            "INSERT INTO runs(commit_hash, passed, evaluated, cache_hits) VALUES (?, ?, ?, ?)",
            (commit_hash, int(passed), evaluated, cache_hits),
        )
        self.conn.commit()

    def recent_runs(self, limit: int = 20) -> list[tuple[Any, ...]]:
        return self.conn.execute(
            "SELECT checked_at, commit_hash, passed, evaluated, cache_hits FROM runs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
