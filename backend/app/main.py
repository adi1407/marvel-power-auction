from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Query

from fastapi.middleware.cors import CORSMiddleware

from app.engine import GameError, public_character, revealed_players
from app.rooms import ROOMS
from app.roster import load_roster
from app.schemas import (
    BidRequest,
    ChoiceRequest,
    CreateRoomRequest,
    JoinRoomRequest,
    PublicCharacter,
    RoomAuthResponse,
    RoomState,
    TokenRequest,
    TossRequest,
    VerdictResponse,
)
from app.verdict import build_verdict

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


def _raise(exc: GameError) -> None:
    raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/characters", response_model=list[PublicCharacter])
def characters() -> list[PublicCharacter]:
    return [public_character(hero, reveal=False) for hero in load_roster()]


@app.post("/rooms", response_model=RoomAuthResponse)
def create_room(payload: CreateRoomRequest) -> RoomAuthResponse:
    try:
        return ROOMS.create(payload.mode, payload.player1, payload.player2)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/rooms/{code}/join", response_model=RoomAuthResponse)
def join_room(code: str, payload: JoinRoomRequest) -> RoomAuthResponse:
    try:
        return ROOMS.join(code, payload.name, payload.seat)
    except GameError as exc:
        _raise(exc)
        raise


@app.get("/rooms/{code}", response_model=RoomState)
def get_room(code: str, token: str | None = Query(default=None)) -> RoomState:
    try:
        room = ROOMS.get(code)
        return ROOMS.view(room, token)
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


@app.get("/rooms/{code}/verdict", response_model=VerdictResponse)
def verdict(code: str) -> VerdictResponse:
    try:
        room = ROOMS.get(code)
        match = ROOMS.require_match(room)
    except GameError as exc:
        _raise(exc)
        raise
    if match.phase != "complete":
        raise HTTPException(status_code=400, detail="The draft is still in progress")
    return build_verdict(match, revealed_players(match))
