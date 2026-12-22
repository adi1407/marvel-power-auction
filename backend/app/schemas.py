from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.roster import Character

PlayerId = Literal["p1", "p2"]
Phase = Literal["bidding", "awaiting_choice", "auto_fill", "complete"]
ChoiceAction = Literal["take", "assign"]


class CreateMatchRequest(BaseModel):
    player1: str = Field(min_length=1, max_length=24)
    player2: str = Field(min_length=1, max_length=24)


class BidRequest(BaseModel):
    player: PlayerId
    amount: int = Field(ge=0, le=100)


class ChoiceRequest(BaseModel):
    player: PlayerId
    action: ChoiceAction


class DraftedHero(BaseModel):
    character: Character
    paid: int
    method: str


class PublicPlayer(BaseModel):
    id: PlayerId
    name: str
    cash: int
    team: list[DraftedHero]
    locked: bool


class RoundReveal(BaseModel):
    hero: Character
    bids: dict[str, int]
    winner: PlayerId | None
    method: str
    paid: int
    tossWinner: PlayerId | None = None
    assignedTo: PlayerId | None = None


class MatchState(BaseModel):
    id: str
    phase: Phase
    roundIndex: int
    packSize: int
    teamCap: int = 5
    currentHero: Character | None
    players: list[PublicPlayer]
    lastRound: RoundReveal | None = None
    tossWinner: PlayerId | None = None
    tossReason: str | None = None


class VerdictResponse(BaseModel):
    matchId: str
    winner: PlayerId | None
    draw: bool
    averages: dict[str, float | None]
    totals: dict[str, int]
    cash: dict[str, int]
    headline: str
    reasons: list[str]
    players: list[PublicPlayer]
