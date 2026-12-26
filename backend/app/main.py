from __future__ import annotations

import os

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.auth import (
    current_user,
    load_local_env,
    choose_username,
    login_google,
    logout,
    profile_for,
    public_user,
    ranked_users,
    require_user,
    weekly_cup,
)
from app.engine import GameError, public_character, revealed_players
from app.records import record_room_result
from app.rooms import ROOMS
from app.roster import load_roster
from app.schemas import (
    AuthResponse,
    BidRequest,
    ChoiceRequest,
    SkipRequest,
    CreateRoomRequest,
    GhostArmRequest,
    GhostSettingsRequest,
    ChallengeRequest,
    HallAlert,
    HallFeat,
    PresenceBeat,
    PresenceRow,
    WeeklyCup,
    GoogleAuthRequest,
    HeartbeatRequest,
    JoinRoomRequest,
    NextHeroRequest,
    PublicCharacter,
    RoomAuthResponse,
    RoomState,
    SeatRivalRequest,
    TokenRequest,
    TossRequest,
    UsernameRequest,
    UserProfile,
    VerdictResponse,
)
from app.alerts import list_alerts, publish_alert
from app.presence import beat_presence, list_presence
from app.roles import HALL_ROLES
from app.store import (
    add_friend,
    connect,
    friends_for,
    get_user,
    hall_persist_status,
    list_hall_feats,
    remove_friend,
)
from app.verdict import build_verdict

load_local_env()

app = FastAPI(title="Marvel Power Auction", version="1.0.0")


def _cors_origins() -> list[str]:
    raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    return [item.strip() for item in raw.split(",") if item.strip()]


app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_origin_regex=os.getenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app"),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    connect()


