from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DEFAULT_DB = DATA_DIR / "arena.db"
RESTORE_PATH = DATA_DIR / "hall_restore.json"

_LOCK = threading.Lock()
_CONN: sqlite3.Connection | None = None
_READY = False


def db_path() -> Path:
    raw = os.getenv("DATABASE_PATH")
    return Path(raw) if raw else DEFAULT_DB


def connect() -> sqlite3.Connection:
    global _CONN, _READY
    if _CONN is None:
        path = db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        _CONN = sqlite3.connect(path, check_same_thread=False)
        _CONN.row_factory = sqlite3.Row
        _CONN.execute("PRAGMA foreign_keys = ON")
        _init(_CONN)
    if not _READY:
        _READY = True
        _hydrate()
        restored = apply_restore_seed()
        repaired = repair_restored_power()
        flipped = repair_latest_loss()
        if restored or repaired or flipped:
            persist_hall()
    return _CONN


def reset_store() -> None:
    global _CONN, _READY
    with _LOCK:
        if _CONN is not None:
            _CONN.close()
            _CONN = None
        _READY = False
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
        CREATE TABLE IF NOT EXISTS hall_feats (
            feat_key TEXT PRIMARY KEY,
            champion TEXT NOT NULL,
            hero_name TEXT NOT NULL,
            paid INTEGER NOT NULL,
            power INTEGER NOT NULL DEFAULT 0,
            match_id TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS match_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            match_id TEXT NOT NULL,
            opponent TEXT NOT NULL,
            outcome TEXT NOT NULL,
            both_win INTEGER NOT NULL DEFAULT 0,
            average_power REAL,
            mode TEXT NOT NULL,
            ranked INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, match_id)
        );
        CREATE TABLE IF NOT EXISTS hall_titles (
            user_id TEXT NOT NULL,
            title_key TEXT NOT NULL,
            label TEXT NOT NULL,
            earned_count INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, title_key)
        );
        CREATE TABLE IF NOT EXISTS hall_skills (
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            picks INTEGER NOT NULL DEFAULT 0,
            wins INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, role)
        );
        CREATE TABLE IF NOT EXISTS hall_friends (
            user_id TEXT NOT NULL,
            friend_id TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, friend_id)
        );
        """
    )
    conn.commit()
    conn.execute(
        """
        DELETE FROM match_history
        WHERE id NOT IN (
            SELECT MIN(id) FROM match_history GROUP BY user_id, match_id
        )
        """
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS match_history_user_match ON match_history(user_id, match_id)"
    )
    conn.commit()
    columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "username_set" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN username_set INTEGER NOT NULL DEFAULT 0")
        conn.commit()
    if "both_wins" not in columns:
        conn.execute("ALTER TABLE users ADD COLUMN both_wins INTEGER NOT NULL DEFAULT 0")
        conn.commit()
    history_columns = {row[1] for row in conn.execute("PRAGMA table_info(match_history)").fetchall()}
    if "hall_role" not in history_columns:
        conn.execute("ALTER TABLE match_history ADD COLUMN hall_role TEXT")
        conn.commit()


def _should_restore() -> bool:
    return os.getenv("HALL_RESTORE") == "1" or os.getenv("RENDER") == "true"


def _database_url() -> str | None:
    raw = (os.getenv("DATABASE_URL") or "").strip()
    if not raw:
        return None
    if raw.startswith("postgres://"):
        raw = "postgresql://" + raw[len("postgres://") :]
    if "sslmode=" not in raw:
        raw += ("&" if "?" in raw else "?") + "sslmode=require"
    return raw


def _snapshot() -> dict[str, Any]:
    conn = _CONN
    assert conn is not None
    users = [dict(row) for row in conn.execute("SELECT * FROM users").fetchall()]
    matches = [row[0] for row in conn.execute("SELECT match_id FROM recorded_matches").fetchall()]
    history = [dict(row) for row in conn.execute("SELECT * FROM match_history").fetchall()]
    feats = [dict(row) for row in conn.execute("SELECT * FROM hall_feats").fetchall()]
    titles = [dict(row) for row in conn.execute("SELECT * FROM hall_titles").fetchall()]
    skills = [dict(row) for row in conn.execute("SELECT * FROM hall_skills").fetchall()]
    friends = [dict(row) for row in conn.execute("SELECT * FROM hall_friends").fetchall()]
    return {
        "users": users,
        "recorded_matches": matches,
        "match_history": history,
        "hall_feats": feats,
        "hall_titles": titles,
        "hall_skills": skills,
        "hall_friends": friends,
    }


def _load_snapshot(payload: dict[str, Any]) -> None:
    conn = _CONN
    assert conn is not None
    conn.execute("DELETE FROM sessions")
    conn.execute("DELETE FROM recorded_matches")
    conn.execute("DELETE FROM match_history")
    conn.execute("DELETE FROM hall_feats")
    conn.execute("DELETE FROM hall_titles")
    conn.execute("DELETE FROM hall_skills")
    conn.execute("DELETE FROM hall_friends")
    conn.execute("DELETE FROM users")
    for user in payload.get("users") or []:
        conn.execute(
            """
            INSERT INTO users (
                id, email, name, picture, matches, wins, losses, draws,
                power_sum, both_wins, username_set
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                user["email"],
                user["name"],
                user.get("picture"),
                int(user.get("matches") or 0),
                int(user.get("wins") or 0),
                int(user.get("losses") or 0),
                int(user.get("draws") or 0),
                float(user.get("power_sum") or 0),
                int(user.get("both_wins") or 0),
                int(user.get("username_set") or 0),
            ),
        )
    for match_id in payload.get("recorded_matches") or []:
        conn.execute("INSERT OR IGNORE INTO recorded_matches (match_id) VALUES (?)", (match_id,))
    for row in payload.get("match_history") or []:
        conn.execute(
            """
            INSERT OR IGNORE INTO match_history (
                user_id, match_id, opponent, outcome, both_win, average_power, mode, ranked, created_at, hall_role
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["user_id"],
                row["match_id"],
                row["opponent"],
                row["outcome"],
                int(row.get("both_win") or 0),
                row.get("average_power"),
                row.get("mode") or "online",
                int(row.get("ranked") if row.get("ranked") is not None else 1),
                row.get("created_at"),
                row.get("hall_role"),
            ),
        )
    for row in payload.get("hall_feats") or []:
        conn.execute(
            """
            INSERT OR REPLACE INTO hall_feats (
                feat_key, champion, hero_name, paid, power, match_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["feat_key"],
                row["champion"],
                row["hero_name"],
                int(row.get("paid") or 0),
                int(row.get("power") or 0),
                row["match_id"],
                row.get("created_at"),
            ),
        )
    for row in payload.get("hall_titles") or []:
        conn.execute(
            """
            INSERT OR REPLACE INTO hall_titles (user_id, title_key, label, earned_count)
            VALUES (?, ?, ?, ?)
            """,
            (row["user_id"], row["title_key"], row["label"], int(row.get("earned_count") or 0)),
        )
    for row in payload.get("hall_skills") or []:
        conn.execute(
            """
            INSERT OR REPLACE INTO hall_skills (user_id, role, picks, wins)
            VALUES (?, ?, ?, ?)
            """,
            (row["user_id"], row["role"], int(row.get("picks") or 0), int(row.get("wins") or 0)),
        )
    for row in payload.get("hall_friends") or []:
        conn.execute(
            """
            INSERT OR REPLACE INTO hall_friends (user_id, friend_id, created_at)
            VALUES (?, ?, ?)
            """,
            (row["user_id"], row["friend_id"], row.get("created_at")),
        )
    conn.commit()


