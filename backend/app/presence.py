from __future__ import annotations

import time
from typing import Any

ONLINE_SECONDS = 45
_PRESENCE: dict[str, dict[str, Any]] = {}


def beat_presence(user_id: str, looking: bool = False, room_code: str | None = None) -> dict[str, Any]:
    row = {
        "userId": user_id,
        "looking": bool(looking),
        "roomCode": room_code,
        "lastSeen": time.time(),
    }
    _PRESENCE[user_id] = row
    return row


def list_presence() -> list[dict[str, Any]]:
    cutoff = time.time() - ONLINE_SECONDS
    stale = [user_id for user_id, row in _PRESENCE.items() if float(row["lastSeen"]) < cutoff]
    for user_id in stale:
        _PRESENCE.pop(user_id, None)
    return [dict(row) for row in _PRESENCE.values()]
