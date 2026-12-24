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
    HallFeat,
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
from app.store import connect, hall_persist_status, list_hall_feats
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
        return ROOMS.create(payload.mode, payload.player1, payload.player2, current_user(authorization))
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