def _raise(exc: GameError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {"status": "ok", **hall_persist_status()}


@app.post("/auth/google", response_model=AuthResponse)
def auth_google(payload: GoogleAuthRequest) -> AuthResponse:
    result = login_google(payload.credential)
    return AuthResponse(token=result["token"], user=UserProfile.model_validate(result["user"]))


@app.post("/auth/logout")
def auth_logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    from app.auth import bearer_token

    logout(bearer_token(authorization))
    return {"ok": True}


@app.get("/me", response_model=UserProfile)
def me(authorization: str | None = Header(default=None)) -> UserProfile:
    user = require_user(authorization)
    profile = profile_for(user["id"]) or public_user(user)
    return UserProfile.model_validate(profile)


@app.post("/me/username", response_model=UserProfile)
def update_username(payload: UsernameRequest, authorization: str | None = Header(default=None)) -> UserProfile:
    user = require_user(authorization)
    updated = choose_username(user, payload.name)
    profile = profile_for(updated["id"]) or public_user(updated)
    return UserProfile.model_validate(profile)


def _public_profile(item: dict) -> UserProfile:
    cleaned = dict(item)
    cleaned["email"] = ""
    return UserProfile.model_validate(cleaned)


@app.get("/leaderboard", response_model=list[UserProfile])
def leaderboard() -> list[UserProfile]:
    return [_public_profile(item) for item in ranked_users()]


@app.get("/weekly-cup", response_model=WeeklyCup)
def cup() -> WeeklyCup:
    return WeeklyCup.model_validate(weekly_cup())


def _presence_rows(viewer_id: str | None) -> list[PresenceRow]:
    profiles = {item["id"]: item for item in ranked_users()}
    friends = set(friends_for(viewer_id)) if viewer_id else set()
    merged: dict[str, dict] = {}
    for row in list_presence():
        profile = profiles.get(row["userId"])
        if not profile:
            continue
        merged[row["userId"]] = {
            "id": profile["id"],
            "name": profile["name"],
            "picture": profile["picture"],
            "rank": profile["rank"],
            "looking": bool(row.get("looking")),
            "roomCode": row.get("roomCode"),
            "friend": profile["id"] in friends,
        }
    for lobby in ROOMS.open_lobbies():
        host_id = lobby.get("hostId") or ""
        profile = profiles.get(host_id)
        if not profile:
            continue
        current = merged.get(host_id) or {
            "id": profile["id"],
            "name": profile["name"],
            "picture": profile["picture"],
            "rank": profile["rank"],
            "looking": True,
            "roomCode": lobby["code"],
            "friend": profile["id"] in friends,
        }
        current["looking"] = True
        current["roomCode"] = lobby["code"]
        merged[host_id] = current
    rows = list(merged.values())
    rows.sort(key=lambda item: (not item["friend"], not item["looking"], item["name"].lower()))
    return [PresenceRow.model_validate(item) for item in rows]


@app.get("/presence", response_model=list[PresenceRow])
def hall_presence(authorization: str | None = Header(default=None)) -> list[PresenceRow]:
    user = current_user(authorization)
    return _presence_rows(user["id"] if user else None)


@app.post("/presence", response_model=list[PresenceRow])
def beat_hall_presence(payload: PresenceBeat, authorization: str | None = Header(default=None)) -> list[PresenceRow]:
    user = require_user(authorization)
    beat_presence(user["id"], payload.looking, payload.roomCode)
    return _presence_rows(user["id"])


@app.get("/friends", response_model=list[UserProfile])
def my_friends(authorization: str | None = Header(default=None)) -> list[UserProfile]:
    user = require_user(authorization)
    profiles = {item["id"]: item for item in ranked_users()}
    return [_public_profile(profiles[friend_id]) for friend_id in friends_for(user["id"]) if friend_id in profiles]


@app.post("/friends/{friend_id}", response_model=list[UserProfile])
def add_hall_friend(friend_id: str, authorization: str | None = Header(default=None)) -> list[UserProfile]:
    user = require_user(authorization)
    if friend_id == user["id"]:
        raise HTTPException(status_code=400, detail="You cannot add yourself as a friend")
    if not get_user(friend_id):
        raise HTTPException(status_code=404, detail="Champion not found")
    add_friend(user["id"], friend_id)
    return my_friends(authorization)


@app.delete("/friends/{friend_id}", response_model=list[UserProfile])
def drop_hall_friend(friend_id: str, authorization: str | None = Header(default=None)) -> list[UserProfile]:
    user = require_user(authorization)
    remove_friend(user["id"], friend_id)
    return my_friends(authorization)


@app.post("/challenges", response_model=RoomAuthResponse)
def challenge_rival(payload: ChallengeRequest, authorization: str | None = Header(default=None)) -> RoomAuthResponse:
    user = require_user(authorization)
    rival = get_user(payload.rivalId)
    if not rival:
        raise HTTPException(status_code=404, detail="Rival not found")
    if rival["id"] == user["id"]:
        raise HTTPException(status_code=400, detail="Challenge another champion")
    try:
        created = ROOMS.create("online", user["name"], None, user)
    except GameError as exc:
        _raise(exc)
        raise
    beat_presence(user["id"], True, created.room.code)
    publish_alert(
        "challenge",
        "Challenge issued",
        f"{user['name']} challenged {rival['name']} in room {created.room.code}.",
        created.room.code,
        user["id"],
        rival["id"],
    )
    return created


@app.get("/hall-roles")
def hall_roles() -> dict:
    return {"roles": list(HALL_ROLES)}


@app.get("/alerts", response_model=list[HallAlert])
def hall_alerts(since: int = 0, authorization: str | None = Header(default=None)) -> list[HallAlert]:
    user = current_user(authorization)
    return [HallAlert.model_validate(row) for row in list_alerts(since, user["id"] if user else None)]


@app.get("/hall-feats", response_model=list[HallFeat])
def hall_feats() -> list[HallFeat]:
    return [
        HallFeat(
            featKey=row["feat_key"],
            champion=row["champion"],
            heroName=row["hero_name"],
            paid=int(row["paid"]),
            power=int(row["power"]),
            matchId=row["match_id"],
        )
        for row in list_hall_feats()
    ]


@app.get("/profiles/{user_id}", response_model=UserProfile)
def profile(user_id: str) -> UserProfile:
    found = profile_for(user_id)
    if not found:
        raise HTTPException(status_code=404, detail="Profile not found")
    return _public_profile(found)


@app.get("/characters", response_model=list[PublicCharacter])
def characters() -> list[PublicCharacter]:
    return [public_character(hero, reveal=False, reveal_forms=False) for hero in load_roster()]


@app.post("/rooms/{code}/ghost", response_model=RoomState)
def arm_ghost(code: str, payload: GhostArmRequest, authorization: str | None = Header(default=None)) -> RoomState:
    try:
        return ROOMS.arm_ghost(
            code,
            payload.token,
            payload.ratings,
            payload.toss,
            payload.forms,
            current_user(authorization),
        )
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/ghost-settings", response_model=RoomState)
def ghost_settings(
    code: str,
    payload: GhostSettingsRequest,
    authorization: str | None = Header(default=None),
) -> RoomState:
    try:
        return ROOMS.update_ghost(
            code,
            payload.token,
            payload.ratings,
            payload.toss,
            payload.forms,
            payload.armed,
            current_user(authorization),
        )
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms", response_model=RoomAuthResponse)
def create_room(payload: CreateRoomRequest, authorization: str | None = Header(default=None)) -> RoomAuthResponse:
    try:
        user = current_user(authorization)
        created = ROOMS.create(payload.mode, payload.player1, payload.player2, user)
        if payload.mode == "online":
            host = payload.player1.strip()
            if user:
                beat_presence(user["id"], True, created.room.code)
            publish_alert(
                "room",
                "Rival room open",
                f"{host} opened room {created.room.code}.",
                created.room.code,
                user["id"] if user else None,
            )
        return created
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/join", response_model=RoomAuthResponse)
def join_room(code: str, payload: JoinRoomRequest, authorization: str | None = Header(default=None)) -> RoomAuthResponse:
    try:
        return ROOMS.join(code, payload.name, payload.seat, current_user(authorization))
    except GameError as exc:
        _raise(exc)
        raise


@app.get("/rooms/{code}", response_model=RoomState)
def get_room(code: str, token: str | None = Query(default=None)) -> RoomState:
    try:
        if token:
            return ROOMS.heartbeat(code, token)
        room = ROOMS.get(code)
        return ROOMS.view(room, token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/heartbeat", response_model=RoomState)
def heartbeat_room(code: str, payload: HeartbeatRequest) -> RoomState:
    try:
        return ROOMS.heartbeat(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/leave", response_model=RoomState)
def leave_room(code: str, payload: TokenRequest) -> RoomState:
    try:
        return ROOMS.leave(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/seat-rival", response_model=RoomState)
def seat_rival(
    code: str,
    payload: SeatRivalRequest,
    authorization: str | None = Header(default=None),
) -> RoomState:
    try:
        return ROOMS.seat_rival(code, payload.token, payload.name, current_user(authorization))
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/next-hero", response_model=RoomState)
def next_hero(
    code: str,
    payload: NextHeroRequest,
    authorization: str | None = Header(default=None),
) -> RoomState:
    try:
        return ROOMS.choose_next_hero(code, payload.token, payload.heroId, current_user(authorization))
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/rematch", response_model=RoomAuthResponse)
def rematch_room(code: str, payload: TokenRequest, authorization: str | None = Header(default=None)) -> RoomAuthResponse:
    try:
        return ROOMS.rematch(code, payload.token, current_user(authorization))
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/start", response_model=RoomState)
def start_room(code: str, payload: TokenRequest) -> RoomState:
    try:
        return ROOMS.start(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/bid", response_model=RoomState)
def bid(code: str, payload: BidRequest) -> RoomState:
    try:
        return ROOMS.bid(code, payload.token, payload.amount, payload.player)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/skip", response_model=RoomState)
def skip(code: str, payload: SkipRequest) -> RoomState:
    try:
        return ROOMS.skip(code, payload.token, payload.player)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/take", response_model=RoomState)
def take(code: str, payload: SkipRequest) -> RoomState:
    try:
        return ROOMS.take(code, payload.token, payload.player)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/toss", response_model=RoomState)
def toss(code: str, payload: TossRequest) -> RoomState:
    try:
        return ROOMS.decide_toss(code, payload.token, payload.winner, payload.player)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/choice", response_model=RoomState)
def choice(code: str, payload: ChoiceRequest) -> RoomState:
    try:
        return ROOMS.choice(code, payload.token, payload.action)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/fill", response_model=RoomState)
def fill(code: str, payload: TokenRequest) -> RoomState:
    try:
        return ROOMS.fill(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/continue", response_model=RoomState)
def continue_room(code: str, payload: TokenRequest) -> RoomState:
    try:
        return ROOMS.continue_round(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/finish-battle", response_model=RoomState)
def finish_battle(code: str, payload: TokenRequest) -> RoomState:
    try:
        return ROOMS.finish_battle(code, payload.token)
    except GameError as exc:
        _raise(exc)
        raise


@app.get("/rooms/{code}/verdict", response_model=VerdictResponse)
def verdict(code: str) -> VerdictResponse:
    try:
        room = ROOMS.get(code)
        match = ROOMS.require_match(room)
    except GameError as exc:
        _raise(exc)
        raise
    if match.phase == "battle":
        from app.battle import close_battle

        close_battle(match)
    if match.phase != "complete":
        raise HTTPException(status_code=400, detail="The battle is still in progress")
    if room.mode == "computer" and room.stats_recorded and match.forfeit_winner is None and match.battle is None:
        raise HTTPException(status_code=400, detail="This computer match was abandoned")
    result = build_verdict(match, revealed_players(match))
    record_room_result(room, result)
    return result
