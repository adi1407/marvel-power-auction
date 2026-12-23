from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_DB = DATA_DIR / "arena.db"

_LOCK = threading.Lock()
_CONN: sqlite3.Connection | None = None


def db_path() -> Path:
    raw = os.getenv("DATABASE_PATH")
    return Path(raw) if raw else DEFAULT_DB


def connect() -> sqlite3.Connection:
    global _CONN
    if _CONN is None:
        path = db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        _CONN = sqlite3.connect(path, check_same_thread=False)
        _CONN.row_factory = sqlite3.Row
        _CONN.execute("PRAGMA foreign_keys = ON")
        _init(_CONN)
    return _CONN


def reset_store() -> None:
    global _CONN
    with _LOCK:
        if _CONN is not None:
            _CONN.close()
            _CONN = None
        path = db_path()
        if path.exists() and os.getenv("DATABASE_PATH"):
            path.unlink()


def _init(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            picture TEXT,
            matches INTEGER NOT NULL DEFAULT 0,
            wins INTEGER NOT NULL DEFAULT 0,
            losses INTEGER NOT NULL DEFAULT 0,
            draws INTEGER NOT NULL DEFAULT 0,
            power_sum REAL NOT NULL DEFAULT 0,
            both_wins INTEGER NOT NULL DEFAULT 0,
            username_set INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS recorded_matches (
            match_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "username_set" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN username_set INTEGER NOT NULL DEFAULT 0")
        conn.commit()
    if "both_wins" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN both_wins INTEGER NOT NULL DEFAULT 0")
        conn.commit()


def upsert_google_user(google_sub: str, email: str, name: str, picture: str | None) -> dict[str, Any]:
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            INSERT INTO users (id, email, name, picture, username_set)
            VALUES (?, ?, ?, ?, 0)
            ON CONFLICT(id) DO UPDATE SET
                email=excluded.email,
                name=CASE WHEN users.username_set = 1 THEN users.name ELSE excluded.name END,
                picture=excluded.picture
            """,
            (google_sub, email.strip().lower(), name.strip() or email, picture),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (google_sub,)).fetchone()
    return dict(row)


def create_session(user_id: str, token: str) -> None:
    conn = connect()
    with _LOCK:
        conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
        conn.commit()


def user_for_session(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    conn = connect()
    row = conn.execute(
        """
        SELECT users.* FROM sessions
        JOIN users ON users.id = sessions.user_id
        WHERE sessions.token = ?
        """,
        (token,),
    ).fetchone()
    return dict(row) if row else None


def delete_session(token: str) -> None:
    conn = connect()
    with _LOCK:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


def get_user(user_id: str) -> dict[str, Any] | None:
    row = connect().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def username_taken(name: str, exclude_id: str | None = None) -> bool:
    row = connect().execute(
        """
        SELECT id FROM users
        WHERE username_set = 1 AND lower(name) = lower(?) AND id != ?
        """,
        (name.strip(), exclude_id or ""),
    ).fetchone()
    return row is not None


def set_username(user_id: str, name: str) -> dict[str, Any]:
    conn = connect()
    with _LOCK:
        conn.execute(
            "UPDATE users SET name = ?, username_set = 1 WHERE id = ?",
            (name.strip(), user_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row)


def list_users() -> list[dict[str, Any]]:
    rows = connect().execute("SELECT * FROM users").fetchall()
    return [dict(row) for row in rows]


def match_recorded(match_id: str) -> bool:
    row = connect().execute("SELECT 1 FROM recorded_matches WHERE match_id = ?", (match_id,)).fetchone()
    return row is not None


def record_result(user_id: str, outcome: str, average: float | None, both_win: bool = False) -> None:
    wins = 1 if outcome == "win" else 0
    losses = 1 if outcome == "loss" else 0
    draws = 1 if outcome == "draw" else 0
    both = 1 if both_win and outcome == "win" else 0
    power = float(average or 0)
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            UPDATE users SET
                matches = matches + 1,
                wins = wins + ?,
                losses = losses + ?,
                draws = draws + ?,
                both_wins = both_wins + ?,
                power_sum = power_sum + ?
            WHERE id = ?
            """,
            (wins, losses, draws, both, power, user_id),
        )
        conn.commit()


def mark_match_recorded(match_id: str) -> None:
    conn = connect()
    with _LOCK:
        conn.execute("INSERT OR IGNORE INTO recorded_matches (match_id) VALUES (?)", (match_id,))
        conn.commit()
