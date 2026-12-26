from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Any

from fastapi import Header, HTTPException

from app.store import (
    create_session,
    delete_session,
    set_username,
    upsert_google_user,
    user_for_session,
    username_taken,
)


def load_local_env() -> None:
    path = Path(__file__).resolve().parents[1] / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key or key in os.environ:
            continue
        os.environ[key] = value.strip().strip('"').strip("'")


load_local_env()


def google_client_id() -> str:
    return os.getenv(
        "GOOGLE_CLIENT_ID",
        "872828984978-nc0puokp66gj5iqlv2g8cm717d2tih7o.apps.googleusercontent.com",
    ).strip()


def ghost_emails() -> set[str]:
    raw = os.getenv("GHOST_EMAILS", "aditiya236choudhary@gmail.com")
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def is_ghost_email(email: str | None) -> bool:
    return bool(email and email.strip().lower() in ghost_emails())


def verify_google_credential(credential: str) -> dict[str, Any]:
    client_id = google_client_id()
    if not client_id:
        raise HTTPException(status_code=503, detail="Google Client ID is not configured on the server")
    try:
        from google.auth.transport import requests
        from google.oauth2 import id_token
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Google auth libraries are missing") from exc
    try:
        payload = id_token.verify_oauth2_token(credential, requests.Request(), client_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Google sign-in could not be verified") from exc
    email = str(payload.get("email") or "").strip().lower()
    if not email or not payload.get("email_verified", True):
        raise HTTPException(status_code=401, detail="Google account email is missing")
    return {
        "sub": str(payload["sub"]),
        "email": email,
        "name": str(payload.get("name") or email.split("@")[0]),
        "picture": payload.get("picture"),
    }


def login_google(credential: str) -> dict[str, Any]:
    identity = verify_google_credential(credential)
    user = upsert_google_user(identity["sub"], identity["email"], identity["name"], identity.get("picture"))
    token = secrets.token_hex(24)
    create_session(user["id"], token)
    profile = profile_for(user["id"]) or public_user(user)
    return {"token": token, "user": profile}


def logout(token: str | None) -> None:
    if token:
        delete_session(token)


def bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() != "bearer" or not value.strip():
        return None
    return value.strip()


def current_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    return user_for_session(bearer_token(authorization))


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Sign in with Google to open this hall")
    return user


def public_user(user: dict[str, Any], rank: int | None = None) -> dict[str, Any]:
    matches = int(user["matches"])
    wins = int(user["wins"])
    win_rate = round((wins / matches) * 100, 1) if matches else 0.0
    avg_power = round(float(user["power_sum"]) / matches, 1) if matches else None
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "picture": user["picture"],
        "matches": matches,
        "wins": wins,
        "losses": int(user["losses"]),
        "draws": int(user["draws"]),
        "winRate": win_rate,
        "averagePower": avg_power,
        "bothWins": int(user.get("both_wins") or 0),
        "rank": rank,
        "ghost": is_ghost_email(user["email"]),
        "usernameSet": bool(int(user.get("username_set") or 0)),
        "streak": int(user.get("streak") or 0),
        "lastResult": user.get("lastResult"),
        "recentMatches": user.get("recentMatches") or [],
    }


def choose_username(user: dict[str, Any], raw: str) -> dict[str, Any]:
    import re

    name = " ".join(raw.split())
    if not re.fullmatch(r"[A-Za-z0-9_ ]{3,20}", name):
        raise HTTPException(status_code=400, detail="Username must be 3 to 20 letters, numbers, spaces, or underscores")
    if username_taken(name, user["id"]):
        raise HTTPException(status_code=409, detail="That username is already taken")
    return set_username(user["id"], name)


def ranked_users() -> list[dict[str, Any]]:
    from app.store import list_users

    users = list_users()
    ordered = sorted(
        users,
        key=lambda item: (
            -int(item["wins"]),
            -int(item.get("both_wins") or 0),
            -((float(item["power_sum"]) / int(item["matches"])) if int(item["matches"]) else 0),
            -((int(item["wins"]) / int(item["matches"])) if int(item["matches"]) else 0),
            -int(item["matches"]),
            item["name"].lower(),
        ),
    )
    from app.store import history_for, streak_for

    ranked: list[dict[str, Any]] = []
    for index, user in enumerate(ordered, start=1):
        streak, last = streak_for(user["id"])
        recent = [
            {
                "matchId": row["match_id"],
                "opponent": row["opponent"],
                "outcome": row["outcome"],
                "bothWin": bool(row["both_win"]),
                "averagePower": row["average_power"],
                "opponentAveragePower": row["opponent_average_power"],
                "mode": row["mode"],
                "ranked": bool(row["ranked"]),
                "playedAt": row["created_at"],
            }
            for row in history_for(user["id"])
        ]
        payload = dict(user)
        payload["streak"] = streak
        payload["lastResult"] = last
        payload["recentMatches"] = recent
        ranked.append(public_user(payload, rank=index if int(user["matches"]) else None))
    return ranked


def profile_for(user_id: str) -> dict[str, Any] | None:
    for item in ranked_users():
        if item["id"] == user_id:
            return item
    return None
