from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


def db_path() -> Path:
    return Path.home() / ".local" / "state" / "cdc" / "credentials.db"


@dataclass(frozen=True)
class DbCredentialRow:
    team_id: int | None
    os_group: str
    host_label: str
    target_host: str
    service: str
    username: str
    password: str
    source_tool: str
    raw_line: str
    confidence: float


def init_db() -> None:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path, timeout=15) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS credentials (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              observed_at TEXT NOT NULL,
              team_id INTEGER,
              os_group TEXT NOT NULL,
              host_label TEXT NOT NULL,
              target_host TEXT NOT NULL,
              service TEXT NOT NULL,
              username TEXT NOT NULL,
              password TEXT NOT NULL,
              source_tool TEXT NOT NULL,
              raw_line TEXT NOT NULL,
              confidence REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS uniq_cred_identity ON credentials (
              IFNULL(team_id, -1), os_group, host_label, target_host,
              service, username, password, source_tool
            )
            """
        )
        conn.commit()


def insert_credentials(rows: list[DbCredentialRow]) -> int:
    if not rows:
        return 0

    now = datetime.now(timezone.utc).isoformat()
    path = db_path()
    inserted = 0

    with sqlite3.connect(path, timeout=15) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        for row in rows:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO credentials (
                  observed_at, team_id, os_group, host_label, target_host,
                  service, username, password, source_tool, raw_line, confidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    row.team_id,
                    row.os_group,
                    row.host_label,
                    row.target_host,
                    row.service,
                    row.username,
                    row.password,
                    row.source_tool,
                    row.raw_line,
                    row.confidence,
                ),
            )
            inserted += cur.rowcount
        conn.commit()

    return inserted
