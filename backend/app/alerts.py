from __future__ import annotations

import time
from typing import Any

_ALERTS: list[dict[str, Any]] = []
_NEXT_ID = 1
MAX_ALERTS = 80


def publish_alert(
    kind: str,
    title: str,
    body: str,
    room_code: str | None = None,
    actor_id: str | None = None,
    target_id: str | None = None,
) -> dict[str, Any]:
    global _NEXT_ID
    alert = {
        "id": _NEXT_ID,
        "kind": kind,
        "title": title,
        "body": body,
        "roomCode": room_code,
        "actorId": actor_id,
        "targetId": target_id,
        "createdAt": time.time(),
    }
    _NEXT_ID += 1
    _ALERTS.append(alert)
    if len(_ALERTS) > MAX_ALERTS:
        del _ALERTS[:-MAX_ALERTS]
    return alert


def list_alerts(since_id: int = 0, viewer_id: str | None = None) -> list[dict[str, Any]]:
    rows = [row for row in _ALERTS if int(row["id"]) > since_id]
    visible: list[dict[str, Any]] = []
    for row in rows:
        if viewer_id and row.get("actorId") == viewer_id:
            continue
        target = row.get("targetId")
        if target and target != viewer_id:
            continue
        visible.append(row)
    return visible