def _postgres_payload() -> dict[str, Any] | None:
    url = _database_url()
    if not url:
        return None
    try:
        import psycopg
    except ImportError:
        return None
    with psycopg.connect(url) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS hall_snapshot (
                id INTEGER PRIMARY KEY,
                payload TEXT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        row = conn.execute("SELECT payload FROM hall_snapshot WHERE id = 1").fetchone()
        conn.commit()
    if not row:
        return None
    return json.loads(row[0])


def _gist_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    token = (os.getenv("HALL_GIST_TOKEN") or "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _gist_payload() -> dict[str, Any] | None:
    gist_id = (os.getenv("HALL_GIST_ID") or "").strip()
    if not gist_id:
        return None
    try:
        import requests
    except ImportError:
        return None
    response = requests.get(f"https://api.github.com/gists/{gist_id}", headers=_gist_headers(), timeout=20)
    if response.status_code != 200:
        return None
    files = response.json().get("files") or {}
    content = (files.get("hall.json") or {}).get("content")
    if not content:
        return None
    return json.loads(content)


def _hydrate() -> None:
    payload = None
    try:
        payload = _postgres_payload()
    except Exception:
        payload = None
    if payload is None:
        try:
            payload = _gist_payload()
        except Exception:
            payload = None
    if not payload:
        return
    remote_matches = sum(int(user.get("matches") or 0) for user in payload.get("users") or [])
    local_matches = 0
    if _CONN is not None:
        local_matches = int(_CONN.execute("SELECT COALESCE(SUM(matches), 0) FROM users").fetchone()[0])
    if remote_matches >= local_matches:
        _load_snapshot(payload)


def hall_persist_status() -> dict[str, Any]:
    url = _database_url()
    if url:
        try:
            payload = _postgres_payload()
            return {
                "hallStore": "postgres",
                "hallSnapshot": bool(payload),
            }
        except Exception:
            return {"hallStore": "postgres-error", "hallSnapshot": False}
    if (os.getenv("HALL_GIST_ID") or "").strip():
        return {"hallStore": "gist", "hallSnapshot": bool(_gist_payload())}
    return {"hallStore": "disk", "hallSnapshot": False}


def persist_hall() -> None:
    if _CONN is None:
        return
    payload = json.dumps(_snapshot())
    url = _database_url()
    if url:
        try:
            import psycopg

            with psycopg.connect(url) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS hall_snapshot (
                        id INTEGER PRIMARY KEY,
                        payload TEXT NOT NULL,
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO hall_snapshot (id, payload, updated_at)
                    VALUES (1, %s, NOW())
                    ON CONFLICT (id) DO UPDATE SET payload = excluded.payload, updated_at = NOW()
                    """,
                    (payload,),
                )
                conn.commit()
        except Exception:
            pass
    gist_id = (os.getenv("HALL_GIST_ID") or "").strip()
    token = (os.getenv("HALL_GIST_TOKEN") or "").strip()
    if gist_id and token:
        try:
            import requests

            requests.patch(
                f"https://api.github.com/gists/{gist_id}",
                headers=_gist_headers(),
                json={"files": {"hall.json": {"content": payload}}},
                timeout=20,
            )
        except Exception:
            pass


ADITYA_ID = "104175541125715010585"
JIVANSHU_KUMAR_ID = "109674883314103324639"
FLIPPED_LOSS_MATCH_ID = "5BC9XL:5BC9XL"
RESTORED_ZERO_POWER_MATCHES = 5
MAX_ROSTER_AVERAGE = 100.0


def repair_restored_power() -> bool:
    if not _should_restore() or _CONN is None:
        return False
    row = _CONN.execute("SELECT * FROM users WHERE id = ?", (ADITYA_ID,)).fetchone()
    if row is None:
        return False
    matches = int(row["matches"])
    power_sum = float(row["power_sum"] or 0)
    if matches < RESTORED_ZERO_POWER_MATCHES:
        return False
    if power_sum > 0 and (power_sum / matches) >= 50:
        return False

    later = matches - RESTORED_ZERO_POWER_MATCHES
    if later > 0 and power_sum > 0:
        later_average = power_sum / later
        overall = power_sum / matches
        if later_average > MAX_ROSTER_AVERAGE or overall + 0.05 >= later_average:
            return False
        power_sum = power_sum + RESTORED_ZERO_POWER_MATCHES * later_average
    elif power_sum <= 0:
        seed_power = 0.0
        if RESTORE_PATH.exists():
            seed = json.loads(RESTORE_PATH.read_text(encoding="utf-8"))
            for user in seed.get("users") or []:
                if user.get("id") == ADITYA_ID:
                    seed_power = float(user.get("power_sum") or 0)
                    break
        if seed_power <= 0:
            return False
        power_sum = seed_power
    else:
        return False

    _CONN.execute("UPDATE users SET power_sum = ? WHERE id = ?", (power_sum, ADITYA_ID))
    _CONN.commit()
    return True


def repair_latest_loss() -> bool:
    if _CONN is None:
        return False
    adi_losses = _CONN.execute(
        """
        SELECT * FROM match_history
        WHERE user_id = ? AND outcome = 'loss'
        ORDER BY id ASC
        """,
        (ADITYA_ID,),
    ).fetchall()
    pending = [
        row
        for row in adi_losses
        if "jivanshu" in str(row["opponent"] or "").lower()
    ]
    if not pending:
        return False

    changed = False
    with _LOCK:
        for adi_row in pending:
            match_id = str(adi_row["match_id"])
            jiv_row = _CONN.execute(
                "SELECT * FROM match_history WHERE user_id = ? AND match_id = ?",
                (JIVANSHU_KUMAR_ID, match_id),
            ).fetchone()
            adi_avg = adi_row["average_power"]
            jiv_avg = jiv_row["average_power"] if jiv_row is not None else None
            both_win = (
                adi_avg is not None
                and jiv_avg is not None
                and float(adi_avg) > float(jiv_avg)
            )
            _CONN.execute(
                """
                UPDATE match_history
                SET outcome = 'win', both_win = ?
                WHERE user_id = ? AND match_id = ?
                """,
                (1 if both_win else 0, ADITYA_ID, match_id),
            )
            adi_user = _CONN.execute("SELECT * FROM users WHERE id = ?", (ADITYA_ID,)).fetchone()
            if adi_user is not None and int(adi_user["losses"]) > 0:
                _CONN.execute(
                    """
                    UPDATE users SET
                        wins = wins + 1,
                        losses = losses - 1,
                        both_wins = both_wins + ?
                    WHERE id = ?
                    """,
                    (1 if both_win else 0, ADITYA_ID),
                )
            if jiv_row is not None and str(jiv_row["outcome"]) == "win":
                _CONN.execute(
                    """
                    UPDATE match_history
                    SET outcome = 'loss', both_win = 0
                    WHERE user_id = ? AND match_id = ?
                    """,
                    (JIVANSHU_KUMAR_ID, match_id),
                )
                jiv_user = _CONN.execute(
                    "SELECT * FROM users WHERE id = ?",
                    (JIVANSHU_KUMAR_ID,),
                ).fetchone()
                if jiv_user is not None and int(jiv_user["wins"]) > 0:
                    rival_both = 1 if int(jiv_row["both_win"] or 0) else 0
                    _CONN.execute(
                        """
                        UPDATE users SET
                            wins = wins - 1,
                            losses = losses + 1,
                            both_wins = CASE WHEN both_wins >= ? THEN both_wins - ? ELSE both_wins END
                        WHERE id = ?
                        """,
                        (rival_both, rival_both, JIVANSHU_KUMAR_ID),
                    )
            changed = True
        if changed:
            _CONN.commit()
    return changed


def apply_restore_seed() -> bool:
    if not _should_restore() or not RESTORE_PATH.exists() or _CONN is None:
        return False
    seed = json.loads(RESTORE_PATH.read_text(encoding="utf-8"))
    changed = False
    for user in seed.get("users") or []:
        row = _CONN.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        if row is None:
            named = _CONN.execute(
                "SELECT * FROM users WHERE lower(name) = lower(?)",
                (user["name"],),
            ).fetchone()
            row = named
        if row is not None and int(row["matches"]) >= int(user["matches"]):
            continue
        if row is None:
            _CONN.execute(
                """
                INSERT INTO users (
                    id, email, name, picture, matches, wins, losses, draws,
                    power_sum, both_wins, username_set
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["id"],
                    user["email"],
                    user["name"],
                    user.get("picture"),
                    int(user["matches"]),
                    int(user["wins"]),
                    int(user["losses"]),
                    int(user["draws"]),
                    float(user.get("power_sum") or 0),
                    int(user.get("both_wins") or 0),
                    int(user.get("username_set") or 1),
                ),
            )
        else:
            _CONN.execute(
                """
                UPDATE users SET
                    matches = ?, wins = ?, losses = ?, draws = ?,
                    power_sum = ?, both_wins = ?, username_set = 1
                WHERE id = ?
                """,
                (
                    int(user["matches"]),
                    int(user["wins"]),
                    int(user["losses"]),
                    int(user["draws"]),
                    float(user.get("power_sum") or 0),
                    int(user.get("both_wins") or 0),
                    row["id"],
                ),
            )
        changed = True
    for match_id in seed.get("recorded_matches") or []:
        existing = _CONN.execute(
            "SELECT 1 FROM recorded_matches WHERE match_id = ?",
            (match_id,),
        ).fetchone()
        if existing is None:
            _CONN.execute(
                "INSERT OR IGNORE INTO recorded_matches (match_id) VALUES (?)",
                (match_id,),
            )
            changed = True
    for row in seed.get("match_history") or []:
        existing = _CONN.execute(
            "SELECT 1 FROM match_history WHERE user_id = ? AND match_id = ?",
            (row["user_id"], row["match_id"]),
        ).fetchone()
        if existing is None:
            _CONN.execute(
                """
                INSERT OR IGNORE INTO match_history (
                    user_id, match_id, opponent, outcome, both_win, average_power, mode, ranked, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["user_id"],
                    row["match_id"],
                    row["opponent"],
                    row["outcome"],
                    int(row.get("both_win") or 0),
                    row.get("average_power"),
                    row.get("mode") or "online",
                    int(row.get("ranked") if row.get("ranked") is not None else 1),
                    row.get("created_at"),
                ),
            )
            changed = True
    if changed:
        _CONN.commit()
    return changed


def _claim_restored_user(user_id: str, name: str) -> None:
    if _CONN is None:
        return
    current = _CONN.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if current is None or int(current["matches"]) > 0:
        return
    placeholder = _CONN.execute(
        """
        SELECT * FROM users
        WHERE id != ? AND lower(name) = lower(?) AND id LIKE 'restored-%'
        """,
        (user_id, name.strip()),
    ).fetchone()
    if placeholder is None:
        return
    _CONN.execute(
        """
        UPDATE users SET
            matches = ?, wins = ?, losses = ?, draws = ?,
            power_sum = ?, both_wins = ?, name = ?, username_set = 1
        WHERE id = ?
        """,
        (
            int(placeholder["matches"]),
            int(placeholder["wins"]),
            int(placeholder["losses"]),
            int(placeholder["draws"]),
            float(placeholder["power_sum"] or 0),
            int(placeholder["both_wins"] or 0),
            placeholder["name"],
            user_id,
        ),
    )
    _CONN.execute("DELETE FROM users WHERE id = ?", (placeholder["id"],))
    _CONN.commit()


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
        _claim_restored_user(google_sub, name.strip() or email)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (google_sub,)).fetchone()
    persist_hall()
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
    if row is None:
        return False
    return not str(row["id"]).startswith("restored-")


def set_username(user_id: str, name: str) -> dict[str, Any]:
    conn = connect()
    with _LOCK:
        _claim_restored_user(user_id, name)
        conn.execute(
            "UPDATE users SET name = ?, username_set = 1 WHERE id = ?",
            (name.strip(), user_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    persist_hall()
    return dict(row)


def list_users() -> list[dict[str, Any]]:
    rows = connect().execute("SELECT * FROM users").fetchall()
    return [dict(row) for row in rows]


def match_recorded(match_id: str) -> bool:
    row = connect().execute("SELECT 1 FROM recorded_matches WHERE match_id = ?", (match_id,)).fetchone()
    return row is not None


def claim_match_record(match_id: str) -> bool:
    conn = connect()
    with _LOCK:
        cursor = conn.execute("INSERT OR IGNORE INTO recorded_matches (match_id) VALUES (?)", (match_id,))
        conn.commit()
        claimed = cursor.rowcount == 1
    if claimed:
        persist_hall()
    return claimed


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
    persist_hall()


def record_history(
    user_id: str,
    match_id: str,
    opponent: str,
    outcome: str,
    both_win: bool,
    average: float | None,
    mode: str,
    ranked: bool,
    hall_role: str | None = None,
) -> None:
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            INSERT OR IGNORE INTO match_history (
                user_id, match_id, opponent, outcome, both_win, average_power, mode, ranked, hall_role
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, match_id, opponent, outcome, 1 if both_win else 0, average, mode, 1 if ranked else 0, hall_role),
        )
        conn.commit()
    persist_hall()


def history_for(user_id: str, limit: int = 10) -> list[dict[str, Any]]:
    rows = connect().execute(
        """
        SELECT
            h.match_id,
            h.opponent,
            h.outcome,
            h.both_win,
            h.average_power,
            h.mode,
            h.ranked,
            h.created_at,
            h.hall_role,
            opp.average_power AS opponent_average_power
        FROM match_history h
        LEFT JOIN match_history opp
            ON opp.match_id = h.match_id AND opp.user_id != h.user_id
        WHERE h.user_id = ?
        ORDER BY h.id DESC
        LIMIT ?
        """,
        (user_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def streak_for(user_id: str) -> tuple[int, str | None]:
    rows = connect().execute(
        """
        SELECT outcome FROM match_history
        WHERE user_id = ? AND ranked = 1
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()
    if not rows:
        return 0, None
    last = str(rows[0]["outcome"])
    streak = 0
    for row in rows:
        if str(row["outcome"]) != last:
            break
        streak += 1
    if last == "loss":
        streak = -streak
    elif last == "draw":
        streak = 0
    return streak, last


def list_hall_feats() -> list[dict[str, Any]]:
    rows = connect().execute("SELECT * FROM hall_feats ORDER BY feat_key").fetchall()
    return [dict(row) for row in rows]


def consider_hall_feat(feat_key: str, champion: str, hero_name: str, paid: int, power: int, match_id: str) -> None:
    conn = connect()
    with _LOCK:
        current = conn.execute("SELECT * FROM hall_feats WHERE feat_key = ?", (feat_key,)).fetchone()
        better = False
        if current is None:
            better = True
        elif feat_key == "gods":
            better = paid > int(current["paid"]) or (paid == int(current["paid"]) and power > int(current["power"]))
        elif feat_key == "shame":
            better = power > int(current["power"]) or (power == int(current["power"]) and paid < int(current["paid"]))
        if better:
            conn.execute(
                """
                INSERT INTO hall_feats (feat_key, champion, hero_name, paid, power, match_id)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(feat_key) DO UPDATE SET
                    champion = excluded.champion,
                    hero_name = excluded.hero_name,
                    paid = excluded.paid,
                    power = excluded.power,
                    match_id = excluded.match_id,
                    created_at = CURRENT_TIMESTAMP
                """,
                (feat_key, champion, hero_name, paid, power, match_id),
            )
            conn.commit()
    if better:
        persist_hall()


def award_title(user_id: str, title_key: str, label: str, count: int = 1) -> None:
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            INSERT INTO hall_titles (user_id, title_key, label, earned_count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, title_key) DO UPDATE SET
                earned_count = hall_titles.earned_count + excluded.earned_count,
                label = excluded.label
            """,
            (user_id, title_key, label, count),
        )
        conn.commit()
    persist_hall()


def set_title_count(user_id: str, title_key: str, label: str, count: int) -> None:
    if count <= 0:
        return
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            INSERT INTO hall_titles (user_id, title_key, label, earned_count)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, title_key) DO UPDATE SET
                earned_count = MAX(hall_titles.earned_count, excluded.earned_count),
                label = excluded.label
            """,
            (user_id, title_key, label, count),
        )
        conn.commit()


def titles_for(user_id: str) -> list[dict[str, Any]]:
    rows = connect().execute(
        "SELECT title_key, label, earned_count FROM hall_titles WHERE user_id = ? ORDER BY earned_count DESC, label",
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def bump_skill(user_id: str, role: str, won: bool) -> None:
    conn = connect()
    with _LOCK:
        conn.execute(
            """
            INSERT INTO hall_skills (user_id, role, picks, wins)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(user_id, role) DO UPDATE SET
                picks = hall_skills.picks + 1,
                wins = hall_skills.wins + excluded.wins
            """,
            (user_id, role, 1 if won else 0),
        )
        conn.commit()


def skills_for(user_id: str) -> list[dict[str, Any]]:
    rows = connect().execute(
        "SELECT role, picks, wins FROM hall_skills WHERE user_id = ? ORDER BY picks DESC, role",
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def mark_match_recorded(match_id: str) -> None:
    conn = connect()
    with _LOCK:
        conn.execute("INSERT OR IGNORE INTO recorded_matches (match_id) VALUES (?)", (match_id,))
        conn.commit()
    persist_hall()


def add_friend(user_id: str, friend_id: str) -> None:
    if user_id == friend_id:
        return
    conn = connect()
    with _LOCK:
        conn.execute(
            "INSERT OR IGNORE INTO hall_friends (user_id, friend_id) VALUES (?, ?)",
            (user_id, friend_id),
        )
        conn.execute(
            "INSERT OR IGNORE INTO hall_friends (user_id, friend_id) VALUES (?, ?)",
            (friend_id, user_id),
        )
        conn.commit()
    persist_hall()


def remove_friend(user_id: str, friend_id: str) -> None:
    conn = connect()
    with _LOCK:
        conn.execute(
            "DELETE FROM hall_friends WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)",
            (user_id, friend_id, friend_id, user_id),
        )
        conn.commit()
    persist_hall()


def friends_for(user_id: str) -> list[str]:
    rows = connect().execute(
        "SELECT friend_id FROM hall_friends WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    ).fetchall()
    return [str(row["friend_id"]) for row in rows]


def is_friend(user_id: str, friend_id: str) -> bool:
    row = connect().execute(
        "SELECT 1 FROM hall_friends WHERE user_id = ? AND friend_id = ?",
        (user_id, friend_id),
    ).fetchone()
    return row is not None


def weekly_history(since: str) -> list[dict[str, Any]]:
    rows = connect().execute(
        """
        SELECT user_id, outcome, both_win, average_power, ranked, created_at
        FROM match_history
        WHERE ranked = 1 AND created_at >= ?
        """,
        (since,),
    ).fetchall()
    return [dict(row) for row in rows]
