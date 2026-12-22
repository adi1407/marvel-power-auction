from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.engine import STORE, GameError, autofill, place_bid, public_players, resolve_choice, to_state
from app.roster import load_roster
from app.schemas import BidRequest, ChoiceRequest, CreateMatchRequest, MatchState, VerdictResponse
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


@app.get("/characters")
def characters():
    return load_roster()


@app.post("/matches", response_model=MatchState)
def create_match(payload: CreateMatchRequest) -> MatchState:
    if payload.player1.strip().lower() == payload.player2.strip().lower():
        raise HTTPException(status_code=400, detail="Players need distinct names")
    match = STORE.create(payload.player1, payload.player2)
    return to_state(match)


@app.get("/matches/{match_id}", response_model=MatchState)
def get_match(match_id: str) -> MatchState:
    try:
        return to_state(STORE.get(match_id))
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/matches/{match_id}/bid", response_model=MatchState)
def bid(match_id: str, payload: BidRequest) -> MatchState:
    try:
        match = STORE.get(match_id)
        place_bid(match, payload.player, payload.amount)
        return to_state(match)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/matches/{match_id}/choice", response_model=MatchState)
def choice(match_id: str, payload: ChoiceRequest) -> MatchState:
    try:
        match = STORE.get(match_id)
        resolve_choice(match, payload.player, payload.action)
        return to_state(match)
    except GameError as exc:
        _raise(exc)
        raise


@app.post("/matches/{match_id}/autofill", response_model=MatchState)
def auto_assign(match_id: str) -> MatchState:
    try:
        match = STORE.get(match_id)
        autofill(match)
        return to_state(match)
    except GameError as exc:
        _raise(exc)
        raise


@app.get("/matches/{match_id}/verdict", response_model=VerdictResponse)
def verdict(match_id: str) -> VerdictResponse:
    try:
        match = STORE.get(match_id)
    except GameError as exc:
        _raise(exc)
        raise
    if match.phase != "complete":
        raise HTTPException(status_code=400, detail="The draft is still in progress")
    return build_verdict(match, public_players(match))
